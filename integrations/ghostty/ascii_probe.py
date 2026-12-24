"""Diagnostic phase split. Never publish a visually approved release result."""
import json
import math
from pathlib import Path
import re
import statistics
import subprocess
import sys

import measure
import visual

MODES = ("stock", "runtime", "metal", "disabled", "shared")


def samples(logs, mode):
    if logs.count("M2E_GRID") != int(mode == "shared"):
        raise ValueError("unexpected grid initialization")
    phases = re.findall(r"M2E_PHASE (\d+) (\d+) (\d+)", logs)
    frames = re.findall(r"M2E_REDRAW (\d+) (\d+) (\d+) (\d+) (\d+)", logs)
    if len(phases) != len(frames):
        raise ValueError("unpaired phase marker")
    result = []
    previous = None
    for phase, frame in zip(phases, frames):
        marker, update, draw = map(int, phase)
        label, elapsed, maps, places, misses = map(int, frame)
        if marker != label or marker not in (65, 66) or elapsed != update + draw:
            raise ValueError("invalid ASCII frame")
        if maps or places or misses:
            raise ValueError("unexpected Khmer work")
        if previous != marker:
            result.append([update, draw, elapsed])
            previous = marker
    if len(result) < 50:
        raise ValueError("too few complete frames")
    return result


def stats(rows):
    return [[statistics.median(col), sorted(col)[math.ceil(.95 * len(col)) - 1]]
            for col in zip(*rows[5:])]


def summarize(report):
    if len(report) != 10 or any(set(t) != set(MODES) for t in report.values()):
        raise ValueError("expected ten complete paired trials")
    trials = list(report.values())
    for trial in trials:
        for entry in trial.values():
            if len(entry["frames"]) < 50 or stats(entry["frames"]) != entry["stats"]:
                raise ValueError("inconsistent raw samples")
    pairs = [(m, "stock") for m in MODES] + [("shared", "disabled")]
    for mode, base in pairs:
        for index, phase in enumerate(("update", "draw", "total")):
            values = [t[mode]["stats"][index] for t in trials]
            median, p95 = (statistics.median(col) / 1e6 for col in zip(*values))
            changes = [100 * v[1] / t[base]["stats"][index][1] - 100
                       for v, t in zip(values, trials)]
            print(f"{mode} {phase} {median:.3f} / {p95:.3f} ms, "
                  f"paired p95 {statistics.median(changes):+.2f}% vs {base}, "
                  f"{sum(c > 5 for c in changes)}/10 above 5%")


def run(root, out):
    out.mkdir()
    subprocess.run(["swiftc", Path(__file__).with_name("window.swift"), "-o", out / "window"], check=True)
    binaries = {}
    for host in ("stock", "runtime", "metal", "full"):
        app = root / f"isolate-{host}" / "macos/build/ReleaseLocal/Ghostty.app/Contents/MacOS/ghostty"
        symbols = subprocess.check_output(["nm", app], text=True)
        if ("khmer_layout_v1" in symbols) != (host in ("runtime", "full")):
            raise ValueError(f"wrong archive linkage in {host}")
        binaries[host] = app
    report = {}
    controls = {}
    for trial in range(10):
        folder = out / str(trial)
        folder.mkdir()
        (folder / "window").symlink_to(out / "window")
        report[trial] = {}
        order = MODES[trial % 5:] + MODES[:trial % 5]
        for mode in order if trial < 5 else reversed(order):
            host = "full" if mode in ("disabled", "shared") else mode
            logs, size = measure.launch(str(binaries[host]), mode, "ascii", folder, phase=True)
            if size != [120, 40]:
                raise ValueError(size)
            path = folder / f"{mode}-ascii.png"
            visual.check_grid(path, "ascii")
            digest = visual.pixels(path)
            key = "shared" if mode == "shared" else "stock"
            if controls.setdefault(key, digest) != digest:
                raise ValueError(f"changed ASCII pixels in {path}")
            rows = samples(logs, mode)
            report[trial][mode] = dict(frames=rows, pixels=digest, stats=stats(rows))
            print(trial, mode, len(rows), stats(rows), flush=True)
            (out / "phases.pending.json").write_text(json.dumps(report) + "\n")
    summarize(report)


if __name__ == "__main__":
    if sys.argv[1] == "--summary":
        summarize(json.loads(Path(sys.argv[2]).read_text()))
    else:
        run(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
