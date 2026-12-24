"""Compare the 15 pt grid across ASCII, mixed Khmer and a return to ASCII."""
import json
import os
from pathlib import Path
import subprocess
import sys
import time

from PIL import Image
import digits
import measure
import visual

CASES = ("ascii", "mixed", "review", "return")
WIDTH = 80
STACKS = ("ក", "ក្រ", "ស្ត្រី", "ក្នុង", "សិទ្ធិ", "ខ្ញុំ", "ព្រះ", "ប្អូន")


def review_rows():
    corpus = Path(__file__).with_name("playground") / "mixed-khmer.txt"
    lines = corpus.read_text().splitlines()[25:32]
    if len(lines) != 7 or "ព្រឹកមួយ" not in lines[0]:
        raise ValueError("unexpected review corpus")
    return lines + [""] + ["  ក " + word for word in STACKS]


EDITS = ("clear", "blocked", "released")


def fixture(path, overflow=False):
    time.sleep(.65)
    if tuple(os.get_terminal_size()) != (WIDTH, 40):
        raise ValueError(os.get_terminal_size())
    for case in CASES:
        rows = (*digits.ROWS, "  ស្ត្រី ក្នុង សិទ្ធិ ខ្ញុំ ព្រះ") if case == "mixed" else ("  The quick brown fox 0123456789",)
        if case == "review":
            rows = review_rows()
        else:
            rows = rows * (40 // len(rows))
        os.write(1, ("\033[?25l\033[2J\033[H" + "\r\n".join(rows)).encode())
        time.sleep(.25)
        visual.checkpoint(path, case)

    if overflow:
        # Only edit the adjacent rows. The retained Khmer glyphs should
        # reclaim space immediately once the backgrounds are removed.
        os.write(1, ("\033[2J\033[5;1H  ខ្ញុំ ស្ត្រី ក្នុង ប្អូន ខ្ញុំ").encode())
        for name in EDITS:
            if name != "clear":
                paint = "\033[44m" if name == "blocked" else "\033[0m"
                os.write(1, (paint + "\033[4;1H\033[2K\033[6;1H\033[2K\033[0m\033[10;1H").encode())
            time.sleep(.25)
            visual.checkpoint(path, name)


def check(out, *, balanced=False, overflow=False):
    control = visual.pixels(out / "stock-ascii.png")
    results = {}
    for mode in ("stock", "disabled", "shared"):
        for case in CASES:
            name = f"{mode}-{case}"
            result = visual.pixels(out / (name + ".png"))
            if result[0] != control[0] or (case in ("ascii", "return") and result != control):
                raise ValueError(f"stock grid or ASCII changed at {name}")
            results[name] = result
    if results["stock-mixed"] != results["disabled-mixed"] or results["stock-mixed"] == results["shared-mixed"]:
        raise ValueError("unexpected disabled image or missing Khmer rendering")
    with Image.open(out / "shared-mixed.png") as image:
        gray = image.convert("L")
    w, h = gray.width // WIDTH, gray.height // 40
    if balanced and (w, h) != (18, 48):
        raise ValueError(f"unexpected Balanced grid at 15 pt and 2x: {w}x{h}")
    for row in range(40):
        band = gray.crop((0, row*h, gray.width, (row+1)*h))
        scan = band.point(lambda x: 255 if x > 100 else 0).getprojection()[1]
        if not any(scan) or (not overflow and (scan[0] or scan[-1])):
            raise ValueError(f"bad row clearance at {row}")
    for col in range(2, 23, 2):
        def tile(row):
            return gray.crop((w*col, h*row, w*(col+1), h*(row+1)))
        if tile(3).getextrema()[1] < 100 or tile(2).tobytes() != tile(3).tobytes():
            raise ValueError(f"separator changed at {col}")
    for row, col in [(0, 6), (2, 9), (4, 16), (4, 17), (4, 18), (4, 23), (5, 2)]:
        strokes = ["".join("#" if gray.getpixel((w*col+x, h*row+y)) > 100 else " " for x in range(w)) for y in range(h)]
        if not any(len(s.split()) == 3 for s in strokes):
            raise ValueError(f"missing digit strokes at {row}, {col}")
    with Image.open(out / "shared-review.png") as image:
        review_rgb = image.convert("RGB")
        review = review_rgb.convert("L")
    bases = []
    base_pixels = set()
    for row in range(len(review_rows())):
        if row == 7:
            continue
        band = review.crop((0, row*h, review.width, (row+1)*h))
        scan = band.point(lambda x: 255 if x > 100 else 0).getprojection()[1]
        if not any(scan) or (not overflow and (scan[0] or scan[-1])):
            raise ValueError(f"review row clearance at {row}")
        if row >= 8:
            # Compare the first glyph across different stacks on its right.
            tile = band.crop((2*w, 0, 3*w, h))
            ink = tile.point(lambda x: 255 if x > 100 else 0).getbbox()
            if ink is None:
                raise ValueError(f"missing base at {row}")
            bases.append((ink[1], ink[3]))
            base_pixels.add(review_rgb.crop((2*w, row*h, 3*w, (row+1)*h)).tobytes())
    if len(set(bases)) != 1:
        raise ValueError(f"base height or baseline changed: {bases}")
    if len(base_pixels) != 1:
        raise ValueError("base pixels changed with adjacent Khmer stack")
    if balanced and not 15 <= bases[0][1] - bases[0][0] <= 16:
        raise ValueError(f"unexpected Balanced glyph height: {bases[0]}")
    if overflow:
        if (w, h) != (18, 40) or bases[0][1] - bases[0][0] != 15:
            raise ValueError("expected Balanced base height at stock spacing")
        if visual.pixels(out / "shared-clear.png") != visual.pixels(out / "shared-released.png"):
            raise ValueError("retained glyphs failed to recover")
        for name in ("clear", "blocked"):
            with Image.open(out / f"shared-{name}.png") as image:
                mask = image.convert("RGB").getchannel("R").point(lambda x: 255 if x > 160 else 0)
            box = mask.getbbox()
            if not box or not 4*h-4 <= box[1] < box[3] <= 5*h+4:
                raise ValueError((name, box))
            if (box[1] < 4*h or box[3] > 5*h) != (name == "clear"):
                raise ValueError(f"wrong overflow decision for {name}: {box}")
            results[name] = box
    results["base_vertical_bounds"] = bases
    (out / "grid.json").write_text(json.dumps(results, indent=2) + "\n")
    print("15 pt cell pixels", w, h)


def run(root, out, *, balanced=False, overflow=False):
    out.mkdir()
    helper = out / "window"
    subprocess.run(["swiftc", Path(__file__).with_name("window.swift"), "-o", helper], check=True)
    for mode in ("stock", "disabled", "shared"):
        app = root / ("dyn-stock" if mode == "stock" else "dyn-full") / "macos/build/ReleaseLocal/Ghostty.app/Contents/MacOS/ghostty"
        measure.check_presentation(str(app), True)
        path = out / (mode + ".json")
        args = [str(app), "--config-default-files=false", "--shell-integration=none",
                "--window-save-state=never", "--quit-after-last-window-closed=true",
                "--window-decoration=none", "--resize-overlay=never", "--window-padding-x=0",
                "--window-padding-y=0", "--font-size=15", f"--window-width={WIDTH}", "--window-height=40",
                "-e", "/usr/bin/python3", str(Path(__file__).resolve()), "fixture", str(path)]
        edits = overflow and mode == "shared"
        if edits:
            args.append("--overflow")
        if balanced:
            args.insert(2, "--config-file=" + str(Path(__file__).resolve().parent / "playground/balanced.conf"))
        env = {k: v for k, v in os.environ.items() if not k.startswith("KHMER_")}
        if mode == "shared":
            env.update(KHMER_POC="1", KHMER_AUTO_ROWS="1", KHMER_NATURAL="1")
        with path.with_suffix(".log").open("wb") as log:
            visual.run_window(args, env, log, helper, mode, path, "grid", mode,
                              background=True, cases=CASES + EDITS if edits else CASES, width=WIDTH)
    check(out, balanced=balanced, overflow=overflow)


if __name__ == "__main__":
    if sys.argv[1] == "fixture":
        fixture(Path(sys.argv[2]), "--overflow" in sys.argv[3:])
    else:
        run(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), balanced="--balanced" in sys.argv[3:], overflow="--overflow" in sys.argv[3:])
