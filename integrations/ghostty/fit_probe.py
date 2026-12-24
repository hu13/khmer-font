"""Time the inline fitting segment of an existing disposable row probe."""
from pathlib import Path
import subprocess
import sys

from isolate import REV


def instrument(code):
    anchor = '                    if (khmer and @hasField(shaderpkg.CellText, "fit_x") and run.khmer_natural and global.khmer.auto_rows) {'
    if code.count(anchor) != 1 or "timing.emit_ns" not in code or "timing.fit_ns" in code:
        raise ValueError("expected the patched row probe")
    return code.replace(anchor, '''                    const fit_sample = sampled and khmer and (run.khmer_natural or run.khmer_fit);
                    const fit_start = if (fit_sample) timing.now() else 0;
                    defer if (fit_sample) {
                        timing.fit_ns += timing.now() - fit_start;
                        timing.fit_sites += 1;
                    };
''' + anchor)


def prepare(host):
    if subprocess.check_output(["git", "-C", host, "rev-parse", "HEAD"], text=True).strip() != REV:
        raise ValueError("expected pinned diagnostic checkout")
    probe = host / "src/m2e.zig"
    renderer = host / "src/renderer/generic.zig"
    src = probe.read_text()
    anchor = '        std.debug.print("M6_ROWS'
    if src.count(anchor) != 1 or "M6_FIT" in src or src.count("    rows = 0;") != 1:
        raise ValueError("run once on the full host after row_probe.py")
    code = instrument(renderer.read_text())
    for field in ("fit_ns", "fit_sites"):
        src += f"pub threadlocal var {field}: u64 = 0;\n"
        src = src.replace("    rows = 0;", f"    {field} = 0;\n    rows = 0;")
    src = src.replace(anchor, r'''        std.debug.print("M6_FIT {d} {d} {d}\n", .{ begin, fit_ns, fit_sites });
''' + anchor)
    renderer.write_text(code)
    probe.write_text(src)


if __name__ == "__main__":
    prepare(Path(sys.argv[1]).resolve())
