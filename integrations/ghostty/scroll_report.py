"""Reduce paired background scroll samples, without releasing timings."""
from bisect import bisect_left
import hashlib
import json
import math
from pathlib import Path
import re
from statistics import median
import sys

from PIL import Image

from scroll import MODES, ORDER, COUNT
import visual

FRAME = re.compile(r"M6_DYNAMIC (\d+) (\d+) 40 (65|66) ([0-9 ]+)\nM2E_PHASE (\d+) (\d+) (\d+)")


def extract(log, spans):
    frames = []
    for match in FRAME.finditer(log):
        start, elapsed, marker, counters, label, update, draw = match.groups()
        if marker != label or int(update) + int(draw) != int(elapsed):
            raise ValueError("phase mismatch")
        frames.append([int(start), int(marker), int(update), int(draw), *map(int, counters.split())])
    starts = [f[0] for f in frames]
    if not frames or starts != sorted(starts) or len(spans) != len(ORDER):
        raise ValueError("bad time sequence")
    result = []
    for stamps in spans:
        if len(stamps) != COUNT + 1 or stamps != sorted(set(stamps)):
            raise ValueError("bad write sequence")
        burst = []
        for i, (a, b) in enumerate(zip(stamps, stamps[1:])):
            matched = frames[bisect_left(starts, a):bisect_left(starts, b)]
            if len(matched) != 1 or matched[0][1] != 65 + i % 2:
                burst.append(None)
            else:
                burst.append(matched[0][2:])
        result.append(burst)
    return result


def check_pixels(path, reference, taller):
    size, digest = visual.pixels(path)
    if taller:
        # Stock centers the 21px cell in 36px. Verify every original pixel
        # plus the 8 blank scanlines above and 7 below each original row.
        width, height = size
        if height != 1440:
            raise ValueError(f"unexpected height in {path}")
        h = hashlib.sha256()
        with Image.open(path) as image:
            rgb = image.convert("RGB")
            blank = bytes(rgb.getpixel((0, 0))) * width
            for y in range(0, height, 36):
                if (rgb.crop((0, y, width, y + 8)).tobytes() != blank * 8 or
                        rgb.crop((0, y + 29, width, y + 36)).tobytes() != blank * 7):
                    raise ValueError(f"ink outside centered grid in {path}")
                h.update(rgb.crop((0, y + 8, width, y + 29)).tobytes())
        size, digest = (width, 840), h.hexdigest()
    if [list(size), digest] != reference:
        raise ValueError(f"changed ASCII pixels in {path}")


def collect(folder, width, previous, raised):
    result = {}
    spans = {}
    for mode in MODES:
        path = folder / f"{mode}-scroll"
        log = path.with_suffix(".log").read_text()
        size = json.loads(path.with_suffix(".json").read_text())
        if log.count("M2E_GRID") != int(mode == "shared") or size != [int(width), 40]:
            raise ValueError("unexpected grid")
        for stage in ("initial", "final"):
            check_pixels(folder / f"{mode}-{stage}.png", previous[mode]["ascii"]["pixels"],
                         raised and mode != "shared")
        spans[mode] = json.loads(path.with_suffix(".spans").read_text())
        result[mode] = extract(log, spans[mode])
    check_order(spans)
    return result


def check_order(spans):
    end = 0
    for i, order in enumerate(ORDER):
        for mode in order:
            times = spans[mode][i]
            if times[0] <= end:
                raise ValueError("bursts overlap or ran in the wrong order")
            end = times[-1]


def stats(burst):
    if len(burst) != COUNT:
        raise ValueError("incomplete burst")
    for frame in burst:
        if frame is not None and (min(frame[:2]) <= 0 or frame[2:] != [0, 0, 40, 0, 0, 0, 0]):
            raise ValueError(f"unexpected warm ASCII counters {frame}")
    rows = [(r[0], r[1], r[0] + r[1]) for r in burst[4:] if r is not None]
    if len(rows) < COUNT - 6:
        raise ValueError("too few matched updates")
    return [(median(col), sorted(col)[math.ceil(.95 * len(col)) - 1]) for col in zip(*rows)]


def report(data):
    for width in ("80", "160"):
        trials = {m: [stats(b) for b in data[width][m]] for m in MODES}
        if any(len(t) != len(ORDER) for t in trials.values()):
            raise ValueError("expected all paired bursts")
        for mode in MODES:
            print(width, mode, "unmatched", sum(b.count(None) for b in data[width][mode]))
        for mode, base in [("stock", "stock"), ("disabled", "stock"), ("shared", "stock"), ("shared", "disabled")]:
            for phase, name in enumerate(("update", "draw", "total")):
                values = [t[phase] for t in trials[mode]]
                med, tail = (median(col) / 1e6 for col in zip(*values))
                changes = [100 * v[1] / t[phase][1] - 100 for v, t in zip(values, trials[base])]
                print(width, mode, base, name, f"{med:.3f} / {tail:.3f} {median(changes):+.1f}%",
                      sum(c > 5 for c in changes), "above 5%")


if __name__ == "__main__":
    root = Path(sys.argv[1])
    if root.is_dir():
        previous = json.loads((Path(__file__).resolve().parents[2] / "benchmarks/results/dynamic.pending.json").read_text())
        raised = json.loads((root / "height.json").read_text())
        data = {w: collect(root / w, w, previous[w], raised) for w in ("80", "160")}
        data["match_height"] = raised
        (root / "scroll.pending.json").write_text(json.dumps(data, separators=(",", ":")) + "\n")
    else:
        data = json.loads(root.read_text())
    report(data)
