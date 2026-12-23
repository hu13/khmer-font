"""Run the macOS adaptive Khmer style and size matrix."""
from collections import defaultdict
import base64
import json
from pathlib import Path
import subprocess
import sys

from four_way import HERE, shape_row
from width_probe import groups


def run(source, out):
    rows = groups(source)
    out.mkdir(parents=True, exist_ok=True)
    subprocess.run(["swiftc", "-O", HERE / "reference.swift", "-o", out / "render"], check=True)
    subprocess.run(["go", "build", "-o", out / "spacing", "./tools/line-spacing"],
                   cwd=HERE.parents[1], check=True)
    panels = {}
    for points in (18, 24, 32):
        for face in (0, 1):
            # Khmer uses only its natural advances in these panels.
            unused = defaultdict(int)
            data = [shape_row(row, unused, unused, face, points) for row in rows]
            for italic in (False, True):
                style = ("bold" if face else "regular") + ("-italic" if italic else "")
                folder = out / f"{points}-{style}"
                folder.mkdir(exist_ok=True)
                (folder / "shaped.json").write_text(json.dumps(data))
                cmd = [out / "render", folder, "--styles", str(points)]
                if face:
                    cmd.append("--bold")
                if italic:
                    cmd.append("--italic")
                subprocess.run(cmd + ["--measure"], check=True, stdout=subprocess.DEVNULL)
                request = dict(pages=json.loads((folder / "ink.json").read_text()),
                               minimum=48 * points / 18,
                               gap=8 * points / 18 + 2)  # Allow for raster rounding.
                schedule = subprocess.check_output([out / "spacing"], input=json.dumps(request).encode())
                (folder / "spacing.json").write_bytes(schedule)
                print(folder.name, flush=True)
                log = subprocess.check_output(cmd, text=True)
                print(log, end="")
                panels[folder.name] = []
                for i, summary in enumerate(log.splitlines()):
                    png = (folder / f"spaced{i}.png").read_bytes()
                    panels[folder.name].append(dict(png=base64.b64encode(png).decode(),
                                                    gap=int(summary.split()[-1])))
                if len(panels[folder.name]) != 4:
                    raise ValueError("Expected four checked pages")
    template = (HERE / "styles.html").read_text()
    (out / "styles.html").write_text(template.replace("/*PANELS*/", json.dumps(panels)))


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]).resolve())
