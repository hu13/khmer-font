// The host translates include/khmer.h as the "khmer-c" module.
const std = @import("std");
const c = @import("khmer-c");

pub const Cluster = c.khmer_cluster_t;
pub const Error = error{
    ShortBuffer,
    InvalidArgument,
    InvalidUtf8,
    InvalidOffsets,
    Overflow,
    Internal,
};

/// All storage belongs to the caller. On ShortBuffer, required is the
/// number of records needed. No Go pointers cross the call boundary.
pub fn layoutInto(text: []const u8, offsets: []const u32, dst: []Cluster, required: *usize) Error![]const Cluster {
    const status = c.khmer_layout_v1(text.ptr, text.len, offsets.ptr, offsets.len, dst.ptr, dst.len, required);
    return switch (status) {
        c.KHMER_OK => if (required.* <= dst.len) dst[0..required.*] else error.Internal,
        c.KHMER_SHORT_BUFFER => error.ShortBuffer,
        c.KHMER_INVALID_ARGUMENT => error.InvalidArgument,
        c.KHMER_INVALID_UTF8 => error.InvalidUtf8,
        c.KHMER_INVALID_OFFSETS => error.InvalidOffsets,
        c.KHMER_OVERFLOW => error.Overflow,
        else => error.Internal,
    };
}

test "Go spans preserve both host maps and UTF-8 byte offsets" {
    const t = std.testing;
    try t.expectEqual(16, @sizeOf(Cluster));
    try t.expectEqual(12, @offsetOf(Cluster, "cell_end"));
    var dst: [1]Cluster = undefined;
    var n: usize = 99;
    for ([_][6]u32{ .{ 0, 1, 1, 2, 3, 4 }, .{ 0, 1, 1, 1, 2, 3 } }) |offsets| {
        const result = try layoutInto("Aក្រB", &offsets, &dst, &n);
        try t.expectEqual(1, result.len);
        try t.expectEqual(1, result[0].byte_start);
        try t.expectEqual(10, result[0].byte_end);
        try t.expectEqual(1, result[0].cell_start);
        try t.expectEqual(offsets[4], result[0].cell_end);
    }
}

test "Go errors preserve the buffer and reset a stale count" {
    const t = std.testing;
    var dst = [_]Cluster{.{ .byte_start = 90, .byte_end = 91, .cell_start = 92, .cell_end = 93 }};
    const before = dst[0];
    var n: usize = 99;
    try t.expectError(error.ShortBuffer, layoutInto("កខ", &.{ 0, 1, 2 }, &dst, &n));
    try t.expectEqual(2, n);
    try t.expectError(error.InvalidOffsets, layoutInto("ក", &.{ 1, 0 }, &dst, &n));
    try t.expectEqual(0, n);
    try t.expectError(error.InvalidUtf8, layoutInto("\xff", &.{ 0, 1 }, &dst, &n));
    try t.expectEqualDeep(before, dst[0]);
}

/// Scratch storage for a single compatible shaping run. Stored columns are
/// relative to the run origin. Oversized runs must use the native path intact.
pub const Run = struct {
    pub const limit = 256;
    points: [limit]u21 = undefined,
    columns: [limit + 1]u32 = undefined,
    count: usize = 0,

    pub fn append(self: *Run, cp: u21, col: u32) bool {
        if (self.count == limit) return false;
        self.points[self.count] = cp;
        self.columns[self.count] = col;
        self.count += 1;
        return true;
    }

    /// Map glyph origins only. The caller retains its unmodified source grid.
    /// Return the number of mapped groups. On error leave original origins intact.
    pub fn map(self: *Run, end: u32) !usize {
        var bytes: [limit * 4]u8 = undefined;
        var starts: [limit]u32 = undefined;
        var spans: [limit]Cluster = undefined;
        var len: usize = 0;
        var n: usize = 0;
        for (self.points[0..self.count], 0..) |cp, i| {
            starts[i] = @intCast(len);
            len += try std.unicode.utf8Encode(cp, bytes[len..]);
        }
        self.columns[self.count] = end;
        const groups = try layoutInto(bytes[0..len], self.columns[0 .. self.count + 1], &spans, &n);
        var i: usize = 0;
        for (groups) |group| {
            while (i < self.count and starts[i] < group.byte_start) : (i += 1) {}
            while (i < self.count and starts[i] < group.byte_end) : (i += 1) {
                if (group.cell_end > group.cell_start) self.columns[i] = group.cell_start;
            }
        }
        return groups.len;
    }
};

test "shaper anchors subscripts without moving the next glyph" {
    var run: Run = .{};
    for ([_]u21{ 'A', 'ក', '្', 'រ', 'B' }, [_]u32{ 0, 1, 1, 2, 3 }) |cp, x| {
        try std.testing.expect(run.append(cp, x));
    }
    try std.testing.expectError(error.InvalidOffsets, run.map(0));
    try std.testing.expectEqualSlices(u32, &.{ 0, 1, 1, 2, 3 }, run.columns[0..5]);
    try std.testing.expectEqual(1, try run.map(4));
    try std.testing.expectEqualSlices(u32, &.{ 0, 1, 1, 1, 3 }, run.columns[0..5]);
    try std.testing.expectEqualSlices(u21, &.{ 'A', 'ក', '្', 'រ', 'B' }, run.points[0..5]);
}

test "wide grapheme keeps two host cells even with only one scalar origin" {
    var run: Run = .{};
    for ([_]u21{ 'ក', '្', 'រ' }) |cp| try std.testing.expect(run.append(cp, 0));
    try std.testing.expectEqual(1, try run.map(2));
    try std.testing.expectEqualSlices(u32, &.{ 0, 0, 0, 2 }, run.columns[0..4]);
}

test "runtime fit keeps a shared transform for the whole raster group" {
    var fit: c.khmer_fit_t = undefined;
    try std.testing.expectEqual(c.KHMER_OK, c.khmer_fit_v1(-2, -4, 22, 36, 18, 30, 8, &fit));
    try std.testing.expectEqual(@as(f32, 0.75), fit.sx);
    try std.testing.expectEqual(@as(f32, 0.75), fit.sy);
    try std.testing.expectEqual(@as(f32, 1.5), fit.dx);
    try std.testing.expectEqual(@as(f32, 3), fit.dy);
}

/// Accept only bounded, left-to-right pen positions. A font's ink may
/// overhang its advance, so validate ink clearance separately in live tests.
pub fn fitsRun(positions: anytype, advances: anytype, cell_px: f64, columns: u16) bool {
    const room = cell_px * @as(f64, @floatFromInt(columns));
    if (positions.len == 0 or positions.len != advances.len or !(room > 0 and room <= 32767)) return false;
    for (positions, advances) |position, advance| {
        if (!(position.x >= 0 and advance.width >= 0 and position.x + advance.width <= room)) return false;
    }
    return true;
}

test "natural placement requires the whole run to fit" {
    const Point = struct { x: f64 };
    const Advance = struct { width: f64 };
    const pos = [_]Point{ .{ .x = 0 }, .{ .x = 32.6 } };
    const adv = [_]Advance{ .{ .width = 32.6 }, .{ .width = 0 } };
    try std.testing.expect(fitsRun(&pos, &adv, 22, 2));
    try std.testing.expect(!fitsRun(&pos, &adv, 22, 1));
    try std.testing.expect(!fitsRun(&pos, &adv, 22, 0));
    try std.testing.expect(!fitsRun(&pos, &adv, 22, 2000));
}

/// Extra pixels on each side of a fixed grid baseline. Never shrink the host.
pub fn rowPadding(height: u32, baseline: u32, ascent: f64, descent: f64, em: f64) ?struct { top: u32, bottom: u32 } {
    if (height == 0 or baseline > height or !(em > 0 and em <= 4096 and
        ascent > 0 and descent >= 0 and ascent <= 4 * em and descent <= 4 * em)) return null;
    const margin = @ceil(em / 9) + 1;
    const above: u32 = @intFromFloat(@ceil(ascent) + margin);
    const below: u32 = @intFromFloat(@ceil(descent) + margin);
    const top = above -| (height - baseline);
    const bottom = below -| baseline;
    if (height +| top +| bottom > 32767) return null;
    return .{ .top = top, .bottom = bottom };
}

test "row clearance preserves the host and expands each edge independently" {
    const pad = rowPadding(48, 12, 38, 28, 36).?;
    try std.testing.expectEqual(@as(u32, 7), pad.top);
    try std.testing.expectEqual(@as(u32, 21), pad.bottom);
    const again = rowPadding(76, 33, 38, 28, 36).?;
    try std.testing.expect(again.top == 0 and again.bottom == 0);
    try std.testing.expect(rowPadding(48, 49, 38, 28, 36) == null);
    try std.testing.expect(rowPadding(48, 12, std.math.nan(f64), 28, 36) == null);
}

/// Translate native positions by the accumulated difference between terminal
/// and font spaces. Validate the complete phrase before emitting any cells.
pub const PhrasePen = struct {
    shift: f64 = 0,

    pub fn step(self: *PhrasePen, x: f64, advance: f64, space: bool, cell: f64) f64 {
        const origin = x + self.shift;
        if (space) self.shift += cell - advance;
        return origin;
    }
};

pub fn phraseOrigin(positions: anytype, advances: anytype, indices: anytype, points: anytype, cell: f64, columns: u16, leading_padding: bool) ?f64 {
    const room = cell * @as(f64, @floatFromInt(columns));
    if (positions.len == 0 or positions.len != advances.len or positions.len != indices.len or !(room > 0 and room <= 32767)) return null;
    // With two plain leading blanks, allow a word or two-word run to move
    // left by at most half a cell. Never move individual marks.
    var excess: f64 = 0;
    var separators: usize = 0;
    var pen: PhrasePen = .{};
    for (positions, advances, indices) |p, a, i| {
        if (i < 0 or i >= points.len) return null;
        const space = points[@intCast(i)].codepoint == ' ';
        separators += @intFromBool(space);
        const x = pen.step(p.x, a.width, space, cell);
        const width = if (space) cell else a.width;
        if (!(x >= 0 and a.width >= 0 and x + width <= room + cell / 2)) return null;
        excess = @max(excess, x + width - room);
    }
    if (excess == 0) return 0;
    if (!leading_padding or separators > 1 or @ceil(excess) > @floor(cell / 2)) return null;
    // Moving an isolated cluster cannot improve internal spacing. Compare
    // mapped columns, since several glyphs can share the same base.
    if (separators == 0 and points[0].cluster == points[points.len - 1].cluster) return null;
    return -@ceil(excess);
}

test "sample 14 shares unused advance and retains a full terminal space" {
    const pos = [_]struct { x: f64 }{ .{ .x = 0 }, .{ .x = 505.75 }, .{ .x = 515.75 } };
    const adv = [_]struct { width: f64 }{ .{ .width = 505.75 }, .{ .width = 10 }, .{ .width = 229.75 } };
    const cps = [_]struct { codepoint: u32, cluster: u32 = 0 }{ .{ .codepoint = 'ម' }, .{ .codepoint = ' ' }, .{ .codepoint = 'ន' } };
    const indices = [_]usize{ 0, 1, 2 };
    try std.testing.expect(phraseOrigin(&pos, &adv, &indices, &cps, 22, 36, true) == 0);
    try std.testing.expect(phraseOrigin(&pos, &adv, &indices, &cps, 22, 34, false) == null);
    var pen: PhrasePen = .{};
    _ = pen.step(505.75, 10, true, 22);
    try std.testing.expectEqual(@as(f64, 527.75), pen.step(515.75, 229.75, false, 22));
}

test "sample 1 keeps natural word spacing only with sufficient leading padding" {
    const pos = [_]struct { x: f64 }{ .{ .x = 0 }, .{ .x = 65.1875 }, .{ .x = 75.1875 } };
    const adv = [_]struct { width: f64 }{ .{ .width = 65.1875 }, .{ .width = 10 }, .{ .width = 142.8125 } };
    var cps = [_]struct { codepoint: u32, cluster: u32 = 0 }{ .{ .codepoint = 'ស' }, .{ .codepoint = ' ' }, .{ .codepoint = 'ព' } };
    const indices = [_]usize{ 0, 1, 2 };
    try std.testing.expectEqual(@as(f64, -10), phraseOrigin(&pos, &adv, &indices, &cps, 22, 10, true).?);
    try std.testing.expect(phraseOrigin(&pos, &adv, &indices, &cps, 22, 10, false) == null);
    try std.testing.expect(phraseOrigin(&pos, &adv, &indices, &cps, 22, 9, true) == null);
    cps[1].codepoint = 'ក';
    try std.testing.expect(phraseOrigin(&pos, &adv, &indices, &cps, 21, 10, true) == null);
}

test "sample 6 preserves advances between distinct clusters of a single word" {
    const pos = [_]struct { x: f64 }{ .{ .x = 0 }, .{ .x = 32.59375 }, .{ .x = 65.1875 }, .{ .x = 86.8125 }, .{ .x = 108.4375 } };
    const adv = [_]struct { width: f64 }{ .{ .width = 32.59375 }, .{ .width = 32.59375 }, .{ .width = 21.625 }, .{ .width = 21.625 }, .{ .width = 32.59375 } };
    const cps = [_]struct { codepoint: u32, cluster: u32 }{
        .{ .codepoint = 'ស', .cluster = 0 },
        .{ .codepoint = 'ក', .cluster = 1 },
        .{ .codepoint = 'ន', .cluster = 3 },
        .{ .codepoint = 'ព', .cluster = 4 },
        .{ .codepoint = 'ល', .cluster = 5 },
    };
    const indices = [_]usize{ 0, 1, 2, 3, 4 };
    try std.testing.expectEqual(@as(f64, -10), phraseOrigin(&pos, &adv, &indices, &cps, 22, 6, true).?);
    try std.testing.expect(phraseOrigin(&pos, &adv, &indices, &cps, 22, 6, false) == null);
    try std.testing.expect(phraseOrigin(&pos, &adv, &indices, &cps, 22, 5, true) == null);
    try std.testing.expect(phraseOrigin(&pos, &adv, &indices, &cps, 22, 7, true) == 0);
}
