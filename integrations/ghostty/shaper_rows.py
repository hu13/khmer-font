"""Pinned Ghostty +shaper-rows diagnostic. One process per sample, run serially."""
import hashlib
import itertools
import json
import math
import os
from pathlib import Path
import re
from statistics import median
import subprocess
import sys
import time

REV = "3b9972e41e7644502d808d324c3ba61697d490cd"
CANDIDATE = "70bd88fb47c4e89471e103342b2a93c8a74bd834"
FONT = "613bc1b1ca4e26f5f8ac98d223b76f5ed0cb79e7c3fa6558c2bd6929efe043ae"
SOURCES = {
    "stock": "e38b12e9a99f3318b6b288e68a3b776959bf08d3a935664db6e22b29b1c7dc40",
    "full": "462d0e10886fe139a4a1c7b00ba28171007e176d3e3cb19b36a685de137d8c7e",
}
MODES = ("stock", "disabled", "enabled")
ORDER = list(itertools.permutations(MODES)) * 2
WORD = "សក្តានុពល"
ROWS = {"ascii": "abcdef" * 20, "mixed": ("abc" + WORD) * 13 + "abc", "dense": WORD * 20}
CASES = list(itertools.product(("runs", "shape"), ROWS))
ITERATIONS = 100


def corpus(row):
    return ("\033[?2027h\033[?7l" + "\r\n".join([row] * 40)).encode()


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def source_digest(base):
    files = subprocess.check_output(
        ["git", "-C", base, "diff", "--name-only", "HEAD", "--", "src"], text=True
    ).splitlines()
    files += [str(p.relative_to(base)) for p in (base / "src/font/shaper").glob("khmer_*.zig")]
    return hashlib.sha256("".join(name + ":" + digest(base / name) + "\n"
                                  for name in sorted(set(files))).encode()).hexdigest()


def check_probe(fields, mode, text):
    lines, khmer, natural, glyphs, runs, width, height = fields
    if (lines != 40 or khmer != (0 if text == "ascii" else 40) or
            min(glyphs, runs) < lines or min(width, height) <= 0):
        raise ValueError(f"invalid font or grid: {fields}")
    if mode == "enabled" and text != "ascii":
        if natural < lines:
            raise ValueError(f"missing native layout: {fields}")
    elif natural:
        raise ValueError(f"unexpected native layout: {fields}")


def sample(binary, path, mode, action, verify=False, width=120):
    env = {k: v for k, v in os.environ.items() if not k.startswith("KHMER_")}
    if mode == "enabled":
        env.update(KHMER_POC="1", KHMER_NATURAL="1", KHMER_AUTO_ROWS="1")
    args = [binary, "+shaper-rows", "--mode=" + action, f"--terminal-cols={width}", "--terminal-rows=40",
            "--iterations=" + str(1 if verify else ITERATIONS), "--data=" + str(path)]
    if verify:
        args.append("--verify=true")
    start = time.perf_counter_ns()
    proc = subprocess.run(args, env=env, capture_output=True, text=True, timeout=60)
    wall = time.perf_counter_ns() - start
    result = re.findall(r"^M6_NS (\d+)$", proc.stderr, re.M)
    if proc.returncode or len(result) != 1 or not 0 < int(result[0]) <= wall:
        raise ValueError(f"{mode} {action} {path.name}: {proc.stderr[-800:]}")
    if verify:
        probes = re.findall(r"^M6_VERIFY ([0-9 ]+)$", proc.stderr, re.M)
        if len(probes) != 1:
            raise ValueError(proc.stderr[-600:])
        fields = list(map(int, probes[0].split()))
        check_probe(fields, mode, path.stem)
        return fields
    return [int(result[0]), wall]


def check_width(normal, wide, narrow):
    if normal != wide or narrow[3] >= normal[3]:
        raise ValueError("row must fill exactly 120 columns")


DISPATCH = "05ce88036b8b513292e0085f6b5b5e45b67032cd26bf5ba0915ed40f1a00dd0e"


def run(root, out, dispatch=False):
    out.mkdir()
    bins = {}
    for host in ("stock", "full"):
        base = root / host
        if subprocess.check_output(["git", "-C", base, "rev-parse", "HEAD"], text=True).strip() != REV:
            raise ValueError("wrong Ghostty revision")
        if source_digest(base) != (DISPATCH if dispatch and host == "full" else SOURCES[host]):
            raise ValueError(f"{host} does not match frozen candidate and benchmark patch")
        if digest(base / "src/benchmark/KantumruyPro.ttf") != FONT:
            raise ValueError("wrong font")
        bins[host] = base / "zig-out/bin/ghostty-bench"
    bins["disabled"] = bins["enabled"] = bins.pop("full")
    paths = {text: out / (text + ".txt") for text in ROWS}
    for text, path in paths.items():
        path.write_bytes(corpus(ROWS[text]))
    probes = {}
    controls = {}
    for text, path in paths.items():
        probes[text] = {mode: sample(bins[mode], path, mode, "shape", True) for mode in MODES}
        controls[text] = {str(w): sample(bins["stock"], path, "stock", "shape", True, w)
                          for w in (119, 160)}
        check_width(probes[text]["stock"], controls[text]["160"], controls[text]["119"])
        if probes[text]["stock"] != probes[text]["disabled"]:
            raise ValueError("stock and disabled controls disagree")
    if len({tuple(p[-2:]) for group in probes.values() for p in group.values()}) != 1:
        raise ValueError("grid metrics differ")
    data = dict(dispatch=dispatch, ghostty=REV, candidate=CANDIDATE, font=FONT, iterations=ITERATIONS,
                binaries={mode: digest(path) for mode, path in bins.items()},
                inputs={text: digest(path) for text, path in paths.items()}, probes=probes, controls=controls,
                warmups=[], trials=[])
    print(probes, flush=True)
    for i, order in enumerate([MODES, MODES[::-1], *ORDER]):
        batch = {}
        for action, text in CASES[i % len(CASES):] + CASES[:i % len(CASES)]:
            batch[action + "-" + text] = {
                m: sample(bins[m], paths[text], m, action) for m in order
            }
        data["warmups" if i < 2 else "trials"].append(batch)
        (out / "samples.json").write_text(json.dumps(data, indent=2) + "\n")
        print(i + 1, order, flush=True)
    return data


def report(data):
    if len(data["trials"]) != len(ORDER) or len(data["warmups"]) != 2:
        raise ValueError("incomplete session")
    if data["binaries"]["disabled"] != data["binaries"]["enabled"]:
        raise ValueError("different patched executables")
    print("case,mode,median_ms_per_screen,p95_ms_per_screen,median_paired_vs_stock_pct,median_paired_vs_disabled_pct")
    for action, text in CASES:
        key = action + "-" + text
        batches = [trial[key] for trial in data["trials"]]
        if [tuple(batch) for batch in batches] != ORDER:
            raise ValueError("wrong trial order")
        for mode in MODES:
            times = [b[mode][0] / data["iterations"] / 1e6 for b in batches]
            p95 = sorted(times)[math.ceil(.95 * len(times)) - 1]
            changes = [median(100 * (b[mode][0] / b[ref][0] - 1) for b in batches)
                       for ref in ("stock", "disabled")]
            print(f"{key},{mode},{median(times):.4f},{p95:.4f},{changes[0]:+.2f},{changes[1]:+.2f}")


if __name__ == "__main__":
    if len(sys.argv) == 2:
        report(json.loads(Path(sys.argv[1]).read_text()))
    else:
        if sys.argv[3:] not in ([], ["--dispatch"]):
            raise SystemExit("expected optional --dispatch")
        run(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), bool(sys.argv[3:]))
