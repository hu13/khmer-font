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


def ink_gaps(image, box, threshold=115):
    """Return blank runs relative to the first ink column, ignoring side bearings."""
    columns, _ = image.crop(box).point(lambda v: 255 if v > threshold else 0).getprojection()
    ink = [i for i, value in enumerate(columns) if value]
    if not ink:
        raise ValueError(f"No visible ink in {box}")
    return [(a + 1 - ink[0], b - a - 1) for a, b in zip(ink, ink[1:]) if b > a + 1]


def horizontal_matrix(folder, points, rows):
    """Measure word boundaries in the dedicated samples 1, 6 and 14 fixture."""
    log = (folder / "run0-.log").read_text()
    match = re.search(r"natural=true cell_px=(\d+) row_px=(\d+)", log)
    if not match:
        raise ValueError("Expected a natural-placement probe")
    width, height = map(int, match.groups())
    report = {}
    for page, style in enumerate(("regular", "bold", "italic", "bold-italic")):
        with Image.open(folder / f"run0-{page}.png") as shot:
            image = shot.convert("L")
        x = (image.width - 56 * width) // 2
        y = (image.height - rows * height) // 2
        if not (0 <= x < width / 2 and 0 <= y < height / 2):
            raise ValueError("Unexpected grid geometry")
        result = {}
        for row, sample in enumerate((1, 6, 14)):
            top = y + row * height
            # Omit label and stop at the ASCII exclamation mark's cell.
            right = x + (14 if sample == 1 else 56) * width
            gaps = ink_gaps(image, (x + 3 * width, top, right, top + height))
            if sample != 6:
                gaps = [(start, gap) for start, gap in gaps if gap > width / 2]
            check_edges(sample, gaps, points)
            if sample == 1 and image.crop((right - 1, top, right, top + height)).getextrema()[1] > 115:
                raise ValueError("Ink touches following punctuation cell")
            result[sample] = gaps
        report[style] = result
    return report


def check_edges(sample, gaps, points):
    """Scale the regular reference to catch fallback, independently of SGR traits."""
    edges = {
        1: [(62, 86)],
        6: [(30, 32), (59, 66), (81, 85), (102, 109)],
        14: [(503, 531), (754, 779)],
    }[sample]
    scale = points / 18
    # Allow an extra raster pixel for rounding the scaled reference and grid.
    tolerance = 1 if points == 18 else 3
    if len(gaps) != len(edges) or any(
        abs(start - left * scale) > tolerance or abs(start + gap - right * scale) > tolerance
        for (start, gap), (left, right) in zip(gaps, edges)
    ):
        raise ValueError(f"Sample {sample} at {points} pt changed internal spacing {gaps}")


def interaction_spacing(folder, points, rows):
    """Check padded, column zero, single space, ASCII prefix and colored text."""
    log = (folder / "run0-.log").read_text()
    match = re.search(r"natural=true cell_px=(\d+) row_px=(\d+)", log)
    if not match:
        raise ValueError("Expected a natural-placement probe")
    width, height = map(int, match.groups())
    with Image.open(folder / "run0-0.png") as shot:
        image = shot.convert("L")
    y = (image.height - rows * height) // 2
    result = []
    for row, left in enumerate((3, 0, 1, 2, 0)):
        top = y + row * height
        gaps = ink_gaps(image, (left * width, top, image.width, top + height), 100)
        check_edges(6, gaps, points)
        result.append(gaps)
    return result


def occupied_ink(folder, rows):
    """Measure painted masks independently of advance widths (sample 6)."""
    from PIL import ImageChops
    log = (folder / "run0-.log").read_text()
    measured = set(re.findall(r"cell_px=(\d+) row_px=(\d+)", log))
    if len(measured) != 1:
        raise ValueError("Expected one measured grid")
    width, height = map(int, measured.pop())
    report = []
    for i in range(4):
        with Image.open(folder / f"run0-{i}.png") as shot:
            image = shot.convert("RGB")
        x = (image.width - 56 * width) // 2
        y = (image.height - rows * height) // 2
        if not (0 <= 2*x < width and 0 <= 2*y < height and
                image.size == (56 * width + 2*x, rows * height + 2*y)):
            raise ValueError("Unexpected ink fixture geometry")

        def band(row):
            top = y + row * height
            return image.crop((x, top, x + 7 * width, top + height))
        pair, word, bar, free = [band(row) for row in range(4)]

        def mask(im):
            return im.convert("L").point(lambda v: 255 if v > 100 else 0)
        bar_mask = mask(bar)
        bounds = [mask(im).getbbox() for im in (word, bar, free)]
        if any(b is None for b in bounds):
            raise ValueError("Missing ink control")
        # A coloured stroke may be darker than the background in one
        # channel. Copy the entire isolated stroke including antialiasing.
        background = Image.new("RGB", bar.size, bar.getpixel((0, 0)))
        r, g, b = ImageChops.difference(bar, background).split()
        painted = ImageChops.lighter(ImageChops.lighter(r, g), b).point(lambda v: 255 if v else 0)
        composite = Image.composite(bar, word, painted)
        changed = ImageChops.difference(pair, bar)
        changed.paste((0, 0, 0), mask=ImageChops.invert(bar_mask))
        # Compare spacing in the bounded word with the same word at its
        # natural width. A clean bar alone can hide collapsed inner gaps.
        gaps = ink_gaps(word.convert("L"), (0, 0, word.width, height), 100)
        natural = ink_gaps(free.convert("L"), (0, 0, free.width, height), 100)
        report.append(dict(word=bounds[0], bar=bounds[1], unpadded=bounds[2],
                           gaps=gaps, natural_gaps=natural,
                           shared_pixels=sum(ImageChops.multiply(mask(word), bar_mask).getdata()) // 255,
                           bar_changed=changed.getbbox() is not None,
                           composite_matches=ImageChops.difference(pair, composite).getbbox() is None))
    return report

def check_occupied_ink(report, *, sample6=True):
    """Keep observations available even if a neighbour changes."""
    if len(report) != 4:
        raise ValueError("Missing bar controls")
    for i, item in enumerate(report):
        if item["shared_pixels"] or item["bar_changed"] or not item["composite_matches"]:
            raise ValueError(f"Occupied neighbour changed in case {i}: {item}")

        if sample6:
            bounded = item["gaps"]
            natural = item["natural_gaps"]
            if len(bounded) != 4 or len(natural) != 4:
                raise ValueError(f"Missing sample 6 gaps in case {i}: {bounded}, {natural}")
            scale = ((item["word"][2] - item["word"][0]) /
                     (item["unpadded"][2] - item["unpadded"][0]))
            for (x, w), (ref, gap) in zip(bounded, natural):
                if abs(x - scale * ref) > 2 or abs(x + w - scale * (ref + gap)) > 2:
                    raise ValueError(f"Distorted spacing in case {i}: {bounded}, {natural}")
