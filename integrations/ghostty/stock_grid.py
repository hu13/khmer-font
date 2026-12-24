"""Keep the stock grid in a disposable native Zig host."""
from pathlib import Path
import sys

from isolate import replace


def prepare(host):
    if (host / "khmer-poc").exists():
        raise ValueError("stock grid requires KHMER_ENGINE=zig")
    grid = host / "src/font/SharedGrid.zig"
    replace(grid, '''    if (comptime @import("builtin").os.tag == .macos and @hasField(Face, "font")) {
        const flags = @import("../global.zig").khmer;
        if (flags.enabled and flags.natural and flags.auto_rows and !flags.mapping_only)
            result.reserveKhmerRows(alloc, flags.trace) catch {};
    }''', '    // Khmer stock grid. Preserve host metrics for every script.')
    renderer = host / "src/renderer/generic.zig"
    replace(renderer, "                        ink_batch.append(",
            "                        ink_batch.appendHeight(self.grid_metrics.cell_height,")
    replace(renderer, "                            )) break :glyphs;", """                            )) {
                                ink.fitHeight(self.cells.fg_rows[y + 1].items[first_quad..], self.grid_metrics.cell_height);
                                break :glyphs;
                            }""")


if __name__ == "__main__":
    prepare(Path(sys.argv[1]).resolve())
