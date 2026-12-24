"""Verify the preserved window evidence independently of the native glyph test."""
import json
from pathlib import Path

from PIL import Image

root = Path(__file__).resolve().parents[1] / "evidence"
for size, w, h in [(12, 14, 32), (18, 22, 48)]:
    before = root / ("z73/stock12" if size == 12 else "z72")
    after = root / f"z73/fit{size}"
    for variant in ("stock", "no-liga", "sangam"):
        widths = json.loads((before / f"{variant}.json").read_text())
        assert widths == json.loads((after / f"{variant}.json").read_text())
        assert widths["ខ្ញុំ"] == widths["ក្រ"] == 2
        assert widths["សក្តានុពល"] == 6
        a, b = [Image.open(folder / f"{variant}.png").convert("RGB") for folder in (before, after)]
        assert a.size == b.size == (64*w, 16*h)
        # The isolated ASCII bar is at column 24 on row 5 (zero based).
        rect = (24*w, 5*h, 25*w, 6*h)
        assert a.crop(rect).tobytes() == b.crop(rect).tobytes()

        def ink(image, group):
            region = image.crop((16*w*group, 0, 16*w*(group+1), 4*h)).convert("L")
            return {(x, y) for y in range(region.height) for x in range(region.width)
                    if region.getpixel((x, y)) > 100}

        assert ink(a, 0) & ink(a, 1)
        upper, lower, pair, control = (ink(b, i) for i in range(4))
        assert upper and lower and control - lower
        assert all(h <= y < 2*h for x, y in upper)
        assert all(2*h <= y < 3*h for x, y in lower)
        assert pair == upper | lower and lower <= control
        print(size, variant, "PASS")
