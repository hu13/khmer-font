const std = @import("std");
const bench = @import("phrase_bench.zig");
pub fn main() void {
    std.debug.print("Zig reference with output\n", .{});
    bench.run(false);
    std.debug.print("Zig packing + C + Go with output\n", .{});
    bench.run(true);
}
