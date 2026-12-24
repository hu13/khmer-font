"""Interleave matched ASCII or Balanced mixed scroll bursts in three background-only windows."""
from concurrent.futures import ThreadPoolExecutor
import itertools
import json
from pathlib import Path
import subprocess
import sys
import time

import dynamic
import measure
import visual

MODES = ("stock", "disabled", "shared")
ORDER = tuple(itertools.permutations(MODES)) * 2
COUNT = 64


def wait_for(path, futures=()):
    deadline = time.monotonic() + 25
    while not path.exists():
        for future in futures:
            if future.done():
                future.result()
                raise RuntimeError("fixture exited before final capture")
        if (path.parent / "abort").exists() or time.monotonic() > deadline:
            raise TimeoutError(path)
        time.sleep(.02)


def fixture(path):
    size = dynamic.configure(path)
    profile = path.parent.parent / "balanced-mixed"
    body = dynamic.payload(size.columns, "mixed" if profile.exists() else "ascii")
    lines = [b"A" + body, b"B" + body]
    dynamic.write(b"\033[?25l\033[2J\033[H" + b"\r\n".join(lines * 20))
    time.sleep(.2)
    visual.checkpoint(path, "initial")
    path.with_suffix(".waiting").touch()
    bursts = []
    for i in range(len(ORDER)):
        wait_for(path.with_suffix(f".{i}.start"))
        stamps = []
        for n in range(COUNT):
            stamps.append(dynamic.write(b"\r\n" + lines[n % 2]))
            time.sleep(.020)
        stamps.append(time.clock_gettime_ns(4))
        bursts.append(stamps)
        path.with_suffix(f".{i}.done").touch()
    path.with_suffix(".spans").write_text(json.dumps(bursts))
    wait_for(path.parent / "finished")
    visual.checkpoint(path, "final")
    time.sleep(.25)


def run(root, out, match_height, *, balanced_mixed=False):
    if balanced_mixed and match_height:
        raise ValueError("Balanced uses its own common height")
    out.mkdir()
    if balanced_mixed:
        (out / "balanced-mixed").touch()
    (out / "height.json").write_text(json.dumps(match_height))
    exe = "macos/build/ReleaseLocal/Ghostty.app/Contents/MacOS/ghostty"
    stock, full = [str(root / ("dyn-" + host) / exe) for host in ("stock", "full")]
    for app in (stock, full):
        measure.check_presentation(app, True)
        if b"M6_DYNAMIC" not in Path(app).read_bytes():
            raise ValueError("missing dynamic probe")
    subprocess.run(["swiftc", Path(__file__).with_name("window.swift"), "-o", out / "window"], check=True)
    for width in (80, 160):
        folder = out / str(width)
        folder.mkdir()
        (folder / "window").symlink_to(out / "window")
        with ThreadPoolExecutor(3) as pool:
            futures = [
                pool.submit(measure.launch, stock if mode == "stock" else full, mode,
                            "scroll", folder, background=True, match_height=match_height, balanced=balanced_mixed,
                            dynamic=(width, len(ORDER), ("initial", "final")))
                for mode in MODES
            ]
            try:
                for mode in MODES:
                    wait_for(folder / f"{mode}-scroll.waiting", futures)
                for i, order in enumerate(ORDER):
                    for mode in order:
                        (folder / f"{mode}-scroll.{i}.start").touch()
                        wait_for(folder / f"{mode}-scroll.{i}.done", futures)
                    print(width, i + 1, order, flush=True)
                (folder / "finished").touch()
                for mode, future in zip(MODES, futures):
                    logs, size = future.result()
                    if size != [width, 40] or logs.count("M2E_GRID") != int(mode == "shared"):
                        raise ValueError((mode, size))
                    initial = visual.pixels(folder / f"{mode}-initial.png")
                    if balanced_mixed:
                        dynamic.check_balanced_frame(initial[0], width)
                    if initial != visual.pixels(folder / f"{mode}-final.png"):
                        raise ValueError(f"changed pixels in {mode}")
            except BaseException:
                (folder / "abort").touch()
                raise


if __name__ == "__main__":
    if sys.argv[1] == "fixture":
        fixture(Path(sys.argv[3]))
    else:
        if sys.argv[3:] not in ([], ["--match-height"], ["--balanced-mixed"]):
            raise SystemExit("expected --match-height or --balanced-mixed")
        run(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), "--match-height" in sys.argv[3:],
            balanced_mixed="--balanced-mixed" in sys.argv[3:])
