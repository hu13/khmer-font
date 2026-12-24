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
    run(false);
}

pub fn run(comptime shared: bool) void {
    const count = 62;
    var positions: [count]struct { x: f64 } = undefined;
    var advances: [count]struct { width: f64 } = undefined;
    var points: [count]struct { codepoint: u32, cluster: u32 } = undefined;
    var indices: [count]usize = undefined;
    for (0..count) |i| {
        positions[i].x = @floatFromInt(i * 16);
        advances[i].width = 16;
        points[i].cluster = @intCast(i);
        points[i].codepoint = 'ក';
        indices[i] = i;
    }
    if (shared) {
        std.debug.print("raster padding 62 glyphs ns/run", .{});
        for (0..5) |_| {
            const start = now();
            for (0..100000) |_| {
                std.mem.doNotOptimizeAway(&positions);
                std.mem.doNotOptimizeAway(&advances);
                std.mem.doNotOptimizeAway(layout.rasterPadding(&positions, &advances, 22, 44, .before));
            }
            std.debug.print(" {d}", .{@divTrunc(now() - start, 100000)});
        }
        std.debug.print("\n", .{});
    }
    const Case = struct {
        label: []const u8,
        columns: u16 = 45,
        padding: layout.Padding = .before,
        spaces: u8 = 0,
        expected: ?f64,
    };
    const cases = [_]Case{
        .{ .label = "in bounds", .columns = 52, .spaces = 2, .expected = 0 },
        .{ .label = "single word", .expected = -2 },
        .{ .label = "two words", .spaces = 1, .expected = -8 },
        .{ .label = "trailing blank", .padding = .after, .expected = 0 },
        .{ .label = "no room", .padding = .none, .expected = null },
        .{ .label = "dense contained", .columns = 42, .padding = .contained, .expected = 0 },
        .{ .label = "too wide", .columns = 44, .expected = null },
    };
    const iterations = 100_000;
    for (cases) |case| {
        points[30].codepoint = if (case.spaces > 0) ' ' else 'ក';
        points[44].codepoint = if (case.spaces > 1) ' ' else 'ក';
        if (layout.phraseOrigin(&positions, &advances, &indices, &points, 22, case.columns, case.padding) != case.expected)
            @panic("unexpected placement");
        var out: [count]f64 = undefined;
        if (shared) {
            const ok = layout.placeInto(&positions, &advances, &indices, &points, 22, case.columns, case.padding, true, &out);
            if (ok != (case.expected != null) or (ok and out[0] != case.expected.?)) @panic("unexpected native placement");
        }
        std.debug.print("{s} ns/run", .{case.label});
        for (0..5) |_| {
            const start = now();
            for (0..iterations) |_| {
                std.mem.doNotOptimizeAway(&positions);
                std.mem.doNotOptimizeAway(&points);
                if (shared) {
                    const ok = layout.placeInto(&positions, &advances, &indices, &points, 22, case.columns, case.padding, true, &out);
                    std.mem.doNotOptimizeAway(ok);
                    std.mem.doNotOptimizeAway(&out);
                } else {
                    const origin = layout.phraseOrigin(&positions, &advances, &indices, &points, 22, case.columns, case.padding);
                    if (origin) |shift| {
                        var pen: layout.PhrasePen = .{ .shift = shift };
                        for (positions, advances, indices, 0..) |p, a, k, i| out[i] = pen.step(p.x, a.width, points[k].codepoint == ' ', 22);
                        std.mem.doNotOptimizeAway(&out);
                    }
                    std.mem.doNotOptimizeAway(origin);
                }
            }
            std.debug.print(" {d}", .{@divTrunc(now() - start, iterations)});
        }
        std.debug.print("\n", .{});
    }
}
