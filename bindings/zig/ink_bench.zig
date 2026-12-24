const std = @import("std");
const ink = @import("ink.zig");
const c = @cImport(@cInclude("time.h"));

fn now() i64 {
    var t: c.struct_timespec = undefined;
    if (c.clock_gettime(c.CLOCK_MONOTONIC, &t) != 0) unreachable;
    return t.tv_sec * 1_000_000_000 + t.tv_nsec;
}

pub fn main() void {
    const Quad = struct { grid_pos: [2]u16, bearings: [2]i16, glyph_size: [2]u32, fit_x: u8 = 255, bools: struct { khmer_scaled: bool = false } = .{}, atlas: enum { grayscale, color } = .grayscale };
    inline for (.{ 6, 62 }) |n| {
        var original: [n]Quad = undefined;
        for (&original, 0..) |*q, i| q.* = .{ .grid_pos = .{ @intCast(i), 0 }, .bearings = .{ 0, 12 }, .glyph_size = .{ 20, 14 } };
        for ([_]u32{ 20, 29, 220 }) |width| {
            original[n - 1].glyph_size[0] = width;
            std.debug.print("{d} quads final width {d} ns/run", .{ n, width });
            for (0..5) |_| {
                const start = now();
                for (0..100000) |_| {
                    std.mem.doNotOptimizeAway(&original);
                    var q = original;
                    const adjusted = ink.contain(&q, 0, n, 22);
                    std.mem.doNotOptimizeAway(adjusted);
                    std.mem.doNotOptimizeAway(&q);
                }
                std.debug.print(" {d}", .{@divTrunc(now() - start, 100000)});
            }
            std.debug.print("\n", .{});
        }
    }
}
