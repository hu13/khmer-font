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

/// One mapping per shaper. Go segmentation depends only on scalars and
/// relative source columns (including end), never on font or raster state.
/// Store no pointers into the terminal, and leave Ghostty's shape cache intact.
pub const MappingCache = struct {
    count: usize = 0,
    groups: usize = 0,
    points: [Run.limit]u21 = undefined,
    source: [Run.limit + 1]u32 = undefined,
    mapped: [Run.limit]u32 = undefined,

    fn matches(self: *const MappingCache, run: *const Run, first: u32) bool {
        const n = run.count;
        if (n != self.count or !std.mem.eql(u21, self.points[0..n], run.points[0..n])) return false;
        for (run.columns[0 .. n + 1], self.source[0 .. n + 1]) |col, relative| {
            if (col < first or col - first != relative) return false;
        }
        return true;
    }

    pub fn map(self: *MappingCache, run: *Run, end: u32) !usize {
        const n = run.count;
        if (n == 0) return 0;
        const first = run.columns[0];
        run.columns[n] = end;
        if (self.matches(run, first)) {
            for (run.columns[0..n], self.mapped[0..n]) |*col, relative| col.* = first + relative;
            return self.groups;
        }

        // Run.map rewrites columns. Stage the key until Go validates it.
        var source: [Run.limit + 1]u32 = undefined;
        @memcpy(source[0 .. n + 1], run.columns[0 .. n + 1]);
        const groups = try run.map(end);
        @memcpy(self.points[0..n], run.points[0..n]);
        for (self.source[0 .. n + 1], source[0 .. n + 1]) |*dest, col| dest.* = col - first;
        for (self.mapped[0..n], run.columns[0..n]) |*dest, col| dest.* = col - first;
        self.count = n;
        self.groups = groups;
        return groups;
    }
};

test "mapping reuses translated runs and invalidates text, offsets and end" {
    const t = std.testing;
    var cache: MappingCache = .{};
    var run: Run = .{};
    for ([_]u21{ 'ក', '្', 'រ' }, [_]u32{ 0, 0, 1 }) |cp, col| try t.expect(run.append(cp, col));
    try t.expectEqual(1, try cache.map(&run, 2));
    run.columns[0..4].* = .{ 10, 10, 11, 12 };
    try t.expect(cache.matches(&run, 10));
    try t.expectEqual(1, try cache.map(&run, 12));
    try t.expectEqualSlices(u32, &.{ 10, 10, 10, 12 }, run.columns[0..4]);
    try t.expect(!cache.matches(&run, 10));
    run.columns[2] = 11;
    run.columns[3] = 10;
    try t.expect(!cache.matches(&run, 10));
    try t.expectError(error.InvalidOffsets, cache.map(&run, 10));
    run.columns[3] = 12;
    try t.expect(cache.matches(&run, 10));
    run.points[1] = 'ខ';
    try t.expectEqual(3, try cache.map(&run, 12));
    try t.expectEqualSlices(u32, &.{ 10, 10, 11, 12 }, run.columns[0..4]);
}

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

pub const Padding = enum(u8) { none, before, after, contained };

/// Cursor columns and selection endpoints are inclusive. The shaping run
/// uses a half-open interval. Only exclude the cells actually in use.
pub fn availablePadding(start: usize, end: usize, side: Padding, cursor: ?usize, selection: ?[2]u16) Padding {
    if (side == .none or end <= start) return .none;
    const left = if (side == .before) start -| 2 else start;
    const right = if (side == .after) end +| 1 else end;
    if (cursor) |x| if (x >= left and x < right) return .none;
    if (selection) |s| if (s[0] < right and s[1] >= left) return .none;
    return side;
}

test "cursor and selection only block intersecting runs and padding" {
    try std.testing.expect(availablePadding(4, 10, .before, 34, .{ 12, 18 }) == .before);
    try std.testing.expect(availablePadding(4, 10, .before, 10, .{ 0, 1 }) == .before);
    try std.testing.expect(availablePadding(4, 10, .before, 2, null) == .none);
    try std.testing.expect(availablePadding(4, 10, .before, null, .{ 0, 2 }) == .none);
    try std.testing.expect(availablePadding(4, 10, .before, null, .{ 9, 15 }) == .none);
    try std.testing.expect(availablePadding(0, 6, .after, 6, null) == .none);
    try std.testing.expect(availablePadding(0, 6, .after, 7, .{ 7, 9 }) == .after);
    try std.testing.expect(availablePadding(0, 6, .after, null, .{ 6, 7 }) == .none);
}

pub fn phraseOrigin(positions: anytype, advances: anytype, indices: anytype, points: anytype, cell: f64, columns: u16, padding: Padding) ?f64 {
    const room = cell * @as(f64, @floatFromInt(columns));
    if (positions.len == 0 or positions.len != advances.len or positions.len != indices.len or !(room > 0 and room <= 32767)) return null;
    // Keep at least a quarter cell in reserve. Integer grid widths can
    // accumulate several pixels of rounding over a whole word.
    const limit = @floor(cell * 0.75);
    var excess: f64 = 0;
    var separators: usize = 0;
    var pen: PhrasePen = .{};
    for (positions, advances, indices) |p, a, i| {
        if (i < 0 or i >= points.len) return null;
        const space = points[@intCast(i)].codepoint == ' ';
        separators += @intFromBool(space);
        const x = pen.step(p.x, a.width, space, cell);
        const width = if (space) cell else a.width;
        if (!(x >= 0 and a.width >= 0 and x + width <= 32767)) return null;
        excess = @max(excess, x + width - room);
    }
    if (excess == 0) return 0;
    // Keep numeric fields aligned to their grid columns (sample 34).
    if (points[0].codepoint >= 0x17e0 and points[0].codepoint <= 0x17e9) return null;
    if (points[points.len - 1].codepoint == ' ') return null;
    if (padding == .none or separators > 1 or (padding != .contained and @ceil(excess) > limit)) return null;
    // Moving an isolated cluster cannot improve internal spacing. Compare
    // mapped columns, since several glyphs can share the same base.
    if (separators == 0 and points[0].cluster == points[points.len - 1].cluster) return null;
    if (padding == .contained) {
        if (separators != 0 or (room - 1) * 255 < (room + excess) * 230) return null;
        return 0;
    }
    // A trailing blank at the end of the line lets the word keep its
    // true origin. Never use a following printable cell.
    return if (padding == .after) 0 else -@ceil(excess);
}

test "sample 14 shares unused advance and retains a full terminal space" {
    const pos = [_]struct { x: f64 }{ .{ .x = 0 }, .{ .x = 505.75 }, .{ .x = 515.75 } };
    const adv = [_]struct { width: f64 }{ .{ .width = 505.75 }, .{ .width = 10 }, .{ .width = 229.75 } };
    const cps = [_]struct { codepoint: u32, cluster: u32 = 0 }{ .{ .codepoint = 'ម' }, .{ .codepoint = ' ' }, .{ .codepoint = 'ន' } };
    const indices = [_]usize{ 0, 1, 2 };
    try std.testing.expect(phraseOrigin(&pos, &adv, &indices, &cps, 22, 36, .before) == 0);
    try std.testing.expect(phraseOrigin(&pos, &adv, &indices, &cps, 22, 34, .none) == null);
    var pen: PhrasePen = .{};
    _ = pen.step(505.75, 10, true, 22);
    try std.testing.expectEqual(@as(f64, 527.75), pen.step(515.75, 229.75, false, 22));
}

test "sample 1 keeps natural word spacing only with sufficient leading padding" {
    const pos = [_]struct { x: f64 }{ .{ .x = 0 }, .{ .x = 65.1875 }, .{ .x = 75.1875 } };
    const adv = [_]struct { width: f64 }{ .{ .width = 65.1875 }, .{ .width = 10 }, .{ .width = 142.8125 } };
    var cps = [_]struct { codepoint: u32, cluster: u32 = 0 }{ .{ .codepoint = 'ស' }, .{ .codepoint = ' ' }, .{ .codepoint = 'ព' } };
    const indices = [_]usize{ 0, 1, 2 };
    try std.testing.expectEqual(@as(f64, -10), phraseOrigin(&pos, &adv, &indices, &cps, 22, 10, .before).?);
    try std.testing.expect(phraseOrigin(&pos, &adv, &indices, &cps, 22, 10, .none) == null);
    try std.testing.expect(phraseOrigin(&pos, &adv, &indices, &cps, 22, 9, .before) == null);
    cps[1].codepoint = 'ក';
    try std.testing.expect(phraseOrigin(&pos, &adv, &indices, &cps, 21, 10, .before) == null);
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
    try std.testing.expectEqual(@as(f64, -10), phraseOrigin(&pos, &adv, &indices, &cps, 22, 6, .before).?);
    try std.testing.expect(phraseOrigin(&pos, &adv, &indices, &cps, 22, 6, .after) == 0);
    try std.testing.expect(phraseOrigin(&pos, &adv, &indices, &cps, 22, 6, .none) == null);
    try std.testing.expect(phraseOrigin(&pos, &adv, &indices, &cps, 22, 5, .before) == null);
    try std.testing.expect(phraseOrigin(&pos, &adv, &indices, &cps, 22, 7, .before) == 0);
}

test "rounded 32 pt grid permits 28 px overhang but rejects 29" {
    const positions = [_]struct { x: f64 }{ .{ .x = 0 }, .{ .x = 200 } };
    var advances = [_]struct { width: f64 }{ .{ .width = 200 }, .{ .width = 208 } };
    const points = [_]struct { codepoint: u32, cluster: u32 }{ .{ .codepoint = 'ស', .cluster = 0 }, .{ .codepoint = 'ល', .cluster = 9 } };
    const indices = [_]usize{ 0, 1 };
    try std.testing.expect(phraseOrigin(&positions, &advances, &indices, &points, 38, 10, .before) == -28);
    advances[1].width = 209;
    try std.testing.expect(phraseOrigin(&positions, &advances, &indices, &points, 38, 10, .before) == null);
}

test "sample 34 numeric fields do not borrow adjacent whitespace" {
    const positions = [_]struct { x: f64 }{ .{ .x = 0 }, .{ .x = 27 }, .{ .x = 54 } };
    const advances = [_]struct { width: f64 }{ .{ .width = 27 }, .{ .width = 27 }, .{ .width = 27 } };
    const points = [_]struct { codepoint: u32, cluster: u32 }{ .{ .codepoint = '១', .cluster = 0 }, .{ .codepoint = '២', .cluster = 1 }, .{ .codepoint = '៣', .cluster = 2 } };
    const indices = [_]usize{ 0, 1, 2 };
    try std.testing.expect(phraseOrigin(&positions, &advances, &indices, &points, 22, 3, .before) == null);
}

pub const max_glyphs = 512;

/// M2e candidate. Convert one bounded CoreText run on a shape-cache miss.
/// The caller supplies scalar indices (Khmer and spaces are all BMP).
pub noinline fn placeInto(positions: anytype, advances: anytype, indices: anytype, points: anytype, cell: f64, columns: u16, side: Padding, automatic: bool, out: []f64) bool {
    if (positions.len == 0 or positions.len != advances.len or positions.len != indices.len or positions.len > max_glyphs or positions.len > out.len or points.len > Run.limit) return false;
    var scalars: [Run.limit]c.khmer_scalar_t = undefined;
    var glyphs: [max_glyphs]c.khmer_glyph_t = undefined;
    for (points, 0..) |p, i| scalars[i] = .{ .codepoint = p.codepoint, .cluster = p.cluster };
    for (positions, advances, indices, 0..) |p, a, idx, i| {
        if (idx < 0 or idx >= points.len) return false;
        glyphs[i] = .{ .x = p.x, .advance = a.width, .source = @intCast(idx) };
    }
    var n: usize = 0;
    const rc = c.khmer_place_v1(&scalars, points.len, &glyphs, positions.len, cell, columns, @intFromEnum(side), @intFromBool(automatic), out.ptr, out.len, &n);
    return rc == c.KHMER_OK and n == positions.len;
}

pub fn sharedRows(height: u32, baseline: u32, ascent: f64, descent: f64, em: f64) ?c.khmer_padding_t {
    var result: c.khmer_padding_t = undefined;
    if (c.khmer_row_metrics_v1(height, baseline, ascent, descent, em, &result) != c.KHMER_OK) return null;
    return result;
}

// A raster-aware host may request bounded fitting instead of borrowing
// more than the allowed blank. Go still validates every glyph in the run.
pub fn rasterPadding(positions: anytype, advances: anytype, cell: f64, columns: u16, side: Padding) Padding {
    if ((side != .before and side != .after) or positions.len == 0 or positions.len != advances.len) return side;
    const limit = cell * @as(f64, @floatFromInt(columns)) + @floor(cell * 0.75);
    for (positions, advances) |pos, advance| {
        if (pos.x + advance.width > limit) return .contained;
    }
    return side;
}

test "raster-aware padding keeps the shift limit and respects blocked runs" {
    const pos = [_]struct { x: f64 }{.{ .x = 200 }};
    var adv = [_]struct { width: f64 }{.{ .width = 208 }};
    try std.testing.expect(rasterPadding(&pos, &adv, 38, 10, .before) == .before);
    adv[0].width = 209;
    try std.testing.expect(rasterPadding(&pos, &adv, 38, 10, .before) == .contained);
    try std.testing.expect(rasterPadding(&pos, &adv, 38, 10, .after) == .contained);
    try std.testing.expect(rasterPadding(&pos, &adv, 38, 10, .none) == .none);
}

test "a trailing zero-advance mark cannot hide a wider base" {
    const pos = [_]struct { x: f64 }{ .{ .x = 0 }, .{ .x = 200 }, .{ .x = 395 } };
    const adv = [_]struct { width: f64 }{ .{ .width = 200 }, .{ .width = 210 }, .{ .width = 0 } };
    try std.testing.expect(rasterPadding(&pos, &adv, 38, 10, .before) == .contained);
    try std.testing.expect(rasterPadding(&pos, &adv, 38, 10, .after) == .contained);
    try std.testing.expect(rasterPadding(&pos, &adv, 38, 10, .none) == .none);
}
