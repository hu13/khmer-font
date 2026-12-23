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


def sample14_spaces(frame, top, bottom):
    """Compare the first visual line of sample 14 with the 18 pt Khmer MN reference."""
    # Exclude the row number and align on the first Khmer ink column. The
    # offline panel and the live terminal have different outer padding.
    with Image.open(frame) as shot:
        band = shot.convert("L").crop((75, top, shot.width - 8, bottom))
    columns = [x for x in range(band.width)
               if band.crop((x, 0, x + 1, band.height)).getextrema()[1] > 115]
    actual = [(a + 1 - columns[0], b - columns[0])
              for a, b in zip(columns, columns[1:]) if b - a > 12]
    # HarfBuzz spaced1.png, regular 18 pt. Allow one raster pixel per edge.
    expected = [(503, 531), (754, 779)]
    if len(actual) != len(expected) or any(
        abs(x - y) > 1 for pair, target in zip(actual, expected)
        for x, y in zip(pair, target)
    ):
        raise ValueError(f"Sample 14 word boundaries {actual}, expected {expected}")
    return [end - start for start, end in actual]


def sample1_spaces(frame, top, bottom, punctuation):
    """Check both words in sample 1, excluding the label and fixed ASCII bang."""
    with Image.open(frame) as shot:
        band = shot.convert("L").crop((75, top, punctuation, bottom))
    columns = [x for x in range(band.width)
               if band.crop((x, 0, x + 1, band.height)).getextrema()[1] > 115]
    gaps = [(a, b) for a, b in zip(columns, columns[1:]) if b - a > 12]
    if len(gaps) != 1:
        raise ValueError(f"Expected one visible word separator in sample 1, got {gaps}")
    a, b = gaps[0]
    spans = [a - columns[0] + 1, b - a - 1, columns[-1] - b + 1]
    if any(abs(actual - expected) > 1 for actual, expected in zip(spans, [62, 24, 139])):
        raise ValueError(f"Sample 1 word, gap, word widths {spans} differ from HarfBuzz")
    return spans


def sample6_gaps(frame, top, bottom):
    """Check the five ink groups of សក្តានុពល in the regular 18 pt fixture."""
    with Image.open(frame) as shot:
        band = shot.convert("L").crop((75, top, 340, bottom))
    cols = [x for x in range(band.width)
            if band.crop((x, 0, x + 1, band.height)).getextrema()[1] > 115]
    edges = [(a + 1 - cols[0], b - cols[0])
             for a, b in zip(cols, cols[1:]) if b > a + 1]
    # Check each edge relative to the first visible pixel. Total word width
    # alone missed the touching first pair and the extra space before នុ.
    reference = [(30, 32), (59, 66), (81, 85), (102, 109)]
    if len(edges) != len(reference) or any(
        abs(x - y) > 1 for pair, expected in zip(edges, reference)
        for x, y in zip(pair, expected)
    ):
        raise ValueError(f"Sample 6 internal gaps {edges}, expected {reference}")
    return [end - start for start, end in edges]
