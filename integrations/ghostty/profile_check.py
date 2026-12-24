"""Verify Display captures against pinned sRGB hashes without fuzzy image tests."""
import hashlib

from PIL import Image


def register(pairs, original, current):
    with Image.open(original) as old, Image.open(current) as new:
        if (old.size != new.size or "srgb" not in old.info or
                not new.info.get("icc_profile")):
            raise ValueError("expected matching sRGB and Display captures")
        # Calibration is limited to the first two rows (one A and one B).
        box = (0, 0, old.width, 50)
        pairs.update(zip(new.convert("RGB").crop(box).getdata(),
                         old.convert("RGB").crop(box).getdata()))
    return validate(pairs)


def validate(pairs):
    if not pairs or len(dict(pairs)) != len(pairs) or len({y for x, y in pairs}) != len(pairs):
        raise ValueError("palette must be one-to-one")
    if any(len(x) != 3 or len(y) != 3 or max(abs(a - b) for a, b in zip(x, y)) > 1
           for x, y in pairs):
        raise ValueError("unexpected channel change")
    return {x: bytes(y) for x, y in pairs}


def verify(path, expected, palette):
    with Image.open(path) as im:
        if not im.info.get("icc_profile") or list(im.size) != expected[0]:
            raise ValueError(f"unexpected capture format in {path}")
        rgb = im.convert("RGB")
        h = hashlib.sha256()
        for y in range(0, rgb.height, 50):
            band = rgb.crop((0, y, rgb.width, min(y + 50, rgb.height)))
            h.update(b"".join(palette[color] for color in band.getdata()))
        if h.hexdigest() != expected[1]:
            raise ValueError(f"changed reference pixels in {path}")


if __name__ == "__main__":
    import json
    from pathlib import Path
    import sys

    import visual

    old, current, reference = map(Path, sys.argv[1:])
    data = json.loads(reference.read_text())
    pairs = set()
    for mode in ("stock", "shared"):
        name = f"{mode}-initial.png"
        expected = data["80"][mode]["mixed"]["pixels"]
        if visual.pixels(old / "80" / name)[1] != expected[1]:
            raise ValueError("unrecognized calibration capture")
        register(pairs, old / "80" / name, current / "80" / name)
    print(json.dumps(sorted(pairs), separators=(",", ":")))
