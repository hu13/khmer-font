"""Reproduce HarfBuzz reference panels for the native macOS corpus demo."""
import base64
from collections import Counter
from functools import lru_cache
import itertools
import json
from pathlib import Path
import subprocess
import sys

from corpus import PAGES
from width_probe import groups, khmer

HERE = Path(__file__).resolve().parent
FONT = "/System/Library/Fonts/Supplemental/Khmer MN.ttc"
CELL = 22  # device pixels at 18 pt, 2x, 56 columns in demo4


@lru_cache(None)
def shape(text, face=0, points=18):
    data = subprocess.check_output([
        "hb-shape", FONT, text, f"--face-index={face}", f"--font-size={points * 128}",
        "--shapers=ot", "--script=Khmr", "--language=km", "--direction=ltr",
        "--no-glyph-names", "--output-format=json",
    ])
    glyphs = json.loads(data)
    if not glyphs or any(not g["g"] or g["ay"] for g in glyphs):
        raise ValueError(f"Unexpected glyphs in {text}")
    return glyphs


def shape_row(row, host, cli, face=0, points=18):
    result = []
    for is_khmer, part in itertools.groupby(row, key=khmer):
        items = list(part)
        if not is_khmer:
            for s in items:
                # Terminal context around Khmer stays fixed across reference panels.
                width = 0 if s == "\u200b" else (2 if s in "中文" else 1)
                result.append(dict(text=s, host=width, cli=width, glyphs=[]))
            continue
        glyphs = shape("".join(items), face, points)
        index = 0
        for s in items:
            subset = [g for g in glyphs if index <= g["cl"] < index + len(s)]
            if not subset:
                raise ValueError(f"Cross-group ligature in {s}")
            result.append(dict(text=s, host=host[s], cli=cli[s], glyphs=subset))
            index += len(s)
        if [g for item in result[-len(items):] for g in item["glyphs"]] != glyphs:
            raise ValueError("Cannot divide reordered run")
    return result


def prepare(source, out):
    rows = groups(source)
    host = json.loads((out / "widths.json").read_text())
    table = HERE.parents[1] / "internal/khmer/pieces.txt"
    cli = {s: int(n) for s, n in (line.split("\t") for line in table.read_text().splitlines())}
    shaped = [shape_row(row, host, cli) for row in rows]
    counts = Counter(s for row in rows for s in row if khmer(s))
    metrics = []
    for s, count in counts.items():
        advance = sum(g["ax"] for g in shape(s)) / 64
        metrics.append(dict(text=s, count=count, advance=advance, host=host[s], cli=cli[s]))
    print(len(metrics), "distinct groups")
    for key in ("host", "cli"):
        print(key, sum(m["count"] for m in metrics if m["advance"] > CELL*m[key]),
              "occurrences exceeding allocation")
    print("different", sum(m["count"] for m in metrics if m["host"] != m["cli"]))
    print([m for m in metrics if m["text"] in ("សួ","ក្រ","ស្ត្រី","ខ្មែ","ក","កែ")])
    (out / "shaped.json").write_text(json.dumps(shaped, ensure_ascii=False))
    (out / "metrics.json").write_text(json.dumps(metrics, ensure_ascii=False, indent=2))


def report(captures, out):
    panels = {}
    for mode in ("baseline", "embedded", "natural", "cli", "core", "host", "spaced", "fixed"):
        folder = captures if mode in ("baseline", "embedded") else out
        panels[mode] = []
        for i in range(len(PAGES)):
            data = (folder / f"{mode}{i}.png").read_bytes()
            if mode not in ("fixed", "spaced") and data[16:24] != bytes.fromhex("000004e0000002f0"):
                raise ValueError("Expected 1248 × 752 captures")
            panels[mode].append(base64.b64encode(data).decode("ascii"))
    metrics = json.loads((out / "metrics.json").read_text())
    template = (HERE / "comparison.html").read_text()
    html = template.replace("/*PANELS*/", json.dumps(panels)).replace("/*METRICS*/", json.dumps(metrics))
    fixed = json.loads((out / "spacing.json").read_text())["fixed"]
    html = html.replace("Fixed 74 px grid", f"Fixed {fixed} px grid")
    (out / "four-way.html").write_text(html)


if __name__ == "__main__":
    source, captures, out = (Path(p).resolve() for p in sys.argv[1:])
    prepare(source, out)
    subprocess.run(["swiftc", HERE / "reference.swift", "-o", out / "render"], check=True)
    subprocess.run([out / "render", out, "--measure"], check=True)
    pages = json.loads((out / "ink.json").read_text())
    request = dict(pages=pages, minimum=48, gap=8)
    spacing = subprocess.check_output(["go", "run", "./tools/line-spacing"],
                                      cwd=HERE.parents[1], input=json.dumps(request).encode())
    (out / "spacing.json").write_bytes(spacing)
    print(spacing.decode())
    subprocess.run([out / "render", out], check=True)
    report(captures, out)
