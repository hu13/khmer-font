"""Run only with the disposable instrument.py builds. No system clipboard."""
import base64
import json
import math
import mmap
import os
from pathlib import Path
import re
import statistics
import subprocess
import sys
import time
import termios

import visual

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
        visual.checkpoint(dimensions, case)
        return
    cases = ("ascii", "mixed", "dense", "occupied") if case == "redraw" else (case,)
    redraw = case == "redraw" or (case == "ascii" and os.environ.get("M2E_PHASE") == "1")
    for index, name in enumerate(cases):
        word, count = {
            "ascii": ("abcdef", 19),
            "mixed": ("abc" + WORD, 11),
            "dense": (WORD, 19),
            "occupied": (WORD + "|", 16),
        }[name]
        for i in range(60 if redraw else 100):
            marker = chr(65 + 2 * index + i % 2) if redraw else str(i % 2)
            line = marker + "  " + word * count
            # A shorter workload must not inherit the previous right edge.
            clear = "\033[2J" if i == 0 else ""
            frame = "\033[?2026h" + clear + "\033[H" + "\r\n".join([line] * 40) + "\033[?2026l"
            os.write(1, frame.encode())
            time.sleep(0.020 if redraw else 0.025)
        visual.checkpoint(dimensions, name)
    time.sleep(0.25)


def check_presentation(app, background):
    with open(app, "rb") as source, mmap.mmap(source.fileno(), 0, access=mmap.ACCESS_READ) as binary:
        if binary.find(b"M2E_BACKGROUND_V1") >= 0:
            raise ValueError("rebuild obsolete background fixture with background.py")
        if (binary.find(b"M2E_BACKGROUND_V2") >= 0) != background:
            raise ValueError("Ghostty build does not match requested presentation mode")


def launch(app, mode, case, out, *, phase=False, background=False, dynamic=None, match_height=False, balanced=False, interleave=False):
    selection = case == "selection"
    env = dict(os.environ, GHOSTTY_LOG="stderr")
    for key in list(env):
        if key.startswith("KHMER_") or key == "M2E_SELECTION":
            del env[key]
    env["M2E_PHASE"] = "1" if phase else "0"
    script = Path(__file__).resolve()
    env.pop("M6_INTERLEAVE", None)
    if interleave:
        env["M6_INTERLEAVE"] = "1"
    if dynamic:
        if not background or case not in ("dynamic", "scroll"):
            raise ValueError("dynamic probes require dedicated background builds")
        script = script.with_name(case + ".py")
        width, trials, cases = dynamic
        env["M6_TRIALS"] = str(trials)
    else:
        width, cases = (40 if selection else 120), None
    if mode == "shared":
        env.update(KHMER_POC="1", KHMER_NATURAL="1", KHMER_AUTO_ROWS="1")
    if selection:
        env["M2E_SELECTION"] = "1"
    prefix = out / (mode + "-" + case)
    dimensions = prefix.with_suffix(".json")
    title = f"Ghostty · {mode.title()} · {case} · {18 if selection else 8} pt"
    args = [app, "--title=" + title, "--config-default-files=false", "--window-save-state=never",
            "--shell-integration=none", "--quit-after-last-window-closed=true",
            "--window-decoration=none", "--window-vsync=false", "--resize-overlay=never",
            "--window-padding-x=0", "--window-padding-y=0", "--window-inherit-font-size=false",
            "--copy-on-select=primary", "--font-size=" + ("18" if selection else "8"),
            "--window-width=" + str(width),
            *(["--adjust-cell-height=15"] if match_height and mode != "shared" else []),
            "--window-height=" + ("9" if selection else "40"),
            "-e", "/usr/bin/python3", str(script), "fixture", case, str(dimensions)]
    if balanced:
        args.insert(2, "--config-file=" + str(Path(__file__).resolve().parent / "playground/balanced.conf"))
    with prefix.with_suffix(".log").open("wb") as log:
        helper = (out.parent if case == "redraw" else out) / "window"
        check_presentation(app, background)
        visual.run_window(args, env, log, helper, title, dimensions, case, mode,
                          background=background, cases=cases, width=width)
    logs = prefix.with_suffix(".log").read_text(errors="replace")
    size = json.loads(dimensions.read_text())
    return logs, size


def measure(app, mode, case, out, *, balanced=False, background=False):
    logs, size = launch(app, mode, case, out, balanced=balanced, background=background)
    if case == "selection":
        samples = [(int(n), base64.b64decode(text).decode()) for n, text in
                   re.findall(r"M2E_SELECTION (\d+) ([A-Za-z0-9+/=]+)", logs)]
        expected = [MIXED, WORD, MIXED, WORD[-1], "|", WORD[-1] + "|", "|"]
        if any(s not in expected for _, s in samples):
            raise ValueError("unexpected selection in fixture window")
        copies = re.findall(r"M2E_COPY (\d)", logs)
        return dict(size=size, selections=samples, copies=copies, passed=copies == ["1"] * len(expected) and
                    [s for _, s in samples] == expected and samples[2][0] != samples[0][0])
    if case == "redraw":
        if size != [120, 40] or logs.count("M2E_GRID") != int(mode == "shared"):
            raise ValueError("wrong grid or missing grid probe")
        frames = [list(map(int, m)) for m in re.findall(
            r"M2E_REDRAW (\d+) (\d+) (\d+) (\d+) (\d+)", logs)]
        result = {}
        for index, name in enumerate(("ascii", "mixed", "dense", "occupied")):
            updates = []
            previous = None
            for marker, *frame in frames:
                if (marker - 65) // 2 != index or marker == previous:
                    continue
                previous = marker
                updates.append(frame)
            if len(updates) < 50:
                raise ValueError((name, "insufficient complete redraws", len(updates)))
            if mode != "shared" or name == "ascii":
                if any(any(f[1:]) for f in updates):
                    raise ValueError("unexpected calls")
            elif not any(f[1] for f in updates) or any(f[2] != f[3] for f in updates):
                raise ValueError("inconsistent mapping or placement counters")
            times = sorted(f[0] for f in updates[5:])
            result[name] = dict(median_ns=statistics.median(times),
                                p95_ns=times[math.ceil(.95 * len(times)) - 1], frames=updates)
        return result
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
        stock, candidate, folder = sys.argv[1:4]
        out = Path(folder)
        out.mkdir()
        subprocess.run(["swiftc", Path(__file__).with_name("window.swift"), "-o", out / "window"], check=True)
        report = {}
        modes = [("stock", stock), ("shared", candidate)]
        if os.environ.get("KHMER_FULL_MATRIX") == "1":
            modes.insert(1, ("disabled", candidate))
        if sys.argv[4:] == ["--redraw"]:
            trials = int(os.environ.get("KHMER_TRIALS", "5"))
            if trials < 1:
                raise ValueError("expected a positive trial count")
            for trial in range(trials):
                sub = out / str(trial)
                sub.mkdir()
                report[trial] = {}
                for mode, app in modes:
                    result = measure(app, mode, "redraw", sub)
                    report[trial][mode] = result
                    print("Pending visual review", trial, mode, [item["p95_ns"] for item in result.values()], flush=True)
                    (out / "timings.pending.json").write_text(json.dumps(report) + "\n")
                modes = modes[1:] + modes[:1]
            visual.validate(out, modes, True, trials)
            sys.exit(0)
        if sys.argv[4:]:
            raise SystemExit("expected optional --redraw")
        for case in ("selection", "ascii", "mixed", "dense", "occupied"):
            for mode, app in modes:
                result = measure(app, mode, case, out)
                report[mode + "-" + case] = result
                print("Pending visual review", mode, case, {k:v for k,v in result.items() if k!="frames"}, flush=True)
                (out / "timings.pending.json").write_text(json.dumps(report, ensure_ascii=False)+"\n")
                if case != "selection" and result["grid_calls"] != int(mode == "shared"):
                    raise ValueError("missing or repeated grid instrumentation")
                if case == "selection":
                    if not result["passed"]:
                        raise ValueError("selection, private copy or resize mismatch")
                elif mode != "shared" or case == "ascii":
                    if any(any(frame[1:]) for frame in result["frames"]):
                        raise ValueError("unexpected run calls")
                else:
                    active = [frame for frame in result["frames"] if any(frame[1:])]
                    if not active or not active[0][1] or not active[0][2] or any(frame[2] != frame[3] for frame in active):
                        raise ValueError("placement and eligible cache misses disagree")
                    if any(frame[2] for frame in active[1:]):
                        raise ValueError("warm workload repeated placement")
        visual.validate(out, modes, False)
