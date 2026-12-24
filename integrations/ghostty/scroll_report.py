"""Reduce paired background scroll samples, without releasing timings."""
from bisect import bisect_left
import hashlib
import json
import math
from pathlib import Path
import re
from statistics import mean, median
import sys

from PIL import Image

from scroll import MODES, ORDER, COUNT
import visual

FRAME = re.compile(r"M6_DYNAMIC (\d+) (\d+) 40 (65|66) ([0-9 ]+)\nM2E_PHASE (\d+) (\d+) (\d+)")


PHASES = ("setup", "lock", "terminal", "pre_rows", "rows", "post_rows")


ROW_PHASES = ("sample", "iterator", "lookup", "emission", "residual")
ROW_OFFSET = 9 + len(PHASES)
FIT_OFFSET = ROW_OFFSET + 7


def row_times(frame):
    count, elapsed, iterator, lookup, emission, hits, sites = frame[ROW_OFFSET:FIT_OFFSET]
    residual = elapsed - iterator - lookup - emission
    if (count != 8 or hits * 5 != frame[4] or sites < hits or
            min(iterator, lookup, emission) <= 0 or residual < 0 or
            elapsed > frame[9 + PHASES.index("rows")]):
        raise ValueError("invalid row sample")
    return elapsed, iterator, lookup, emission, residual


def fitting_times(frame, enabled):
    fit, sites = frame[FIT_OFFSET:]
    emission = frame[ROW_OFFSET + 4]
    # Each repeated word occupies six Khmer cells per sampled row.
    expected = frame[ROW_OFFSET + 5] * 3 if enabled else 0
    if sites != expected or fit < 0 or fit > emission or (fit > 0) != enabled:
        raise ValueError("invalid inline fitting sample")
    return fit, emission - fit


def extract(log, spans, *, split=False, sampled=False, fitting=False):
    if fitting != ("M6_FIT" in log) or (fitting and not sampled):
        raise ValueError("inconsistent fitting probes")
    fits = {}
    if fitting:
        for line in re.findall(r"M6_FIT ([0-9 ]+)", log):
            start, elapsed, sites = map(int, line.split())
            if start in fits:
                raise ValueError("duplicate fitting record")
            fits[start] = [elapsed, sites]
    if sampled != ("M6_ROWS" in log) or (sampled and not split):
        raise ValueError("inconsistent row probes")
    samples = {}
    if sampled:
        for line in re.findall(r"M6_ROWS ([0-9 ]+)", log):
            start, *fields = map(int, line.split())
            if start in samples or len(fields) != 7:
                raise ValueError("invalid row record")
            samples[start] = fields
    if split != ("M6_SPLIT" in log):
        raise ValueError("inconsistent split probes")
    checkpoints = {}
    if split:
        for line in re.findall(r"M6_SPLIT ([0-9 ]+)", log):
            start, *times = map(int, line.split())
            if start in checkpoints or len(times) != len(PHASES) - 1:
                raise ValueError("invalid checkpoint record")
            checkpoints[start] = times
    frames = []
    for match in FRAME.finditer(log):
        start, elapsed, marker, counters, label, update, draw = match.groups()
        if marker != label or int(update) + int(draw) != int(elapsed):
            raise ValueError("phase mismatch")
        values = [int(start), int(marker), int(update), int(draw), *map(int, counters.split())]
        if split:
            if int(start) not in checkpoints:
                raise ValueError("missing checkpoint record")
            times = [int(start), *checkpoints.pop(int(start)), int(start) + int(update)]
            if times != sorted(times):
                raise ValueError("checkpoint outside update")
            values.extend(b - a for a, b in zip(times, times[1:]))
        if sampled:
            if int(start) not in samples:
                raise ValueError("missing row record")
            values.extend(samples.pop(int(start)))
        if fitting:
            if int(start) not in fits:
                raise ValueError("missing fitting record")
            values.extend(fits.pop(int(start)))
        frames.append(values)
    if checkpoints or samples or fits:
        raise ValueError("checkpoint without a matching frame")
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
        raise ValueError(f"changed reference pixels in {path}")


def collect(folder, width, previous, raised, text="ascii", split=False, sampled=False, fitting=False, palette=None):
    result = {}
    spans = {}
    for mode in MODES:
        path = folder / f"{mode}-scroll"
        log = path.with_suffix(".log").read_text()
        size = json.loads(path.with_suffix(".json").read_text())
        if log.count("M2E_GRID") != int(mode == "shared") or size != [int(width), 40]:
            raise ValueError("unexpected grid")
        for stage in ("initial", "final"):
            image = folder / f"{mode}-{stage}.png"
            expected = previous[mode][text]["pixels"]
            if palette is not None:
                import profile_check
                profile_check.verify(image, expected, palette)
            else:
                check_pixels(image, expected, raised and mode != "shared")
        spans[mode] = json.loads(path.with_suffix(".spans").read_text())
        result[mode] = extract(log, spans[mode], split=split, sampled=sampled,
                               fitting=fitting and mode != "stock")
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


def stats(burst, *, mixed_width=None, first=False, split=False, sampled=False, fit_enabled=None):
    if len(burst) != COUNT:
        raise ValueError("incomplete burst")
    hits = {None: 40, "80": 640, "160": 1360}[mixed_width]
    for i, frame in enumerate(burst):
        if frame is None:
            continue
        # The first mixed scroll may grow non-row renderer buffers. Keep
        # the sample and report it separately from steady-state updates.
        allowed = (0, 40) if mixed_width and first and i == 0 else (0,)
        if min(frame[:2]) <= 0 or frame[2] not in allowed or frame[3:9] != [0, hits, 0, 0, 0, 0]:
            raise ValueError(f"unexpected scroll counters {frame}")
        if sampled:
            if not split or not mixed_width:
                raise ValueError("row sampling requires split mixed frames")
            row_times(frame)
            if fit_enabled is not None:
                fitting_times(frame, fit_enabled)
            elif len(frame) != FIT_OFFSET:
                raise ValueError("unexpected fitting data")
        phases = frame[9:ROW_OFFSET] if sampled else frame[9:]
        if split:
            if len(phases) != len(PHASES) or min(phases) < 0 or sum(phases) != frame[0]:
                raise ValueError("invalid update breakdown")
        elif phases:
            raise ValueError("unexpected update breakdown")
    rows = [(r[0], r[1], r[0] + r[1], *r[9:ROW_OFFSET], *(row_times(r) if sampled else ()))
            for r in burst[4:] if r is not None]
    if len(rows) < COUNT - 6:
        raise ValueError("too few matched updates")
    return [(median(col), sorted(col)[math.ceil(.95 * len(col)) - 1]) for col in zip(*rows)]


def tail_frame(burst):
    """Components of the same nearest-rank total p95 frame as stats()."""
    warm = sorted((r for r in burst[4:] if r is not None), key=lambda r: r[0] + r[1])
    return warm[math.ceil(.95 * len(warm)) - 1]


def tail_components(burst):
    sample = tail_frame(burst)
    return [*sample[9:ROW_OFFSET], sample[1]]


def report(data):
    fitting = data.get("fitting", False)
    sampled = data.get("sampled", False)
    split = data.get("split", False)
    mixed = data.get("balanced_mixed", False)
    if mixed and data.get("match_height"):
        raise ValueError("conflicting grid profiles")
    for width in ("80", "160"):
        trials = {m: [stats(b, mixed_width=width if mixed else None, first=i == 0,
                            split=split, sampled=sampled,
                            fit_enabled=(m == "shared") if fitting and m != "stock" else None)
                      for i, b in enumerate(data[width][m])] for m in MODES}
        if any(len(t) != len(ORDER) for t in trials.values()):
            raise ValueError("expected all paired bursts")
        for mode in MODES:
            if mixed:
                first = data[width][mode][0][0]
                print(width, mode, "first scroll allocations", first[2] if first else "unmatched")
            print(width, mode, "unmatched", sum(b.count(None) for b in data[width][mode]))
            if split:
                parts = [tail_components(b) for b in data[width][mode]]
                means = [sum(col) / len(parts) / 1e6 for col in zip(*parts)]
                print(width, mode, "mean components at total p95 (ms)",
                      *(f"{key}={v:.4f}" for key, v in zip((*PHASES, "draw"), means)))
            if sampled:
                bursts = data[width][mode]
                tails = [row_times(tail_frame(b)) for b in bursts]
                sites = {r[ROW_OFFSET + 6] for b in bursts for r in b if r is not None}
                print(width, mode, "emission sites", sorted(sites))
                for label, reduce in (("mean", mean), ("median", median)):
                    print(width, mode, label, "sampled rows at total p95 (us)",
                          *(f"{key}={reduce(col)/1000:.2f}"
                            for key, col in zip(ROW_PHASES, zip(*tails))))
                if fitting and mode == "shared":
                    for label, frames in (("warm", [r for b in bursts for r in b[4:] if r]),
                                          ("total p95", [tail_frame(b) for b in bursts])):
                        pairs = [fitting_times(r, True) for r in frames]
                        fit, other = zip(*pairs)
                        print(width, label, "median us for sampled rows",
                              f"fit={median(fit)/1000:.2f} other_emission={median(other)/1000:.2f}",
                              f"median fit share={median(100*f/(f+o) for f, o in pairs):.2f}%")
        for mode, base in [("stock", "stock"), ("disabled", "stock"), ("shared", "stock"), ("shared", "disabled")]:
            names = ("update", "draw", "total") + (PHASES if split else ())
            for phase, name in enumerate(names + (ROW_PHASES if sampled else ())):
                values = [t[phase] for t in trials[mode]]
                med, tail = (median(col) / 1e6 for col in zip(*values))
                if any(t[phase][1] == 0 for t in trials[base]):
                    print(width, mode, base, name, f"{med:.3f} / {tail:.3f} unresolved baseline")
                    continue
                changes = [100 * v[1] / t[phase][1] - 100 for v, t in zip(values, trials[base])]
                print(width, mode, base, name, f"{med:.3f} / {tail:.3f} {median(changes):+.1f}%",
                      sum(c > 5 for c in changes), "above 5%")


if __name__ == "__main__":
    root = Path(sys.argv[1])
    if root.is_dir():
        stock_log = (root / "80/stock-scroll.log").read_bytes()
        split = b"M6_SPLIT" in stock_log
        sampled = b"M6_ROWS" in stock_log
        fitting = b"M6_FIT" in (root / "80/shared-scroll.log").read_bytes()
        mixed = (root / "balanced-mixed").exists()
        results = Path(__file__).resolve().parents[2] / "benchmarks/results"
        reference = results / "zig-native/balanced" if mixed else results
        previous = json.loads((reference / "dynamic.pending.json").read_text())
        raised = json.loads((root / "height.json").read_text())
        palette = None
        if sys.argv[2:]:
            if len(sys.argv) != 4 or sys.argv[2] != "--display-palette" or not mixed or raised:
                raise SystemExit("expected --display-palette FILE for Balanced mixed captures")
            import profile_check
            pairs = json.loads(Path(sys.argv[3]).read_text())
            palette = profile_check.validate([(tuple(a), tuple(b)) for a, b in pairs])
        data = {w: collect(root / w, w, previous[w], raised, "mixed" if mixed else "ascii",
                           split, sampled, fitting, palette)
                for w in ("80", "160")}
        data["fitting"] = fitting
        data["sampled"] = sampled
        data["split"] = split
        data["match_height"] = raised
        data["balanced_mixed"] = mixed
        (root / "scroll.pending.json").write_text(json.dumps(data, separators=(",", ":")) + "\n")
    else:
        data = json.loads(root.read_text())
    report(data)
