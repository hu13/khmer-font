"""Compare a single candidate batch with historical Balanced captures."""
import csv
import json
from pathlib import Path
import sys

from dynamic_report import MODES, OPS, TEXT, collect, summarize_batches, validate
import visual
from profile_check import register, verify, validate as palette


def compare(data, reference, palettes, root):
    rows = []
    for width in ("80", "160"):
        for mode in MODES:
            for text in TEXT:
                trial = data[width][mode][text]
                expected = reference[width][mode][text]["pixels"]
                # collect already checked every operation against the initial capture.
                verify(root / width / f"{mode}-{text}-initial.png", expected, palettes[text])
                for frame in trial["initial"]:
                    validate(frame, mode, text)
                if mode == "shared" and text != "ascii":
                    if not any(f[7] and f[8] for f in trial["initial"]):
                        raise ValueError("missing cold layout")
                for op in OPS:
                    if len(trial[op]) != 1:
                        raise ValueError("expected one diagnostic batch")
                    stats = summarize_batches(trial[op], mode, text, op)
                    if stats["warm_row_alloc"]:
                        raise ValueError("unexpected warm row allocation")
                    rows.append(dict(width=width, mode=mode, text=text, op=op, **stats))
    return rows


if __name__ == "__main__":
    old, root, output = map(Path, sys.argv[1:])
    reference = json.loads((output / "dynamic.pending.json").read_text())
    data = collect(root)
    pairs = {(tuple(a), tuple(b)) for a, b in json.loads((output / "mixed-display.json").read_text())}
    palettes = {"mixed": palette(pairs)}
    for text in ("ascii", "dense"):
        name = f"stock-{text}-initial.png"
        if visual.pixels(old / "80" / name)[1] != reference["80"]["stock"][text]["pixels"][1]:
            raise ValueError("calibration image differs from the recorded stock reference")
        palettes[text] = register(pairs.copy(), old / "80" / name, root / "80" / name)
    rows = compare(data, reference, palettes, root)
    extra = {text: sorted((a, tuple(b)) for a, b in colors.items() if a not in palettes["mixed"])
             for text, colors in palettes.items() if text != "mixed"}
    (output / "iterator-colors.json").write_text(json.dumps(extra, separators=(",", ":")) + "\n")
    (output / "iterator-dynamic.pending.json").write_text(json.dumps(data, separators=(",", ":")) + "\n")
    with (output / "iterator-dynamic.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
