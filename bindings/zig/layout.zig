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

const native = @import("khmer_native.zig");
pub const MappingCache = native.Cache(Run);
pub const fitsRun = native.fitsRun;
pub const rowPadding = native.rowPadding;
pub const PhrasePen = native.PhrasePen;
pub const Padding = native.Padding;
pub const availablePadding = native.availablePadding;
pub const phraseOrigin = native.phraseOrigin;
pub const max_glyphs = native.max_glyphs;
pub const rasterPadding = native.rasterPadding;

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

pub fn fitRaster(left: i32, bottom: i32, right: i32, top: i32, width: i32, height: i32, baseline: i32) ?c.khmer_fit_t {
    var fit: c.khmer_fit_t = undefined;
    if (c.khmer_fit_v1(left, bottom, right, top, width, height, baseline, &fit) != c.KHMER_OK) return null;
    return fit;
}
