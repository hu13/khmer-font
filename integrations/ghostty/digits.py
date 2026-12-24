"""Capture the 15 pt, 2x Khmer numeral regression in a background test build."""
import os
from pathlib import Path
import subprocess
import sys
import time

from PIL import Image
import measure
import visual

ROWS = (
    "  ២ + ៣ = ៥     ១០ − ៤ = ៦",
    "  2 + 3 = 5     10 − 4 = 6",
    "  |០|១|២|៣|៤|៥|៦|៧|៨|៩|",
    "  | | | | | | | | | | |",
    "  ០១២៣៤៥៦៧៨៩    ៣៣៣   |៣|",
    "  ៣ × ៤ = ១២     ៨ ÷ ២ = ៤",
    "  Aក្រB   សួស្តី ពិភពលោក!",
)


def check(path):
    with Image.open(path) as im:
        frame = im.convert("RGB")
    if frame.size != (720, 520):
        raise ValueError(frame.size)

    def cell(row, col):
        return frame.crop((18 * col, 65 * row, 18 * (col + 1), 65 * (row + 1)))

    for col in range(2, 23, 2):
        bar = cell(3, col)
        if bar.getextrema()[0][1] < 100 or cell(2, col).tobytes() != bar.tobytes():
            raise ValueError(f"bar missing or overwritten at {col}")
    for row, col in [(0, 6), (2, 9), (4, 16), (4, 17), (4, 18), (4, 23), (5, 2)]:
        # A scan across the middle of Khmer MN three must cross three stems.
        tile = cell(row, col)
        mask = "".join("#" if tile.getpixel((x, 22))[0] > 100 else " "
                       for x in range(18))
        if len(mask.split()) != 3 or (row == 4 and col < 19 and mask[-1] == "#"):
            raise ValueError(f"clipped or joined three at {row},{col} [{mask}]")


def capture(app, out):
    measure.check_presentation(str(app), True)
    out.mkdir()
    helper = out / "window"
    subprocess.run(["swiftc", Path(__file__).with_name("window.swift"), "-o", helper], check=True)
    args = [str(app), "--config-default-files=false", "--shell-integration=none",
            "--window-save-state=never", "--quit-after-last-window-closed=true",
            "--window-decoration=none", "--resize-overlay=never", "--window-padding-x=0",
            "--window-padding-y=0", "--font-size=15", "--window-width=40", "--window-height=8",
            "-e", "/usr/bin/python3", str(Path(__file__).resolve()), "fixture", str(out)]
    env = {k: v for k, v in os.environ.items() if not k.startswith("KHMER_")}
    env.update(KHMER_POC="1", KHMER_AUTO_ROWS="1", KHMER_NATURAL="1")
    with (out / "app.log").open("wb") as log:
        visual.run_window(args, env, log, helper, "digits", out / "screen.json",
                          "digits", "shared", background=True, width=40)
    check(out / "shared-digits.png")


if __name__ == "__main__":
    target, output = sys.argv[1:]
    out = Path(output).resolve()
    if target == "fixture":
        time.sleep(.65)
        if tuple(os.get_terminal_size()) != (40, 8):
            raise ValueError(os.get_terminal_size())
        os.write(1, ("\033[?25l\033[2J\033[H" + "\r\n".join(ROWS)).encode())
        time.sleep(.25)
        visual.checkpoint(out / "screen.json", "digits")
    elif target == "check":
        check(out)
    else:
        capture(Path(target).resolve(), out)
