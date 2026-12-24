const std = @import("std");
const overflow = @import("overflow.zig");
const expect = std.testing.expect;

pub const Quad = struct {
    grid_pos: [2]u16 = .{ 1, 0 },
    bearings: [2]i16 = .{ 0, 20 },
    glyph_size: [2]u32 = .{ 10, 10 },
    fit_x: u8 = 255,
    fit_y: u8 = 255,
    atlas: enum { grayscale, color } = .grayscale,
    bools: struct { khmer_row: bool = false, khmer_bound: bool = false, khmer_overflow: bool = false } = .{},
};
pub const Row = struct { items: []Quad = &.{} };

test "neighbor edits release previously blocked ink without mutating geometry" {
    var current = [_]Quad{ .{}, .{ .bearings = .{ 0, 43 } }, .{ .bearings = .{ 0, 8 } } };
    var obstacle = [_]Quad{.{ .bearings = .{ 0, 12 } }};
    var rows = [_]Row{ .{}, .{ .items = &current }, .{} };
    var bg = std.mem.zeroes([12][4]u8);
    overflow.mark(&current, 1, 40);
    try expect(current[0].bools.khmer_row and !current[0].bools.khmer_overflow);
    for ([_]bool{ false, true, false }) |blocked| {
        rows[0].items = if (blocked) &obstacle else &.{};
        overflow.resolve(&rows, &bg, 1, 4, 18, 40, null);
        try expect(current[1].bools.khmer_bound == blocked);
        try expect(!current[2].bools.khmer_bound);
        try expect(current[1].bearings[1] == 43);
    }
    obstacle[0].bearings[1] = 37;
    rows[2].items = &obstacle;
    overflow.resolve(&rows, &bg, 1, 4, 18, 40, null);
    try expect(current[2].bools.khmer_bound);
    obstacle[0].grid_pos[0] = 2;
    overflow.resolve(&rows, &bg, 1, 4, 18, 40, null);
    try expect(!current[2].bools.khmer_bound);
    bg[9][3] = 255;
    overflow.resolve(&rows, &bg, 1, 4, 18, 40, .{ .x = 1, .y = 0 });
    try expect(current[1].bools.khmer_bound and current[2].bools.khmer_bound);
}

test "edges, large grids and excessive extensions stay inside" {
    var quads = [_]Quad{ .{ .bearings = .{ -2, 42 } }, .{ .bearings = .{ 0, 8 } }, .{ .bearings = .{ 0, 4 } } };
    const bg = std.mem.zeroes([8][4]u8);
    overflow.mark(&quads, 0, 40);
    const rows = [_]Row{ .{ .items = &quads }, .{} };
    overflow.resolve(&rows, &bg, 0, 4, 18, 40, null);
    try expect(quads[0].bools.khmer_bound and !quads[1].bools.khmer_bound and quads[2].bools.khmer_bound);
    overflow.resolve(&rows, &bg, 0, 2048, 18, 40, null);
    for (quads) |q| try expect(q.bools.khmer_bound);
}
