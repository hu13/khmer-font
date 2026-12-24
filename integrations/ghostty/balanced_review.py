"""Capture Balanced controls independently of timed runs. Never approve images here."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
import sys

import measure
import visual

EXE = "macos/build/ReleaseLocal/Ghostty.app/Contents/MacOS/ghostty"


def apps(root):
    return {mode: str(root / host / EXE) for mode, host in
            (("stock", "dyn-stock"), ("disabled", "dyn-full"), ("shared", "dyn-full"))}


def helper(out):
    out.mkdir()
    subprocess.run(["swiftc", Path(__file__).with_name("window.swift"), "-o", out / "window"], check=True)


def review(root, out):
    helper(out)
    redraw = out / "capture"
    redraw.mkdir()
    hosts = apps(root)

    def capture(mode):
        app = hosts[mode]
        logs, size = measure.launch(app, mode, "redraw", redraw, background=True, balanced=True)
        if size != [120, 40] or logs.count("M2E_GRID") != int(mode == "shared"):
            raise ValueError("incorrect grid")
        for name in visual.WORKLOADS:
            path = redraw / f"{mode}-{name}.png"
            if visual.pixels(path)[0] != (1200, 1000):
                raise ValueError("incorrect Balanced dimensions")
            path.rename(out / path.name)
        return measure.measure(app, mode, "selection", out, background=True, balanced=True)

    with ThreadPoolExecutor(3) as pool:
        selections = dict(zip(hosts, pool.map(capture, hosts)))
    (out / "selection.json").write_text(json.dumps(selections, ensure_ascii=False, indent=2) + "\n")
    try:
        visual.validate(out, list(hosts.items()), False)
    except SystemExit:
        if not (out / "visual.json").exists():
            raise
    if not all(s["passed"] for s in selections.values()):
        raise ValueError("selection failed")


if __name__ == "__main__":
    review(*(Path(p).resolve() for p in sys.argv[1:]))
