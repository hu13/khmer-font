"""Alternate dynamic bursts across three background-only Ghostty fixtures."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
from statistics import median
import sys

from balanced_review import apps, helper
import dynamic
import dynamic_report
import measure
from scroll import MODES, ORDER, wait_for


def order(trial):
    return ORDER[trial % len(ORDER)]


def schedule(folder, futures):
    def signal(mode, stage):
        return folder / f"{mode}-dynamic.{stage}"

    for text in dynamic.TEXT:
        for op in dynamic.OPS:
            prefix = f"{text}-{op}-"
            for mode in MODES:
                wait_for(signal(mode, prefix + "0"), futures)
            for i in range(10):
                for mode in order(i):
                    signal(mode, prefix + str(i)).unlink()
                    wait_for(signal(mode, prefix + ("done" if i == 9 else str(i+1))), futures)
            for mode in MODES:
                signal(mode, prefix + "done").unlink()
            print(folder.name, text, op, flush=True)


def check_order(spans):
    last = 0
    for text in dynamic.TEXT:
        for op in dynamic.OPS:
            for i in range(10):
                for mode in order(i):
                    stamps = spans[mode][text][op][i]
                    if stamps[0] <= last or stamps != sorted(set(stamps)):
                        raise ValueError("overlapping or unordered bursts")
                    last = stamps[-1]


def paired(data):
    """Compute paired p95 deltas without taking a ratio of pooled percentiles."""
    summary = dynamic_report.report(data)
    result = {}
    for width in ("80", "160"):
        for text in dynamic.TEXT:
            for op in dynamic.OPS:
                tails = {}
                for mode in MODES:
                    trials = data[width][mode][text][op]
                    tails[mode] = [dynamic_report.summarize_batches([b], mode, text, op)["p95_ns"]
                                   for b in trials]
                changes = {}
                for mode, base in (("disabled", "stock"), ("shared", "stock"), ("shared", "disabled")):
                    pairs = list(zip(tails[mode], tails[base]))
                    changes[mode + "_vs_" + base] = dict(
                        delta_ns=median(a-b for a, b in pairs),
                        percent=median(100*(a-b)/b for a, b in pairs),
                        above_five=sum(a > 1.05*b for a, b in pairs))
                result[f"{width}-{text}-{op}"] = dict(p95_ns=tails, paired=changes)
    return dict(metrics=summary, comparisons=result)


def run(root, out):
    helper(out)
    for width in (80, 160):
        folder = out / str(width)
        folder.mkdir()
        (folder / "window").symlink_to(out / "window")
        with ThreadPoolExecutor(3) as pool:
            futures = [pool.submit(measure.launch, app, mode, "dynamic", folder,
                                   background=True, balanced=True, interleave=True,
                                   dynamic=(width, 10, dynamic.CASES))
                       for mode, app in apps(root).items()]
            try:
                schedule(folder, futures)
                for future in futures:
                    log, size = future.result()
                    if size != [width, 40] or "M2E_BACKGROUND_V2" not in log:
                        raise ValueError("wrong launch")
            except BaseException:
                (folder / "abort").touch()
                raise
        check_order({mode: json.loads((folder / f"{mode}-dynamic.spans").read_text())
                     for mode in MODES})
    data = dynamic_report.collect(out)
    for width in ("80", "160"):
        for mode in MODES:
            for text in dynamic.TEXT:
                dynamic.check_balanced_frame(data[width][mode][text]["pixels"][0], int(width))
    (out / "dynamic.pending.json").write_text(json.dumps(data, separators=(",", ":")) + "\n")
    (out / "metrics.json").write_text(json.dumps(paired(data), indent=2) + "\n")


if __name__ == "__main__":
    if len(sys.argv) == 2:
        print(json.dumps(paired(json.loads(Path(sys.argv[1]).read_text())), indent=2))
    else:
        run(*(Path(p).resolve() for p in sys.argv[1:]))
