// Metal uses an 8-bit horizontal scale with 255 denoting native size.
// Only transform complete runs of text quads in the transient row buffer.
const std = @import("std");

pub fn contain(quads: anytype, start: u16, columns: u16, cell: u32) bool {
    if (quads.len == 0 or quads.len > 512 or columns == 0 or cell == 0 or cell > 32767 / @as(u32, columns)) return false;
    const room: i32 = @intCast(cell * columns);
    var right: i32 = 0;
    var left: i32 = 0;
    for (quads) |q| {
        if (q.atlas != .grayscale or q.fit_x != 255 or q.glyph_size[0] > 32767 or
            q.grid_pos[0] < start or q.grid_pos[0] - start >= columns) return false;
        const x = @as(i32, @intCast((q.grid_pos[0] - start) * cell)) + q.bearings[0];
        left = @min(left, x);
        right = @max(right, x + @as(i32, @intCast(q.glyph_size[0])));
    }
    if (right <= room) return false;
    // Reserve one device pixel for rounding. Never crush a narrow cluster.
    const scale = @divTrunc((room - 1) * 255, right - left);
    if (scale < 230) return false;
    for (quads) |*q| {
        const anchor: i32 = @intCast((q.grid_pos[0] - start) * cell);
        const x = anchor + q.bearings[0] - left;
        q.bearings[0] = @intCast(@divTrunc(x * scale + 127, 255) - anchor);
        q.fit_x = @intCast(scale);
    }
    return true;
}

const TestQuad = struct {
    grid_pos: [2]u16,
    bearings: [2]i16,
    glyph_size: [2]u32,
    fit_x: u8 = 255,
    atlas: enum { grayscale, color } = .grayscale,
};

test "whole run shares one scale, preserving source columns and stacked marks" {
    var q = [_]TestQuad{
        .{ .grid_pos = .{ 4, 1 }, .bearings = .{ -1, 10 }, .glyph_size = .{ 29, 12 } },
        .{ .grid_pos = .{ 9, 1 }, .bearings = .{ 0, 20 }, .glyph_size = .{ 29, 12 } },
        .{ .grid_pos = .{ 9, 1 }, .bearings = .{ 0, 31 }, .glyph_size = .{ 14, 8 } },
    };
    const old = q;
    try std.testing.expect(contain(&q, 4, 6, 22));
    try std.testing.expectEqual(q[1].bearings[0], q[2].bearings[0]);
    for (q, old) |a, b| {
        try std.testing.expectEqual(q[0].fit_x, a.fit_x);
        try std.testing.expectEqual(b.grid_pos, a.grid_pos);
        try std.testing.expectEqual(b.bearings[1], a.bearings[1]);
        try std.testing.expectEqual(b.glyph_size, a.glyph_size);
        const x = @as(i32, a.grid_pos[0] - 4) * 22 + a.bearings[0];
        try std.testing.expect(x >= 0 and x * 255 + @as(i32, @intCast(a.glyph_size[0])) * a.fit_x <= 132 * 255);
    }
    const fitted = q;
    try std.testing.expect(!contain(&q, 4, 6, 22));
    try std.testing.expectEqualDeep(fitted, q);
}

test "native fit, excessive shrink and unsupported inputs are atomic" {
    const quad: TestQuad = .{ .grid_pos = .{ 0, 0 }, .bearings = .{ 0, 10 }, .glyph_size = .{ 22, 12 } };
    var q = [_]TestQuad{ quad, quad };
    const old = q;
    try std.testing.expect(!contain(&q, 0, 1, 22));
    try std.testing.expect(!contain(&q, 0, 1, 10));
    try std.testing.expect(!contain(&q, 0, 0, 22));
    try std.testing.expect(!contain(&q, 0, 1, 32768));
    try std.testing.expectEqualDeep(old, q);
    q[1].atlas = .color;
    try std.testing.expect(!contain(&q, 0, 1, 21));
    try std.testing.expectEqual(@as(u8, 255), q[0].fit_x);
}
