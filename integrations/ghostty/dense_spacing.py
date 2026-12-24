"""Compare 100x24 playground captures at 15 pt, macOS 2x, starting at 007."""
from pathlib import Path
import re
import sys

from PIL import Image, ImageChops


def check(before, after):
    with Image.open(before) as a, Image.open(after) as b:
        old, new = a.convert("RGB"), b.convert("RGB")
    if old.size != (1800, 1560) or old.size != new.size:
        raise ValueError("expected 18 by 65 pixel cells")
    for row in range(23):
        box = (0, row * 65, 1800, (row + 1) * 65)
        diff = ImageChops.difference(old.crop(box), new.crop(box)).getbbox()
        if row % 5:
            if diff:
                raise ValueError(f"control row {row + 7} changed at {diff}")
            continue
        if diff and (diff[0] < 72 or diff[2] > 1386):
            raise ValueError(f"change outside granted area at {diff}")
        pixels = new.crop((72, box[1], 1386, box[3])).convert("L")
        mask = "".join("#" if pixels.crop((x, 0, x + 1, 65)).getextrema()[1] > 100
                       else " " for x in range(pixels.width))
        gaps = [len(m.group()) for m in re.finditer(" +", mask.strip())]
        # Five visible groups per word, repeated twelve times. A clipped
        # or colliding group cannot pass just by reducing the largest gap.
        if len(gaps) != 59 or max(gaps) > 7:
            raise ValueError(f"row {row + 7} has {len(gaps)+1} groups and max gap {max(gaps, default=0)}")


if __name__ == "__main__":
    check(Path(sys.argv[1]), Path(sys.argv[2]))
