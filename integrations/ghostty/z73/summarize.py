"""Extract only fixture timings from the four local benchmark logs."""
import csv
import math
import re
import statistics
import sys
from pathlib import Path

rows = []
for i, mode in enumerate(("stock", "fit", "fit", "stock"), 1):
    log = (Path(sys.argv[1]) / f"run-{i}-{mode}.log").read_text()
    matches = re.findall(r"FIT,(\d+),(\d+),(\d+),(\d+),(\d+),(\d+)", log)
    assert len(matches) == 60
    rows.extend((i, mode, *map(int, values)) for values in matches)

with Path(sys.argv[2]).open("w") as out:
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(("run", "mode", "trial", "codepoint", "height", "resolve_ns", "cold_ns", "warm_4096_ns"))
    writer.writerows(rows)
for cp in (65, 6017):
    for mode in ("stock", "fit"):
        subset = [r for r in rows if r[1] == mode and r[3] == cp]
        assert len(subset) == 60
        values = []
        for column, divisor in [(5, 1), (6, 1), (7, 4096)]:
            samples = sorted(r[column] / divisor for r in subset)
            p95 = samples[math.ceil(.95 * len(samples)) - 1]
            values.append(f"{statistics.median(samples):,.1f} / {p95:,.1f}")
        print("|", chr(cp), "|", mode, "|", " | ".join(values), "|")
