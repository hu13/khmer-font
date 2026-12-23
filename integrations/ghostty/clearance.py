"""Validate the live 56-column dark fixture using the measured cell geometry."""
import re
from PIL import Image


def clearance(folder, run, grid_rows):
    log = (folder / f"run{run}-.log").read_text()
    measured = set(re.findall(r"auto_rows=true height=(\d+) baseline=(\d+)", log))
    used = set(re.findall(r"natural=(true|false) cell_px=(\d+) row_px=(\d+)", log))
    if len(measured) != 1 or len(used) != 1:
        raise ValueError("Expected one stable measured and rendered grid")
    height, baseline = map(int, measured.pop())
    natural, width, step = used.pop()
    width, step = int(width), int(step)
    if step != height or not 0 < baseline < height:
        raise ValueError("Measured grid differs from rendered grid")
    gaps = []
    for page, minimum in enumerate((12, 5, 9, 9)):
        with Image.open(folder / f"run{run}-{page}.png") as shot:
            image = shot.convert("L")
        # The borderless fixture has symmetric padding. Reject a resized
        # window so that a scrolled-off sample cannot pass as blank space.
        dx, dy = image.width - 56 * width, image.height - grid_rows * height
        if not (0 <= dx < width and 0 <= dy < height and dx % 2 == dy % 2 == 0):
            raise ValueError(f"Unexpected window geometry {image.size} for {width} × {height}")
        x, y = dx // 2, dy // 2
        background = image.getpixel((image.width // 2, image.height - y - 1))
        if background > 80:
            raise ValueError("Expected a dark fixture")
        ink = image.point(lambda v: 255 if v > background + 10 else 0)
        rows = []
        for index in range(grid_rows):
            top = y + index * height
            box = ink.crop((x, top, x + 56 * width, top + height)).getbbox()
            if box is None:
                continue
            if index != len(rows) or box[1] == 0 or box[3] == height:
                raise ValueError(f"Missing row or ink touching edge on page {page}, row {index}")
            rows.append((box[1], height - box[3]))
        if len(rows) < minimum:
            raise ValueError(f"Missing fixture rows on page {page}")
        gaps.append(min(a[1] + b[0] for a, b in zip(rows, rows[1:])))
    return dict(probe_natural=natural == "true", width=width, height=height, baseline=baseline, minimum_gaps=gaps)
