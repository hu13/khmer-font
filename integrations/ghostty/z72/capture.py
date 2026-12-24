"""Background fixture. Run from the repository root with a presentation-only host."""
import json
import os
from pathlib import Path
import re
import select
import subprocess
import sys
import time
import tty

word = "សក្តានុពល"


def fixture(ready):
    time.sleep(.6)
    tty.setraw(0)
    os.write(1, b"\033[?25l\033[2J")
    widths = {}

    def put(row, col, text):
        os.write(1, f"\033[{row+1};{col+1}H{text}\033[6n".encode())
        buf = b""
        while not buf.endswith(b"R") and select.select([0], [], [], 2)[0]:
            buf += os.read(0, 64)
        match = re.fullmatch(rb"\033\[(\d+);(\d+)R", buf)
        assert match and int(match[1]) == row + 1, buf
        width = int(match[2]) - col - 1
        assert widths.setdefault(text, width) == width
        return width

    for i, top in enumerate(["ខ្ញុំ", "", "ខ្ញុំ", "ខ"]):
        x = 2 + 16 * i
        if top:
            put(1, x, top)
        if i:
            put(2, x, "ក្រ")
    for y, prefix in [(5, ""), (8, "|")]:
        width = put(y, 2, prefix + word)
        put(y, 18 + width, "|")
        put(y, 34, prefix + word + "|")
        put(y, 50, prefix + word + " ")
    put(12, 2, "Aក្រB")
    put(12, 18, "ដំណើរ")
    ready.write_text(json.dumps(widths, ensure_ascii=False, indent=2) + "\n")
    time.sleep(12)


def capture(app, helper, out, points=18):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    import measure
    import visual
    measure.check_presentation(app, True)
    out.mkdir(parents=True, exist_ok=True)
    for name, flags in [("stock", []), ("no-liga", ["--font-feature=-liga", "--font-feature=-calt"]),
                        ("sangam", ["--font-codepoint-map=U+1780-U+17FF=Khmer Sangam MN"])]:
        ready = out / (name + ".json")
        ready.unlink(missing_ok=True)
        cmd = [app, "--config-default-files=false", "--window-save-state=never", "--shell-integration=none",
               "--window-decoration=none", "--quit-after-last-window-closed=true", "--window-padding-x=0",
               "--window-padding-y=0", f"--font-size={points}", "--window-width=64", "--window-height=16",
               *flags, "-e", "/usr/bin/python3", str(Path(__file__).resolve()), str(ready.resolve())]
        env = {k: v for k,v in os.environ.items() if not k.startswith(("KHMER_", "M2E_"))}
        env["GHOSTTY_LOG"] = "stderr"
        with subprocess.Popen(cmd, env=env) as proc:
            try:
                for _ in range(80):
                    if ready.exists():
                        break
                    time.sleep(.1)
                else:
                    raise RuntimeError("missing terminal cursor reports")
                path = out / (name + "-selection.png")
                visual.capture(helper, proc.pid, path, True)
                path.replace(out / (name + ".png"))
            finally:
                if proc.poll() is None:
                    proc.terminate()


if __name__ == "__main__":
    if len(sys.argv) == 2:
        try:
            fixture(Path(sys.argv[1]))
        except Exception as exc:
            Path(sys.argv[1] + ".error").write_text(repr(exc))
            raise
    else:
        capture(*map(Path, sys.argv[1:4]), points=int(sys.argv[4]) if len(sys.argv) == 5 else 18)
