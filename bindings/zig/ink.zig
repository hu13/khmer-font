// Resolve transient text quads before the row is submitted to Metal.
const std = @import("std");

pub const Result = enum { unchanged, translated, scaled, fallback };

// On incomplete or unsupported runs, keep each emitted quad inside the
// allowed columns. Preserve its entire bitmap where possible. If the
// bitmap alone exceeds the span, crop only its transient texture extent.
fn bound(quads: anytype, start: u16, columns: u16, cell: u32) void {
    const room = @as(i64, columns) * cell;
    for (quads) |*q| {
        const anchor = (@as(i64, q.grid_pos[0]) - start) * cell;
        const width = @min(@as(i64, q.glyph_size[0]), room);
        const lo = @max(-anchor, std.math.minInt(i16));
        const hi = @min(room - width - anchor, std.math.maxInt(i16));
        if (lo > hi) {
            // A very distant anchor can only represent a partial bitmap.
            q.bearings[0] = std.math.minInt(i16);
            q.glyph_size[0] = @intCast(@max(0, room - anchor - std.math.minInt(i16)));
        } else {
            q.bearings[0] = @intCast(std.math.clamp(@as(i64, q.bearings[0]), lo, hi));
            q.glyph_size[0] = @intCast(width);
        }
    }
}

fn fallback(quads: anytype, start: u16, columns: u16, cell: u32) Result {
    bound(quads, start, columns, cell);
    return .fallback;
}

// Inputs are fresh, unscaled quads with grid anchors in [start,start+columns).
pub fn contain(quads: anytype, start: u16, columns: u16, cell: u32) Result {
    if (quads.len == 0) return .unchanged;
    if (quads.len > 512 or columns == 0 or cell == 0 or cell > 32767 / @as(u32, columns)) return fallback(quads, start, columns, cell);
    const room: i32 = @intCast(cell * columns);
    var left: i32 = std.math.maxInt(i32);
    var right: i32 = std.math.minInt(i32);
    for (quads) |q| {
        if (q.atlas != .grayscale or q.fit_x != 255 or q.glyph_size[0] > 32767) return fallback(quads, start, columns, cell);
        const x = @as(i32, @intCast((q.grid_pos[0] - start) * cell)) + q.bearings[0];
        left = @min(left, x);
        right = @max(right, x + @as(i32, @intCast(q.glyph_size[0])));
    }
    if (left >= 0 and right <= room) return .unchanged;
    // Translate a fitting group without changing internal spacing.
    if (right - left <= room) {
        const shift = if (left < 0) -left else room - right;
        for (quads) |*q| q.bearings[0] = @intCast(@as(i32, q.bearings[0]) + shift);
        return .translated;
    }
    const scale = @divTrunc((room - 1) * 255, right - left);
    // The 230/255 admission limit applies to advances. Ink can extend
    // farther. Keep the group together at any representable positive scale.
    if (scale == 0) return fallback(quads, start, columns, cell);
    for (quads) |*q| {
        const anchor: i32 = @intCast((q.grid_pos[0] - start) * cell);
        const x = anchor + q.bearings[0] - left;
        q.bearings[0] = @intCast(@divTrunc(x * scale + 127, 255) - anchor);
        q.fit_x = @intCast(scale);
        q.bools.khmer_scaled = true;
    }
    return .scaled;
}

// Keep indices across row reallocations. Flush a pending segment before
// crossing a decoration or a run boundary, and on early row termination.
pub const Batch = struct {
    first: usize = 0,
    end: usize = 0,
    start: u16 = 0,
    columns: u16 = 0,

    pub fn flush(self: *Batch, row: anytype, cell: u32) void {
        if (self.first == self.end) return;
        bound(row[self.first..self.end], self.start, self.columns, cell);
        self.first = self.end;
    }

    pub fn append(self: *Batch, row: anytype, first: usize, start: u16, columns: u16, cell: u32, complete: bool, last: bool) void {
        if (self.end != first or self.start != start or self.columns != columns) self.flush(row, cell);
        if (self.first == self.end) {
            self.first = first;
            self.start = start;
            self.columns = columns;
        }
        self.end = row.len;
        if (!complete) {
            self.flush(row, cell);
        } else if (last) {
            _ = contain(row[self.first..self.end], start, columns, cell);
            self.first = self.end;
        }
    }
};

const TestQuad = struct {
    grid_pos: [2]u16,
    bearings: [2]i16,
    glyph_size: [2]u32,
    fit_x: u8 = 255,
    bools: struct { khmer_scaled: bool = false } = .{},
    atlas: enum { grayscale, color } = .grayscale,
};

test "whole run shares one scale, preserving source columns and stacked marks" {
    var q = [_]TestQuad{
        .{ .grid_pos = .{ 4, 1 }, .bearings = .{ -1, 10 }, .glyph_size = .{ 29, 12 } },
        .{ .grid_pos = .{ 9, 1 }, .bearings = .{ 0, 20 }, .glyph_size = .{ 29, 12 } },
        .{ .grid_pos = .{ 9, 1 }, .bearings = .{ 0, 31 }, .glyph_size = .{ 14, 8 } },
    };
    const old = q;
    try std.testing.expect(contain(&q, 4, 6, 22) == .scaled);
    try std.testing.expectEqual(q[1].bearings[0], q[2].bearings[0]);
    for (q, old) |a, b| {
        try std.testing.expectEqual(q[0].fit_x, a.fit_x);
        try std.testing.expectEqual(b.grid_pos, a.grid_pos);
        try std.testing.expectEqual(b.bearings[1], a.bearings[1]);
        try std.testing.expectEqual(b.glyph_size, a.glyph_size);
        const x = @as(i32, a.grid_pos[0] - 4) * 22 + a.bearings[0];
        try std.testing.expect(x >= 0 and x * 255 + @as(i32, @intCast(a.glyph_size[0])) * a.fit_x <= 132 * 255);
    }
}

fn quad(col: u16, bearing: i16, width: u32) TestQuad {
    return .{ .grid_pos = .{ col, 1 }, .bearings = .{ bearing, 12 }, .glyph_size = .{ width, 14 } };
}

test "admitted advances with overhanging ink preserve a separated tail" {
    // The final glyph advances to 145 but paints through 148. Clamping
    // just that quad to x=92 would overlap the previous glyph at x=87..106.
    var q = [_]TestQuad{ quad(0, 0, 22), quad(4, -1, 19), quad(5, -2, 40) };
    try std.testing.expect(contain(&q, 0, 6, 22) == .scaled);
    var end: i32 = 0;
    for (q) |g| {
        const x = @as(i32, g.grid_pos[0]) * 22 + g.bearings[0];
        try std.testing.expect(g.bools.khmer_scaled and g.fit_x == 225);
        try std.testing.expect(x >= end);
        end = x + @as(i32, @intCast((g.glyph_size[0] * g.fit_x + 127) / 255));
        try std.testing.expect(end <= 132);
    }
}

test "negative left bearing with spare room translates the whole group" {
    var q = [_]TestQuad{ quad(4, -2, 22), quad(9, -2, 20) };
    try std.testing.expect(contain(&q, 4, 6, 22) == .translated);
    for (q) |g| try std.testing.expectEqual(@as(i16, 0), g.bearings[0]);
}

test "partial, interrupted and abandoned batches never transform decorations" {
    var q = [_]TestQuad{ quad(0, -4, 20), quad(1, -5, 33), quad(5, -2, 38), quad(6, -3, 18) };
    var batch: Batch = .{};
    const decoration = q[1];
    batch.append(q[0..1], 0, 0, 6, 22, true, false);
    batch.append(q[0..3], 2, 0, 6, 22, false, true);
    try std.testing.expectEqualDeep(decoration, q[1]);
    try std.testing.expectEqual(@as(i16, 0), q[0].bearings[0]);
    try std.testing.expectEqual(@as(i16, -16), q[2].bearings[0]);
    batch.append(&q, 3, 6, 1, 22, true, false);
    batch.flush(&q, 22);
    try std.testing.expectEqual(@as(i16, 0), q[3].bearings[0]);
}

test "unsupported color, oversize and large counts retain bounded ink" {
    var q: [513]TestQuad = undefined;
    for (&q) |*g| g.* = quad(0, -3, 30);
    q[0].atlas = .color;
    try std.testing.expect(contain(q[0..1], 0, 1, 22) == .fallback);
    try std.testing.expect(contain(&q, 0, 1, 22) == .fallback);
    for (q) |g| {
        try std.testing.expectEqual(@as(i16, 0), g.bearings[0]);
        try std.testing.expectEqual(@as(u32, 22), g.glyph_size[0]);
    }
}

// Check a run once. Never fit a digit independently inside a word or cluster.
pub fn digitsOnly(cells: anytype) bool {
    for (cells) |cell| {
        const cp = cell.codepoint();
        if (cp < 0x17e0 or cp > 0x17e9 or cell.hasGrapheme()) return false;
    }
    return cells.len != 0;
}

// A plain Khmer digit has exactly one grid cell. Keep the full atlas
// rectangle even when the glyph needs more compression than a text run.
pub fn fitDigit(quads: anytype, cp: u21, cell: u32) bool {
    if (cp < 0x17e0 or cp > 0x17e9 or quads.len != 1 or cell == 0) return false;
    const q = &quads[0];
    const width = q.glyph_size[0];
    if (q.atlas != .grayscale or q.fit_x != 255 or width == 0 or width > 32767 or cell > 32767) return false;
    if (width <= cell) {
        q.bearings[0] = std.math.clamp(q.bearings[0], 0, @as(i16, @intCast(cell - width)));
        return true;
    }
    const scale = cell * 255 / width;
    if (scale == 0) return false;
    q.bearings[0] = 0;
    q.fit_x = @intCast(scale);
    q.bools.khmer_scaled = true;
    return true;
}

test "wide Khmer three keeps its right stroke inside one cell" {
    var q = [_]TestQuad{quad(4, 2, 23)};
    const old = q[0];
    try std.testing.expect(fitDigit(&q, '៣', 18));
    try std.testing.expectEqual(old.grid_pos, q[0].grid_pos);
    try std.testing.expectEqual(old.glyph_size, q[0].glyph_size);
    try std.testing.expectEqual(old.bearings[1], q[0].bearings[1]);
    try std.testing.expectEqual(@as(i16, 0), q[0].bearings[0]);
    try std.testing.expect(q[0].bools.khmer_scaled);
    try std.testing.expectEqual(@as(u32, 18), (23 * @as(u32, q[0].fit_x) + 127) / 255);
}

test "digit fitting ignores text, multiple quads and unsupported glyphs" {
    var q = [_]TestQuad{ quad(0, 0, 23), quad(1, 0, 13) };
    const original = q;
    try std.testing.expect(!fitDigit(q[0..1], 'ក', 18));
    try std.testing.expect(!fitDigit(&q, '៣', 18));
    try std.testing.expect(fitDigit(q[1..2], '៣', 18));
    try std.testing.expectEqualDeep(original, q);
    q[0].atlas = .color;
    try std.testing.expect(!fitDigit(q[0..1], '៣', 18));
}

test "only plain numeric runs get per-cell fitting and a gap" {
    const Cell = struct {
        cp: u21,
        marked: bool = false,
        fn codepoint(self: @This()) u21 {
            return self.cp;
        }
        fn hasGrapheme(self: @This()) bool {
            return self.marked;
        }
    };
    var cells = [_]Cell{ .{ .cp = '០' }, .{ .cp = '៩' } };
    try std.testing.expect(digitsOnly(&cells));
    cells[1].marked = true;
    try std.testing.expect(!digitsOnly(&cells));
    cells[1] = .{ .cp = 'ក' };
    try std.testing.expect(!digitsOnly(&cells));
    var q = [_]TestQuad{ quad(0, -2, 23), quad(1, 5, 15) };
    for (0..q.len) |i| try std.testing.expect(fitDigit(q[i..][0..1], '៣', 17));
    try std.testing.expectEqual(@as(u32, 17), (23 * @as(u32, q[0].fit_x) + 127) / 255);
    try std.testing.expectEqual(@as(i16, 2), q[1].bearings[0]);
}

// One uniform font scale and baseline for a complete grid. Inputs are
// CoreText ink bounds across styles, never the contents of a terminal row.
pub const GridFit = struct {
    scale: f64,
    shift: i16,

    pub fn init(height: u32, baseline: u32, above: f64, below: f64) ?GridFit {
        if (height < 6 or height > 32767 or baseline > height or
            !(above > 0 and above < 32768 and below >= 0 and below < 32768)) return null;
        const h: f64 = @floatFromInt(height);
        const b: f64 = @floatFromInt(baseline);
        // Leave two pixels per edge for hinted outlines and one for baseline rounding.
        const scale = @min(1.0, (h - 5) / (above + below));
        const lo = @ceil(below * scale) + 2;
        const hi = h - @ceil(above * scale) - 2;
        if (lo > hi) return null;
        return .{ .scale = scale, .shift = @intFromFloat(std.math.clamp(b, lo, hi) - b) };
    }
};

test "stock grid uses one proportional size across short and stacked text" {
    for ([_]u32{ 21, 40, 48, 65 }) |height| {
        const baseline = height / 4;
        const fit = GridFit.init(height, baseline, 33.5, 17.25).?;
        const target: f64 = @floatFromInt(@as(i32, @intCast(baseline)) + fit.shift);
        try std.testing.expect(fit.scale > 0 and fit.scale <= 1);
        for ([_][2]f64{ .{ 15, 0 }, .{ 33.5, 2 }, .{ 22, 17.25 }, .{ 33.5, 17.25 } }) |bounds| {
            try std.testing.expect(target + @ceil(bounds[0] * fit.scale) < @as(f64, @floatFromInt(height)));
            try std.testing.expect(target - @ceil(bounds[1] * fit.scale) >= 1);
        }
    }
}

test "stock grid retains fitting font metrics and rejects invalid probes" {
    const fit = GridFit.init(40, 12, 25, 8).?;
    try std.testing.expectEqual(@as(f64, 1), fit.scale);
    try std.testing.expectEqual(@as(i16, 0), fit.shift);
    try std.testing.expect(GridFit.init(0, 0, 3, 4) == null);
    try std.testing.expect(GridFit.init(40, 41, 3, 4) == null);
    try std.testing.expect(GridFit.init(40, 10, std.math.nan(f64), 2) == null);
}

// Grid-local font indexes. An unknown fallback keeps its original face.
pub const Faces = struct {
    entries: [4]struct { source: u16, fitted: u16 } = undefined,
    count: usize = 0,

    pub fn lookup(self: *const Faces, index: u16) ?u16 {
        for (self.entries[0..self.count]) |pair| {
            if (pair.source == index) return pair.fitted;
        }
        return null;
    }
};

test "stock grid only substitutes faces captured by this grid" {
    var faces: Faces = .{};
    try std.testing.expect(faces.lookup(0) == null);
    for (&faces.entries, 0..) |*entry, i| entry.* = .{ .source = @intCast(i), .fitted = @intCast(i + 50) };
    faces.count = 4;
    try std.testing.expectEqual(@as(u16, 50), faces.lookup(0).?);
    try std.testing.expectEqual(@as(u16, 53), faces.lookup(3).?);
    try std.testing.expect(faces.lookup(4) == null);
}
