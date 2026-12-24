"""Compare isolated ink with neighboring ink at matched grid coordinates."""
import json
import sys
from pathlib import Path
from PIL import Image

root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / "evidence/z72"
for name in ("stock", "no-liga", "sangam"):
    im = Image.open(root / (name + ".png")).convert("L")
    assert im.width % 64 == 0 and im.height % 16 == 0
    w, h = im.width // 64, im.height // 16
    widths = json.loads((root / (name + ".json")).read_text())

    def mask(i, y, rows):
        crop = im.crop((16*w*i, h*y, 16*w*(i+1), h*(y+rows)))
        return {(x-2*w, r-h) for r in range(crop.height) for x in range(crop.width)
                if crop.getpixel((x, r)) > 100}

    top, lower, both, control = [mask(i, 0, 4) for i in range(4)]
    assert top and lower and control and both
    print(name, "top y inclusive", min(y for x,y in top), max(y for x,y in top),
          "lower starts", min(y for x,y in lower), "intersection", len(top & lower),
          "pair vs union", len(both ^ (top | lower)), "control missing lower", len(lower-control))
    for row, prefix in [(4, ""), (7, "|")]:
        end = w * widths[prefix + "សក្តានុពល"]
        word, bar, pair, space = [mask(i, row, 3) for i in range(4)]
        assert word and bar and pair and space
        cell = {(x,y) for x,y in pair if end <= x < end+w}
        assert all(end <= x < end+w for x,y in bar)
        print("guard", bool(prefix), "bar x", end, "word x inclusive", min(x for x,y in word),
              max(x for x,y in word), "intersection", len(word & bar), "bar cell diff", len(cell ^ bar),
              "pair vs union", len(pair ^ (word | bar)), "word vs space", len(word ^ space))
