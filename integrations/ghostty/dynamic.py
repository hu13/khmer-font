"""Background redraw diagnostics. Never publish an M6 acceptance report."""
import json
import os
from pathlib import Path
import subprocess
import sys
import termios
import time

import measure
import visual

TEXT = ("ascii", "mixed", "dense")
OPS = ("scroll", "edit", "unchanged")
CASES = [f"{text}-{stage}" for text in TEXT for stage in ("initial", *OPS)]
COUNT = 24


def payload(width, text):
    word, cells = {"ascii": ("abcdef", 6), "mixed": ("abc" + measure.WORD, 9),
                   "dense": (measure.WORD, 6)}[text]
    return ("  " + word * ((width - 5) // cells)).encode()


def write(data):
    # Darwin CLOCK_MONOTONIC_RAW, shared with the renderer probe.
    t = time.clock_gettime_ns(4)
    os.write(1, b"\033[?2026h" + data + b"\033[?2026l")
    return t


def configure(path):
    attrs = termios.tcgetattr(0)
    attrs[3] &= ~(termios.ECHO | termios.ICANON)
    termios.tcsetattr(0, termios.TCSAFLUSH, attrs)
    time.sleep(.65)
    size = os.get_terminal_size()
    path.write_text(json.dumps(list(size)))
    return size


def gate(path, stage):
    """Wait outside the measured interval for the other two hosts."""
    if os.environ.get("M6_INTERLEAVE") != "1":
        return
    signal = path.with_suffix("." + stage)
    signal.touch()
    deadline = time.monotonic() + 35
    while signal.exists():
        if (path.parent / "abort").exists() or time.monotonic() > deadline:
            raise TimeoutError(signal)
        time.sleep(.01)


def fixture(path):
    size = configure(path)
    spans = {}
    for text in TEXT:
        body = payload(size.columns, text)
        lines = [b"A" + body, b"B" + body]
        initial = write(b"\033[?25l\033[2J\033[H" + b"\r\n".join(lines * 20))
        time.sleep(.15)
        spans[text] = dict(initial=[initial, time.clock_gettime_ns(4)])
        visual.checkpoint(path, text + "-initial")
        for op in OPS:
            times = []
            for trial in range(int(os.environ["M6_TRIALS"])):
                gate(path, f"{text}-{op}-{trial}")
                stamps = []
                for i in range(COUNT):
                    line = lines[i % 2]
                    if op == "scroll":
                        data = b"\r\n" + line
                    elif op == "edit":
                        data = b"\r" + line[:1]
                    else:
                        data = b"\033[0m"
                    stamps.append(write(data))
                    time.sleep(.020)
                stamps.append(time.clock_gettime_ns(4))
                times.append(stamps)
            gate(path, f"{text}-{op}-done")
            spans[text][op] = times
            visual.checkpoint(path, text + "-" + op)
    path.with_suffix(".spans").write_text(json.dumps(spans))
    time.sleep(.25)


def check_balanced_frame(size, width):
    # Pinned macOS 8 pt, 2x fixture. A missing config yields 840 px instead.
    if tuple(size) != (width * 10, 1000):
        raise ValueError(f"unexpected Balanced frame dimensions {size}")


def run(root, out, trials, *, balanced=False):
    if trials < 1:
        raise ValueError("expected at least one trial")
    out.mkdir()
    exe = "macos/build/ReleaseLocal/Ghostty.app/Contents/MacOS/ghostty"
    stock, full = [str(root / ("dyn-" + mode) / exe) for mode in ("stock", "full")]
    for app in (stock, full):
        measure.check_presentation(app, True)
        if b"M6_DYNAMIC" not in Path(app).read_bytes():
            raise ValueError("missing dynamic probe")
    subprocess.run(["swiftc", Path(__file__).with_name("window.swift"), "-o", out / "window"], check=True)
    modes = [("stock", stock), ("disabled", full), ("shared", full)]
    for width in (80, 160):
        folder = out / str(width)
        folder.mkdir()
        (folder / "window").symlink_to(out / "window")
        for mode, app in modes:
            logs, size = measure.launch(app, mode, "dynamic", folder, background=True,
                                        dynamic=(width, trials, CASES), balanced=balanced)
            if size != [width, 40] or logs.count("M2E_GRID") != int(mode == "shared"):
                raise ValueError((mode, size))
            for text in TEXT:
                ref = visual.pixels(folder / f"{mode}-{text}-initial.png")
                if balanced:
                    check_balanced_frame(ref[0], width)
                for op in OPS:
                    if visual.pixels(folder / f"{mode}-{text}-{op}.png") != ref:
                        raise ValueError((mode, width, text, op, "changed pixels"))
            print(width, mode, "matched", flush=True)
        modes.reverse()


if __name__ == "__main__":
    if sys.argv[1] == "fixture":
        fixture(Path(sys.argv[3]))
    else:
        run(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), int(sys.argv[3]), balanced="--balanced" in sys.argv[4:])
