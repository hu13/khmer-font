"""Split updateFrame in disposable, already instrumented dynamic hosts."""
from pathlib import Path
import subprocess
import sys

from isolate import REV


def prepare(host):
    if subprocess.check_output(["git", "-C", host, "rev-parse", "HEAD"], text=True).strip() != REV:
        raise ValueError("expected pinned diagnostic checkout")
    probe = host / "src/m2e.zig"
    renderer = host / "src/renderer/generic.zig"
    src = probe.read_text()
    code = renderer.read_text()
    if "M6_DYNAMIC" not in src or "M6_SPLIT" in src:
        raise ValueError("run once after dynamic_probe.py")
    for index, (anchor, after) in enumerate([
        ("                state.lockDemand(global.io());", False),
        ("                state.lockDemand(global.io());", True),
        ("            self.terminal_state.endUpdate();", True),
        ("            for (\n                0..,\n                row_raws[0..row_len],", False),
        ("            // Setup our cursor rendering information.", False),
    ]):
        if code.count(anchor) != 1:
            raise ValueError(f"unexpected source at checkpoint {index}")
        stamp = ' ' * (len(anchor) - len(anchor.lstrip())) + f'@import("../m2e.zig").stamp({index});'
        code = code.replace(anchor, "\n".join([anchor, stamp] if after else [stamp, anchor]))
    anchor = '    std.debug.print("M6_DYNAMIC'
    if src.count(anchor) != 1 or src.count("    rows = 0;") != 1:
        raise ValueError("unexpected probe")
    src = src.replace("    rows = 0;", "    checkpoints = @splat(0);\n    rows = 0;")
    src = src.replace(anchor, r'''    if (rows == 40 and (marker == 'A' or marker == 'B')) {
        std.debug.print("M6_SPLIT {d} {d} {d} {d} {d} {d}\n", .{
            begin, checkpoints[0], checkpoints[1], checkpoints[2], checkpoints[3], checkpoints[4],
        });
    }
''' + anchor)
    probe.write_text(src + """
threadlocal var checkpoints: [5]u64 = @splat(0);
pub fn stamp(comptime index: usize) void {
    checkpoints[index] = now();
}
""")
    renderer.write_text(code)


if __name__ == "__main__":
    prepare(Path(sys.argv[1]).resolve())
