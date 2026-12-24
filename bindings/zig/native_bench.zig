const std = @import("std");
const bench = @import("phrase_bench.zig");
pub fn main() void {
    mapping(layout);
    std.debug.print("Pure Zig mapping\n", .{});
    mapping(@import("khmer_native.zig"));
    std.debug.print("Zig reference with output\n", .{});
    bench.run(false);
    std.debug.print("Zig packing + C + Go with output\n", .{});
    bench.run(true);
}

const layout = @import("layout.zig");
const c = @cImport({
    @cInclude("time.h");
    @cInclude("stdlib.h");
});

fn now() i64 {
    var t: c.struct_timespec = undefined;
    if (c.clock_gettime(if (@hasDecl(c, "CLOCK_MONOTONIC_RAW")) c.CLOCK_MONOTONIC_RAW else c.CLOCK_MONOTONIC, &t) != 0) unreachable;
    return t.tv_sec * 1_000_000_000 + t.tv_nsec;
}

fn mapping(comptime impl: type) void {
    // 60 three-scalar groups, 120 columns. Include input packing and
    // output consumption for both the existing path and cache hits/misses.
    const Mode = enum { empty, uncached, cold, warm };
    var samples: [1000]i64 = undefined;
    var cache: impl.MappingCache = .{};
    for ([_]Mode{ .empty, .uncached, .cold, .warm }) |mode| {
        if (impl != layout and mode == .empty) continue;
        for (&samples, 0..) |*ns, i| {
            const begin = now();
            if (mode == .empty) {
                var n: usize = undefined;
                var dst: [1]layout.Cluster = undefined;
                _ = layout.layoutInto("", &.{0}, &dst, &n) catch unreachable;
                ns.* = now() - begin;
                if (n != 0) @panic("unexpected empty mapping");
                continue;
            }
            var run: impl.Run = .{};
            for (0..180) |col| {
                const word = [_]u21{ 'ក', '្', 'រ' };
                const cp = if (mode == .cold and col == 0 and i % 2 == 0) 'ខ' else word[col % 3];
                _ = run.append(cp, @intCast(col / 3 * 2 + @intFromBool(col % 3 == 2)));
            }
            std.mem.doNotOptimizeAway(&run);
            const groups = (if (mode == .uncached) run.map(120) else cache.map(&run, 120)) catch unreachable;
            std.mem.doNotOptimizeAway(&run);
            ns.* = now() - begin;
            if (groups != 60 or run.columns[179] != 118) @panic("wrong dense row");
        }
        if (c.getenv("KHMER_RAW_SAMPLES") != null) {
            std.debug.print("{s} ns", .{@tagName(mode)});
            for (samples) |ns| std.debug.print(" {d}", .{ns});
            std.debug.print("\n", .{});
        }
        std.mem.sort(i64, &samples, {}, std.sort.asc(i64));
        std.debug.print("mapping {s} median {d} p95 {d} ns\n", .{ @tagName(mode), samples[499], samples[949] });
    }
}
