"""Compare isolated ink with neighboring ink at matched grid coordinates."""
import json
import sys
from pathlib import Path
from PIL import Image

root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / "evidence/z72"
for name in ("stock", "no-liga", "sangam"):
    im = Image.open(root / (name + ".png")).convert("L")
    assert im.size == (1408, 768)
    widths = json.loads((root / (name + ".json")).read_text())

    def mask(i, y, rows):
        crop = im.crop((352*i, 48*y, 352*(i+1), 48*(y+rows)))
        return {(x-44, r-48) for r in range(crop.height) for x in range(crop.width)
                if crop.getpixel((x, r)) > 100}

    top, lower, both, control = [mask(i, 0, 4) for i in range(4)]
    assert top and lower and control and both
    print(name, "top y inclusive", min(y for x,y in top), max(y for x,y in top),
          "lower starts", min(y for x,y in lower), "intersection", len(top & lower),
          "pair vs union", len(both ^ (top | lower)), "control missing lower", len(lower-control))
    for row, prefix in [(4, ""), (7, "|")]:
        end = 22 * widths[prefix + "សក្តានុពល"]
        word, bar, pair, space = [mask(i, row, 3) for i in range(4)]
        assert word and bar and pair and space
        cell = {(x,y) for x,y in pair if end <= x < end+22}
        assert all(end <= x < end+22 for x,y in bar)
        print("guard", bool(prefix), "bar x", end, "word x inclusive", min(x for x,y in word),
              max(x for x,y in word), "intersection", len(word & bar), "bar cell diff", len(cell ^ bar),
              "pair vs union", len(pair ^ (word | bar)), "word vs space", len(word ^ space))
