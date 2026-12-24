"""Run only with the disposable instrument.py builds. No system clipboard."""
import base64
import json
import math
import os
from pathlib import Path
import re
import statistics
import subprocess
import sys
import time
import termios

WORD = "សក្តានុពល"
MIXED = "Aក្រB"


def fixture(case, dimensions):
    attrs = termios.tcgetattr(0)
    attrs[3] &= ~(termios.ECHO | termios.ICANON)
    termios.tcsetattr(0, termios.TCSAFLUSH, attrs)
    time.sleep(0.65)
    size = os.get_terminal_size()
    dimensions.write_text(json.dumps(list(size)))
    os.write(1, b"\033[?25l\033[2J\033[H")
    if case == "selection":
        os.write(1, (MIXED + "\r\n06  " + WORD + "\r\n" + WORD + "|\033[6;1H").encode())
        time.sleep(10)
        return
    for i in range(100):
        # Alternate the ASCII row marker so the grid changes, reusing Khmer runs.
        word, count = {
            "ascii": ("abcdef", 19),
            "mixed": ("abc" + WORD, 11),
            "dense": (WORD, 19),
            "occupied": (WORD + "|", 16),
        }[case]
        line = str(i % 2) + "  " + word * count
        frame = "\033[?2026h\033[H" + "\r\n".join([line] * 40) + "\033[?2026l"
        os.write(1, frame.encode())
        time.sleep(0.025)
    time.sleep(0.25)


def measure(app, mode, case, out):
    selection = case == "selection"
    env = dict(os.environ, GHOSTTY_LOG="stderr")
    for key in list(env):
        if key.startswith("KHMER_") or key == "M2E_SELECTION":
            del env[key]
    if mode == "shared":
        env.update(KHMER_POC="1", KHMER_NATURAL="1", KHMER_AUTO_ROWS="1")
    if selection:
        env["M2E_SELECTION"] = "1"
    prefix = out / (mode + "-" + case)
    dimensions = prefix.with_suffix(".json")
    args = [app, "--config-default-files=false", "--window-save-state=never",
            "--shell-integration=none", "--quit-after-last-window-closed=true",
            "--window-decoration=none", "--window-vsync=false", "--resize-overlay=never",
            "--window-padding-x=0", "--window-padding-y=0", "--window-inherit-font-size=false",
            "--copy-on-select=primary", "--font-size=" + ("18" if selection else "8"),
            "--window-width=" + ("40" if selection else "120"),
            "--window-height=" + ("9" if selection else "40"),
            "-e", "/usr/bin/python3", str(Path(__file__).resolve()), "fixture", case, str(dimensions)]
    with prefix.with_suffix(".log").open("wb") as log:
        subprocess.run(args, env=env, stdout=log, stderr=log, check=True, timeout=30)
    logs = prefix.with_suffix(".log").read_text(errors="replace")
    size = json.loads(dimensions.read_text())
    if selection:
        samples = [(int(n), base64.b64decode(text).decode()) for n, text in
                   re.findall(r"M2E_SELECTION (\d+) ([A-Za-z0-9+/=]+)", logs)]
        expected = [MIXED, WORD, MIXED, WORD[-1], "|", WORD[-1] + "|", "|"]
        if any(s not in expected for _, s in samples):
            raise ValueError("unexpected selection in fixture window")
        copies = re.findall(r"M2E_COPY (\d)", logs)
        return dict(size=size, selections=samples, copies=copies, passed=copies == ["1"] * len(expected) and
                    [s for _, s in samples] == expected and samples[2][0] != samples[0][0])
    frames = [list(map(int, m)) for m in re.findall(r"M2E_FRAME (\d+) (\d+) (\d+) (\d+)", logs)]
    if len(frames)<90 or size != [120,40]:
        raise ValueError((case, size, len(frames)))
    times = sorted(f[0] for f in frames)
    return dict(size=size, grid_calls=logs.count("M2E_GRID"), median_ns=statistics.median(times),
                p95_ns=times[math.ceil(.95*len(times))-1], frames=frames)


if __name__ == "__main__":
    if sys.argv[1] == "fixture":
        fixture(sys.argv[2], Path(sys.argv[3]))
    else:
        stock, candidate, folder = sys.argv[1:]
        out = Path(folder)
        out.mkdir()
        report = {}
        for case in ("selection", "ascii", "mixed", "dense", "occupied"):
            for mode, app in (("stock", stock), ("disabled", candidate), ("shared", candidate)):
                result = measure(app, mode, case, out)
                report[mode + "-" + case] = result
                print(mode, case, {k:v for k,v in result.items() if k!="frames"}, flush=True)
                (out / "report.json").write_text(json.dumps(report, ensure_ascii=False)+"\n")
                if case != "selection" and result["grid_calls"] != int(mode == "shared"):
                    raise ValueError("missing or repeated grid instrumentation")
                if case == "selection":
                    if not result["passed"]:
                        raise ValueError("selection, private copy or resize mismatch")
                elif mode != "shared" or case == "ascii":
                    if any(any(frame[1:]) for frame in result["frames"]):
                        raise ValueError("unexpected run calls")
                else:
                    active = [frame for frame in result["frames"] if frame[1]]
                    if not active or not active[0][2] or any(frame[2] != frame[3] for frame in active):
                        raise ValueError("placement and eligible cache misses disagree")
                    if any(frame[2] for frame in active[1:]):
                        raise ValueError("warm workload repeated placement")
