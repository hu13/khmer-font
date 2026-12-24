const std = @import("std");
const overflow = @import("overflow.zig");
const fixture = @import("overflow_test.zig");
const c = @cImport(@cInclude("time.h"));
fn now() i64 {
    var t: c.struct_timespec = undefined;
    if (c.clock_gettime(c.CLOCK_MONOTONIC, &t) != 0) unreachable;
    return t.tv_sec * 1_000_000_000 + t.tv_nsec;
}
pub fn main() void {
    inline for (.{ 80, 160 }) |cols| {
        var current: [cols]fixture.Quad = undefined;
        var other: [cols]fixture.Quad = undefined;
        for (0..cols) |x| {
            current[x] = .{ .grid_pos = .{ @intCast(x), 1 }, .bearings = .{ 0, if (x % 3 == 0) 42 else 24 } };
            other[x] = .{ .grid_pos = .{ @intCast(x), 0 }, .bearings = .{ 0, if (x % 2 == 0) 11 else 23 } };
        }
        var rows = [_]fixture.Row{ .{ .items = &other }, .{ .items = &current }, .{ .items = &other } };
        const bg = std.mem.zeroes([cols * 3][4]u8);
        std.debug.print("{d} columns mark and resolve ns/row", .{cols});
        for (0..5) |_| {
            const start = now();
            for (0..10000) |_| {
                std.mem.doNotOptimizeAway(&current);
                overflow.mark(&current, 0, 40);
                overflow.resolve(&rows, &bg, 1, cols, 18, 40, null);
                std.mem.doNotOptimizeAway(&current);
            }
            std.debug.print(" {d}", .{@divTrunc(now() - start, 10000)});
        }
        std.debug.print("\n", .{});
    }
}
