// Run with the same khmer-c module as the Zig smoke tests, in ReleaseFast.
const std = @import("std");
const layout = @import("layout.zig");
const c = @cImport(@cInclude("time.h"));

fn now() i64 {
    var t: c.struct_timespec = undefined;
    if (c.clock_gettime(c.CLOCK_MONOTONIC, &t) != 0) unreachable;
    return t.tv_sec * 1_000_000_000 + t.tv_nsec;
}

pub fn main() void {
    const count = 62;
    var positions: [count]struct { x: f64 } = undefined;
    var advances: [count]struct { width: f64 } = undefined;
    var points: [count]struct { codepoint: u32, cluster: u32 } = undefined;
    var indices: [count]usize = undefined;
    for (0..count) |i| {
        positions[i].x = @floatFromInt(i * 16);
        advances[i].width = 16;
        points[i].cluster = @intCast(i);
        points[i].codepoint = if (i == 30 or i == 44) ' ' else 'ក';
        indices[i] = i;
    }
    const iterations = 100_000;
    for (0..5) |_| {
        const start = now();
        for (0..iterations) |_| {
            std.mem.doNotOptimizeAway(&positions);
            const ok = layout.phraseOrigin(&positions, &advances, &indices, &points, 22, 52, true);
            std.mem.doNotOptimizeAway(ok);
        }
        std.debug.print("phraseOrigin 62 glyphs {d} ns/run\n", .{@divTrunc(now() - start, iterations)});
    }
}
