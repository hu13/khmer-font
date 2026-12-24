"""Check the pinned macOS redraw fixture without publishing timings."""
from pathlib import Path
import subprocess
import sys

import measure
import visual


def run(stock, shared, out):
    here = Path(__file__).resolve()
    refs = here.parent / "evidence/m6-redraw-macos-2x-8pt-v1"
    for app in (stock, shared):
        measure.check_presentation(app, True)
    out.mkdir()
    subprocess.run(["swiftc", here.with_name("window.swift"), "-o", out / "window"], check=True)
    folder = out / "0"
    folder.mkdir()
    changed = []
    for mode, app in (("stock", stock), ("disabled", shared), ("shared", shared)):
        logs, size = measure.launch(app, mode, "redraw", folder, background=True)
        if "M2E_BACKGROUND_V2" not in logs or size != [120, 40]:
            raise ValueError(f"unexpected launch or dimensions in {mode}")
        for case in visual.WORKLOADS:
            path = folder / f"{mode}-{case}.png"
            visual.check_grid(path, case)
            if visual.pixels(path) != visual.pixels(refs / path.name):
                changed.append(path.name)
            else:
                print(f"{path.name} matched", flush=True)
    if changed:
        raise ValueError(f"pixels differ from approved redraw references in {folder}: {changed}")


if __name__ == "__main__":
    run(sys.argv[1], sys.argv[2], Path(sys.argv[3]).resolve())
