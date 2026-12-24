"""Compare CoreText and HarfBuzz with identical faces and pixel sizes."""
import json
from pathlib import Path
import subprocess
import sys

for family, effective, extension in [
    ("Khmer MN", 44.463157653808594, "ttc"),
    ("Khmer Sangam MN", 81.10079956054688, "ttf"),
]:
    path = Path("/System/Library/Fonts/Supplemental") / f"{family}.{extension}"
    for size in [36, effective]:
        lines = subprocess.check_output([sys.argv[1], family.replace(" ", ""), str(size)], text=True)
        for line in lines.splitlines():
            ct = json.loads(line)
            glyphs = ct["glyphs"]
            scale = 65536
            result = subprocess.check_output([
                "hb-shape", path, ct["text"], "--face-index=0", "--no-glyph-names",
                "--output-format=json", f"--font-size={round(size * scale)}",
            ], text=True)
            hb = json.loads(result)
            x = 0
            origins = []
            for g in hb:
                origins.append(((x + g["dx"]) / scale, g["dy"] / scale))
                x += g["ax"]
            ids = [g["g"] for g in hb]
            ct["hb_ids"] = ids
            ct["hb_origins"] = origins
            ct["height"] = max(g["top"] for g in glyphs) - min(g["bottom"] for g in glyphs)
            if ids == [g["id"] for g in glyphs]:
                ct["max_delta"] = max(max(abs(g["x"]-x), abs(g["y"]-y))
                                      for g, (x, y) in zip(glyphs, origins))
            print(json.dumps(ct, ensure_ascii=False, separators=(",", ":")))
