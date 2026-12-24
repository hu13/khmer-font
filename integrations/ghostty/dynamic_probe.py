"""Instrument only disposable fixtures at the pinned revision."""
from pathlib import Path
import sys

import background
import isolate


def prepare(host, mode, *, foreground=False):
    if mode not in ("stock", "full"):
        raise ValueError(mode)
    isolate.prepare(host, mode)
    if not foreground:
        background.prepare(host)
    src = host / "src"
    probe = src / "m2e.zig"
    replace = isolate.replace
    replace(src / "global.zig", "        std.heap.c_allocator\n",
            '        @import("m2e.zig").allocator\n')
    replace(probe, "    rows = 0;", """    allocations = 0;
    row_allocations = 0;
    hits = 0;
    faults = 0;
    rows = 0;""")
    replace(probe, "    if (rows == 40", r'''    std.debug.print("M6_DYNAMIC {d} {d} {d} {d} {d} {d} {d} {d} {d} {d} {d}\n", .{
        begin, elapsed, rows, marker, allocations, row_allocations, hits, faults, maps, places, misses,
    });
    if (rows == 40''')
    with probe.open("a") as f:
        f.write("""
pub threadlocal var allocations: usize = 0;
pub threadlocal var row_allocations: usize = 0;
pub threadlocal var hits: usize = 0;
pub threadlocal var faults: usize = 0;
const backing = std.heap.c_allocator;
pub const allocator: std.mem.Allocator = .{
    .ptr = backing.ptr,
    .vtable = &.{
        .alloc = countAlloc,
        .resize = backing.vtable.resize,
        .remap = countRemap,
        .free = backing.vtable.free,
    },
};
fn countAlloc(ctx: *anyopaque, n: usize, a: std.mem.Alignment, ra: usize) ?[*]u8 {
    const p = backing.vtable.alloc(ctx, n, a, ra) orelse return null;
    allocations +%= 1;
    return p;
}
fn countRemap(ctx: *anyopaque, buf: []u8, a: std.mem.Alignment, n: usize, ra: usize) ?[*]u8 {
    const p = backing.vtable.remap(ctx, buf, a, n, ra) orelse return null;
    if (p != buf.ptr) allocations +%= 1;
    return p;
}
""")
    renderer = src / "renderer/generic.zig"
    text = renderer.read_text()
    start = text.index("        fn rebuildRow(")
    signature = text[start:text.index(") !void {", start) + len(") !void {")]
    replace(renderer, signature, signature + '''
            const counter = @import("../m2e.zig");
            const before = counter.allocations;
            defer counter.row_allocations += counter.allocations - before;''')
    replace(renderer, "            if (cells_len == 120) {",
            "            if (cells_len == 80 or cells_len == 120 or cells_len == 160) {")
    replace(renderer, "if (y == 0) measurement.marker", "if (y == 39) measurement.marker")
    replace(src / "font/shaper/Cache.zig", "    return self.map.get(run.hash);", '''
    const probe = @import("../../m2e.zig");
    const result = self.map.get(run.hash);
    if (result != null) probe.hits += 1 else probe.faults += 1;
    return result;''')


if __name__ == "__main__":
    if sys.argv[3:] not in ([], ["--foreground"]):
        raise SystemExit("expected optional --foreground")
    prepare(Path(sys.argv[1]).resolve(), sys.argv[2], foreground=bool(sys.argv[3:]))
