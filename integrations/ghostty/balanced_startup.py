"""Measure startup to first draw and peak RSS on the matched background probes."""
import json
import os
from pathlib import Path
import re
from statistics import median
import subprocess
import sys
import time

from balanced_matrix import order
from balanced_review import apps
from measure import check_presentation


def sample(app, mode):
    env = {k: v for k, v in os.environ.items() if not k.startswith("KHMER_")}
    if mode == "shared":
        env.update(KHMER_POC="1", KHMER_NATURAL="1", KHMER_AUTO_ROWS="1")
    args = ["/usr/bin/time", "-l", app, "--config-default-files=false",
            "--adjust-cell-height=20%", "--font-size=8", "--window-height=40", "--window-width=120",
            "--window-save-state=never", "--shell-integration=none", "--window-decoration=none",
            "--window-vsync=false", "--quit-after-last-window-closed=true", "-e", "/bin/sleep", "0.6"]
    start = time.clock_gettime_ns(4)
    result = subprocess.run(args, env=env, capture_output=True, timeout=15, text=True, check=True)
    log = result.stderr
    if "M2E_BACKGROUND_V2" not in log or log.count("M2E_GRID") != int(mode == "shared"):
        raise ValueError("unexpected host")
    draws = re.findall(r"^M6_DYNAMIC (\d+) (\d+) [1-9]\d* ", log, re.M)
    rss = re.search(r"(\d+)\s+maximum resident set size", log)
    if not draws or not rss:
        raise ValueError("missing startup counters")
    elapsed = sum(map(int, draws[0])) - start
    if elapsed <= 0:
        raise ValueError("unexpected clock")
    return dict(first_draw_ns=elapsed, peak_rss_bytes=int(rss.group(1)))


def run(root, out):
    hosts = apps(root)
    for app in hosts.values():
        check_presentation(app, True)
    sizes = {m: Path(path).stat().st_size for m, path in hosts.items()}
    trials = []
    for i in range(11):
        trials.append({m: sample(hosts[m], m) for m in order(i)})
        print(i, flush=True)
    summary = {m: {field: median(t[m][field] for t in trials[1:])
                   for field in trials[0][m]} for m in hosts}
    out.write_text(json.dumps(dict(binary_bytes=sizes, warmup=trials[0], samples=trials[1:],
                                   median=summary), indent=2) + "\n")


if __name__ == "__main__":
    run(*(Path(p).resolve() for p in sys.argv[1:]))
