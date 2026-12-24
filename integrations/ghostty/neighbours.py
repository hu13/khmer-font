"""Live two-sided occupied-cell probe for all 34 corpus entries."""
import json
import os
from pathlib import Path
import re
import select


def cursor():
    os.write(1, b"\033[6n")
    data = b""
    for _ in range(24):
        if not select.select([0], [], [], 1)[0]:
            break
        data += os.read(0, 1)
        if data.endswith(b"R"):
            break
    match = re.fullmatch(rb"\033\[(\d+);(\d+)R", data)
    if not match:
        raise RuntimeError("Missing fixture cursor report")
    return [int(n)-1 for n in match.groups()]


def draw(rows, page, prefix):
    # Leave room for wrapping, a shaping probe and an isolated bar.
    start, stop = ((1, 10), (10, 18), (18, 27), (27, 35))[page]
    bar = b"\033[36m|\033[0m"
    os.write(1, b"\033[?25l\033[2J\033[H")
    marks = {}
    lines = []
    examples = [(str(i), rows[i-1]["text"]) for i in range(start, stop)]
    if page == 3:
        # Retain the raw leading marks on page 2. A second independent
        # check supplies a Khmer base so the bar cannot become the base.
        examples.extend((f"{i}-base", "ក" + rows[i-1]["text"]) for i in (24, 25))
    for index, text in examples:
        left = cursor()
        lines.append(bar + text.encode() + bar)
        os.write(1, bar + text.encode())
        right = cursor()
        os.write(1, bar + b"\r\n")
        marks[index] = [left, right]
    control = cursor()
    if control[0] >= os.get_terminal_size().lines:
        raise ValueError("Missing space for the control")
    # Replay as one synchronized frame after all cursor queries.
    lines.append(bar + "   ក្រ".encode())
    os.write(1, b"\033[?2026h\033[2J\033[H" + b"\r\n".join(lines) + b"\033[1;54H\033[?2026l")
    Path(f"{prefix}{page}.cells").write_text(json.dumps([control, marks]))


def check(folder, grid_rows, repeats):
    from PIL import Image, ImageChops
    report = {}
    for page in range(4):
        paths = [folder / f"run{i}-{page}.cells" for i in range(repeats)]
        if len({p.read_bytes() for p in paths}) != 1:
            raise ValueError("Cursor coordinates changed across launches")
        control, marks = json.loads(paths[0].read_text())
        with Image.open(folder / f"run0-{page}.png") as shot:
            image = shot.convert("RGB")
        width, dx = divmod(image.width, 56)
        height, dy = divmod(image.height, grid_rows)
        if dx or dy:
            raise ValueError("Unexpected window geometry")

        def cell(pos):
            row, col = pos
            x, y = col * width, row * height
            return image.crop((x, y, x + width, y + height))

        ref = cell(control)
        if ref.convert("L").getextrema()[1] < 100:
            raise ValueError("Empty reference cell")
        for sample, (left, right) in marks.items():
            if left[1] or right[0] >= control[0]:
                raise ValueError("Fixture scroll or wrap error")
            report[sample] = [ImageChops.difference(ref, cell(pos)).getbbox()
                              for pos in (left, right)]
    if len(report) != 36:
        raise ValueError("Missing samples")
    return report
