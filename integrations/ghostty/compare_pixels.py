"""Verify four complete, decoded corpus captures, including dimensions."""
import hashlib
import json
import sys

from PIL import Image


def compare(left, right):
    results = []
    for page in range(4):
        with Image.open(f"{left}{page}.png") as a, Image.open(f"{right}{page}.png") as b:
            pixels = a.convert("RGBA").tobytes()
            if a.size != b.size or pixels != b.convert("RGBA").tobytes():
                raise ValueError(f"Different pixels on page {page}")
            results.append(dict(page=page, size=a.size, rgba_sha256=hashlib.sha256(pixels).hexdigest()))
    return results


if __name__ == "__main__":
    print(json.dumps(compare(*sys.argv[1:]), indent=2))
