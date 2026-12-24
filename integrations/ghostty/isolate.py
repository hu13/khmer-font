"""Prepare disposable Ghostty controls for the ASCII regression investigation."""
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
REV = "3b9972e41e7644502d808d324c3ba61697d490cd"


def replace(path, old, new):
    text = path.read_text()
    if text.count(old) != 1:
        raise ValueError(f"unexpected source in {path}")
    path.write_text(text.replace(old, new))


def prepare(host, mode):
    def git(*args):
        return subprocess.check_output(["git", "-C", host, *args], text=True).strip()

    if git("rev-parse", "HEAD") != REV or git("status", "--porcelain"):
        raise ValueError("use a clean disposable pinned worktree")
    if mode == "full":
        subprocess.run([HERE / "prepare.sh", host], check=True)
    elif mode == "metal":
        for patch in ("renderer.patch", "ink.patch"):
            git("apply", "--include=src/renderer/metal/shaders.zig",
                "--include=src/renderer/shaders/shaders.metal", str(HERE / patch))
    elif mode not in ("stock", "runtime"):
        raise ValueError(mode)
    for script in ("instrument.py", "redraw_probe.py"):
        subprocess.run([sys.executable, HERE / script, host], check=True)
    src = host / "src"
    if mode == "runtime":
        # Force a reference so the linker retains the archive and its startup
        # code. Never call Go or change the stock rendering path.
        (host / "khmer-poc").mkdir()
        subprocess.run(["go", "build", "-buildmode=c-archive", "-o",
                        host / "khmer-poc/libkhmer.a", "./ffi/go"], cwd=HERE.parents[1], check=True)
        git("apply", "--include=src/build/GhosttyLib.zig", str(HERE / "renderer.patch"))
        init = "pub fn init(opts: InitOpts) !void {"
        replace(src / "global.zig", init, init + '''
    const symbol = @extern(*const u8, .{ .name = "khmer_layout_v1" });
    std.mem.doNotOptimizeAway(symbol);''')
    replace(src / "renderer/Thread.zig", "    t.drawFrame(false);\n    probe.finish(begin);",
            "    const updated = probe.now();\n    t.drawFrame(false);\n    probe.finish(begin, updated);")
    probe = src / "m2e.zig"
    replace(probe, "pub fn finish(begin: u64) void {", """pub fn now() u64 {
    return clock_gettime_nsec_np(4);
}
pub fn finish(begin: u64, updated: u64) void {""")
    replace(probe, '        std.debug.print("M2E_REDRAW', r'''        std.debug.print("M2E_PHASE {d} {d} {d}\n", .{marker, updated - begin, elapsed - (updated - begin)});
        std.debug.print("M2E_REDRAW''')


if __name__ == "__main__":
    prepare(Path(sys.argv[1]).resolve(), sys.argv[2])
