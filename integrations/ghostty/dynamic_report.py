"""Reduce only measured callbacks within PTY stimulus windows."""
from bisect import bisect_left
import json
import math
from pathlib import Path
import re
from statistics import median
import sys

from dynamic import COUNT, OPS, TEXT
import visual

FIELDS = "ns rows marker alloc row_alloc hits faults maps places natural".split()
MODES = ("stock", "disabled", "shared")


def extract(log, spans):
    frames = [list(map(int, line.split())) for line in re.findall(r"M6_DYNAMIC ([0-9 ]+)", log)]
    if not frames or any(len(f) != len(FIELDS) + 1 for f in frames):
        raise ValueError("missing or malformed frame counters")
    starts = [f[0] for f in frames]
    if starts != sorted(starts):
        raise ValueError("out-of-order frame logs")

    def interval(a, b):
        return [f[1:] for f in frames[bisect_left(starts, a):bisect_left(starts, b)]]

    results = {}
    for text in TEXT:
        phases = spans[text]
        results[text] = dict(initial=interval(*phases["initial"]))
        for op in OPS:
            batches = []
            for stamps in phases[op]:
                if len(stamps) != COUNT + 1 or stamps != sorted(set(stamps)):
                    raise ValueError("invalid stimulus timestamps")
                batches.append([interval(a, b) for a, b in zip(stamps, stamps[1:])])
            results[text][op] = batches
    return results


def collect(root):
    result = {}
    for width in ("80", "160"):
        result[width] = {}
        for mode in MODES:
            path = root / width / f"{mode}-dynamic"
            log = path.with_suffix(".log").read_text()
            size = json.loads(path.with_suffix(".json").read_text())
            if size != [int(width), 40] or log.count("M2E_GRID") != int(mode == "shared"):
                raise ValueError(f"unexpected grid in {path}")
            samples = extract(log, json.loads(path.with_suffix(".spans").read_text()))
            for text in TEXT:
                images = [visual.pixels(path.parent / f"{mode}-{text}-{stage}.png")
                          for stage in ("initial", *OPS)]
                if len(set(images)) != 1:
                    raise ValueError(f"changed pixels in {path} {text}")
                samples[text]["pixels"] = images[0]
            result[width][mode] = samples
    return result


def validate(frame, mode, text):
    ns, rows, marker, alloc, row_alloc, hits, faults, maps, places, natural = frame
    if min(frame) < 0 or ns <= 0 or row_alloc > alloc or rows > 40 or places != natural:
        raise ValueError(f"inconsistent frame {frame}")
    if (mode != "shared" or text == "ascii") and (maps or places or natural):
        raise ValueError(f"unexpected Khmer calls in {mode} {text}")


def summarize(batches, mode, text, op):
    if len(batches) != 10:
        raise ValueError("expected ten batches")
    return summarize_batches(batches, mode, text, op)


def summarize_batches(batches, mode, text, op):
    totals = dict.fromkeys(FIELDS[3:], 0)
    medians, tails = [], []
    missing = 0
    warm_alloc = 0
    rows = 0
    for batch_index, batch in enumerate(batches):
        if len(batch) != COUNT:
            raise ValueError("incomplete batch")
        times = []
        for i, callbacks in enumerate(batch):
            for frame in callbacks:
                validate(frame, mode, text)
                rows += frame[1]
                if batch_index or i >= 2:
                    warm_alloc += frame[4]
                for key, count in zip(FIELDS[3:], frame[3:]):
                    totals[key] += count
            dirty = [f for f in callbacks if f[1]]
            if op == "unchanged":
                if dirty:
                    raise ValueError("unchanged stimulus rebuilt rows")
                chosen = callbacks[:1]
            else:
                chosen = [f for f in dirty if f[1] == (40 if op == "scroll" else 1)
                          and f[2] == 65 + i % 2]
            if len(chosen) != 1:
                missing += 1
                continue
            times.append(chosen[0][0])
        if len(times) < COUNT - 2:
            raise ValueError(f"insufficient {mode} {text} {op} callbacks")
        medians.append(median(times))
        tails.append(sorted(times)[math.ceil(.95 * len(times)) - 1])
    return dict(median_ns=median(medians), p95_ns=median(tails),
                missing=missing, rows=rows, warm_row_alloc=warm_alloc, **totals)


def report(data):
    result = {}
    for width in ("80", "160"):
        for mode in MODES:
            for text in TEXT:
                trial = data[width][mode][text]
                for f in trial["initial"]:
                    validate(f, mode, text)
                if not any(f[1:3] == [40, 66] for f in trial["initial"]):
                    raise ValueError(f"missing initial rebuild for {width} {mode} {text}")
                if mode == "shared" and text != "ascii":
                    if not any(f[7] and f[8] for f in trial["initial"]):
                        raise ValueError(f"missing cold Go calls in {width} {text}")
                for op in OPS:
                    result[f"{width}-{mode}-{text}-{op}"] = summarize(trial[op], mode, text, op)
        initial = [sum(f[4] for f in data[width][mode]["ascii"]["initial"]) for mode in MODES]
        if not initial[0] or len(set(initial)) != 1:
            raise ValueError(f"missing or unequal initial ASCII row allocations at {width}")
        for op in OPS:
            controls = [result[f"{width}-{mode}-ascii-{op}"] for mode in MODES]
            if any(c["warm_row_alloc"] for c in controls):
                raise ValueError(f"warm ASCII row allocation at {width} {op}")
            if len({c["row_alloc"] for c in controls}) != 1:
                raise ValueError(f"ASCII row allocation difference at {width} {op}")
    return result


if __name__ == "__main__":
    source = Path(sys.argv[1])
    if source.is_dir():
        data = collect(source)
        source = source / "dynamic.pending.json"
        source.write_text(json.dumps(data, separators=(",", ":")) + "\n")
    else:
        data = json.loads(source.read_text())
    print(json.dumps(report(data), indent=2))
