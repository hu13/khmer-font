"""Add only to disposable instrument.py builds for interleaved redraw trials."""
from pathlib import Path
import sys

root = Path(sys.argv[1]) / "src"
probe = root / "m2e.zig"
renderer = root / "renderer/generic.zig"
s = probe.read_text()
assert "M2E_FRAME" in s and "M2E_REDRAW" not in s
s = s.replace("pub fn start()", """pub threadlocal var rows: usize = 0;
pub threadlocal var marker: u32 = 0;
pub fn start()""").replace("    maps = 0;", "    rows = 0;\n    marker = 0;\n    maps = 0;")
s = s.replace('    std.debug.print("M2E_FRAME', r'''    if (rows == 40 and marker >= 'A' and marker <= 'H') {
        std.debug.print("M2E_REDRAW {d} {d} {d} {d} {d}\n", .{marker,elapsed,maps,places,misses});
    }
    std.debug.print("M2E_FRAME''')
text = renderer.read_text()
needle = "            const cells_raw = cells_slice.items(.raw);"
assert text.count(needle) == 1
text = text.replace(needle, needle + """
            if (cells_len == 120) {
                const measurement = @import("../m2e.zig");
                measurement.rows += 1;
                if (y == 0) measurement.marker = cells_raw[0].codepoint();
            }""")
probe.write_text(s)
renderer.write_text(text)
