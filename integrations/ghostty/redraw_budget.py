"""Evaluate the 120 x 40 redraw subset of M6 after visual approval."""
import json
import math
from pathlib import Path
from statistics import median
import sys

from visual import WORKLOADS


MODES = ("stock", "disabled", "shared")


def summarize(trials):
    if len(trials) < 10:
        raise ValueError("need at least ten paired trials")
    summary = {}
    problems = []
    for name in WORKLOADS:
        by_mode = {}
        for mode in MODES:
            medians, tails = [], []
            for trial in trials.values():
                frames = trial[mode][name]["frames"]
                if len(frames) < 50 or any(f[0] <= 0 for f in frames):
                    raise ValueError("incomplete redraw sample")
                if mode == "shared" and name != "ascii":
                    if not any(f[1] for f in frames[:5]) or not any(f[2] for f in frames[:5]):
                        raise ValueError("missing cold mapping or placement")
                    if any(f[2] != f[3] for f in frames):
                        raise ValueError("placement and shape misses differ")
                    if any(any(f[1:]) for f in frames[5:]):
                        raise ValueError("repeated native calls on warm fixture")
                elif any(any(f[1:]) for f in frames):
                    raise ValueError("unexpected native calls")
                times = sorted(f[0] for f in frames[5:])
                medians.append(median(times))
                tails.append(times[math.ceil(.95 * len(times)) - 1])
            by_mode[mode] = dict(median_ns=median(medians), p95_ns=median(tails), trials_p95_ns=tails)
        deltas = {}
        for baseline, candidate in [("stock", "disabled"), ("stock", "shared"), ("disabled", "shared")]:
            pairs = list(zip(by_mode[baseline]["trials_p95_ns"], by_mode[candidate]["trials_p95_ns"]))
            increase = median(b-a for a, b in pairs)
            percent = median(100*(b-a)/a for a, b in pairs)
            label = f"{candidate}_vs_{baseline}"
            deltas[label] = dict(paired_ns=increase, paired_percent=percent)
            if name == "ascii" and percent > 5:
                problems.append(f"investigate ASCII {label} above 5%")
            if baseline == "disabled" and increase >= 2_000_000:
                problems.append(f"{name} p95 increase at least 2 ms")
        summary[name] = dict(modes=by_mode, deltas=deltas)
    return dict(workloads=summary, problems=problems)


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    report = folder / "report.json"
    if not report.is_file():
        raise SystemExit("Missing visually approved report.json. Timings remain provisional.")
    result = summarize(json.loads(report.read_text()))
    print(json.dumps(result, indent=2))
    if result["problems"]:
        raise SystemExit("Redraw budget requires investigation")
