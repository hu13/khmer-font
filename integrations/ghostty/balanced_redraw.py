"""Cold and warm Balanced redraws. Background captures are never approval."""
import argparse
import json
import os
from pathlib import Path
import re

from balanced_matrix import order
from balanced_review import apps, helper
import measure
import redraw_budget
import visual


def counters(log, mode, measurements):
    """Associate allocator and cache counters with exactly the retained redraws."""
    result = {name: [] for name in visual.WORKLOADS}
    previous = None
    for line in re.findall(r"^M6_DYNAMIC ([0-9 ]+)$", log, re.M):
        _, ns, rows, marker, *counts = map(int, line.split())
        if rows != 40 or not 65 <= marker <= 72 or marker == previous:
            continue
        previous = marker
        name = visual.WORKLOADS[(marker - 65) // 2]
        i = len(result[name])
        frames = measurements[name]["frames"]
        if i >= len(frames) or [ns, *counts[4:]] != frames[i]:
            raise ValueError("frame counters do not match redraw")
        if i >= 5 and (counts[1] or counts[3] or not counts[2]):
            raise ValueError((mode, name, i, "warm allocation or cache miss"))
        result[name].append(counts[:4])
    for name, records in result.items():
        if len(records) != len(measurements[name]["frames"]):
            raise ValueError("missing redraw counters")
    return result


def foreground_selection(hosts, out):
    approved = os.environ.get("KHMER_APPROVED_IMAGES")
    if not approved:
        raise ValueError("Set KHMER_APPROVED_IMAGES after independent visual review")
    refs = Path(approved).resolve()
    if refs == out or out in refs.parents:
        raise ValueError("Use independent references")
    for mode in hosts:
        for name in ("selection", *visual.WORKLOADS):
            visual.pixels(refs / f"{mode}-{name}.png")
    results = {}
    for mode, host in hosts.items():
        measure.check_presentation(host, False)
        results[mode] = measure.measure(host, mode, "selection", out, balanced=True)
        name = f"{mode}-selection.png"
        if not results[mode]["passed"] or visual.pixels(out / name) != visual.pixels(refs / name):
            raise ValueError((mode, "foreground selection or reference mismatch"))
    (out / "selection.json").write_text(json.dumps(results, indent=2) + "\n")


def run(root, out, foreground):
    helper(out)
    hosts = apps(root)
    if foreground:
        foreground_selection(hosts, out)
    data = {}
    records = {}
    for i in range(10):
        folder = out / str(i)
        folder.mkdir()
        trial = data[i] = {}
        for mode in order(i):
            run = trial[mode] = measure.measure(hosts[mode], mode, "redraw", folder,
                                               balanced=True, background=not foreground)
            log = (folder / f"{mode}-redraw.log").read_text(errors="replace")
            for name, samples in counters(log, mode, run).items():
                run[name]["counters"] = samples
                path = folder / f"{mode}-{name}.png"
                visual.check_grid(path, name)
                image = visual.pixels(path)
                if image[0] != (1200, 1000):
                    raise ValueError("unexpected cell dimensions")
                records[str(path.relative_to(out))] = image
            print(i + 1, mode, flush=True)
        (out / "timings.pending.json").write_text(json.dumps(data, separators=(",", ":")) + "\n")
        (out / "pixels.json").write_text(json.dumps(records, indent=2) + "\n")
    if foreground:
        visual.validate(out, list(hosts.items()), True, 10)
        budget = redraw_budget.summarize(data)
        (out / "budget.json").write_text(json.dumps(budget, indent=2) + "\n")
        if budget["problems"]:
            raise SystemExit("Redraw budget requires investigation")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--foreground", action="store_true")
    args = parser.parse_args()
    run(args.root.resolve(), args.out.resolve(), args.foreground)
