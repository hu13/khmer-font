"""Single-batch diagnostics only. Require pixel parity, never award M6."""
import csv
import json
from pathlib import Path
import sys

from dynamic_report import collect, summarize_batches, validate, OPS, TEXT, MODES


def compare(go, zig):
    rows = []
    for width in ("80", "160"):
        for mode in MODES:
            for text in TEXT:
                a, b = (data[width][mode][text] for data in (go, zig))
                if a["pixels"] != b["pixels"]:
                    raise ValueError(f"Go/Zig pixel mismatch at {width} {mode} {text}")
                for name, trial in (("go", a), ("zig", b)):
                    for frame in trial["initial"]:
                        validate(frame, mode, text)
                    if mode == "shared" and text != "ascii":
                        if not any(f[7] and f[8] for f in trial["initial"]):
                            raise ValueError(f"missing cold layout in {width} {name} {text}")
                    for op in OPS:
                        if len(trial[op]) != 1:
                            raise ValueError("expected one diagnostic batch")
                        stats = summarize_batches(trial[op], mode, text, op)
                        rows.append(dict(suite=name, width=width, mode=mode, text=text, op=op, **stats))
    return rows


if __name__ == "__main__":
    go, zig, output = map(Path, sys.argv[1:])
    data = dict(go=collect(go), zig=collect(zig))
    rows = compare(**data)
    output.mkdir()
    (output / "dynamic.pending.json").write_text(json.dumps(data, separators=(",", ":")) + "\n")
    with (output / "dynamic.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
