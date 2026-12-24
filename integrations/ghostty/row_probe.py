"""Sample eight rows of the mixed scroll fixture in disposable update probes."""
from pathlib import Path
import re
import subprocess
import sys

from isolate import REV


def instrument(code):
    def insert(anchor, snippet):
        nonlocal code
        if code.count(anchor) != 1:
            raise ValueError(f"unexpected renderer at {anchor}")
        code = code.replace(anchor, snippet + anchor)

    insert("            const before = counter.allocations;", """            const row_start = if (y % 5 == 0) counter.now() else 0;
            defer if (row_start != 0) {
                counter.sample_ns += counter.now() - row_start;
                counter.sample_rows += 1;
            };
""")
    insert("            var run_iter = self.font_shaper.runIterator(run_iter_opts);", """            const timing = @import("../m2e.zig");
            const sampled = y % 5 == 0;
""")
    code, count = re.subn(
        r"try (run_iter\.next(?:ForRow)?\(self\.alloc(?:, khmer)?\));",
        r"""timed_run: {
                const t0 = if (sampled) timing.now() else 0;
                const result = try \1;
                if (sampled) timing.iter_ns += timing.now() - t0;
                break :timed_run result;
            };""", code)
    if count != 3:
        raise ValueError("expected three iterator sites")
    insert("                    const shaped_cells = shaper_cells orelse break :glyphs;", """                    const glyph_start = if (sampled) timing.now() else 0;
                    defer if (sampled) {
                        timing.emit_ns += timing.now() - glyph_start;
                        timing.emit_sites += 1;
                    };
""")
    anchor = "                        self.font_shaper_cache.get(run) orelse"
    if code.count(anchor) != 2:
        raise ValueError("expected two cache sites")
    return code.replace(anchor, """                        (cache_lookup: {
                            const t0 = if (sampled) timing.now() else 0;
                            const result = self.font_shaper_cache.get(run);
                            if (sampled) {
                                timing.lookup_ns += timing.now() - t0;
                                timing.lookups += 1;
                            }
                            break :cache_lookup result;
                        }) orelse""")


def prepare(host):
    if subprocess.check_output(["git", "-C", host, "rev-parse", "HEAD"], text=True).strip() != REV:
        raise ValueError("expected pinned diagnostic checkout")
    probe = host / "src/m2e.zig"
    renderer = host / "src/renderer/generic.zig"
    src = probe.read_text()
    anchor = '        std.debug.print("M6_SPLIT'
    if src.count(anchor) != 1 or "M6_ROWS" in src or src.count("    rows = 0;") != 1:
        raise ValueError("run once after update_probe.py")
    code = instrument(renderer.read_text())
    fields = ("sample_rows", "sample_ns", "iter_ns", "lookup_ns", "emit_ns", "lookups", "emit_sites")
    for field in fields:
        src += f"pub threadlocal var {field}: u64 = 0;\n"
        src = src.replace("    rows = 0;", f"    {field} = 0;\n    rows = 0;")
    src = src.replace(anchor, r'''        std.debug.print("M6_ROWS {d} {d} {d} {d} {d} {d} {d} {d}\n", .{
            begin, sample_rows, sample_ns, iter_ns, lookup_ns, emit_ns, lookups, emit_sites,
        });
''' + anchor)
    renderer.write_text(code)
    probe.write_text(src)


if __name__ == "__main__":
    prepare(Path(sys.argv[1]).resolve())
