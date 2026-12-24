"""Background-only cache invalidation checks in disposable M6 hosts."""
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import time

import dynamic
import measure
import visual
from balanced_review import apps, helper

BASE = "font-size = 8\nadjust-cell-height = 20%\n"
CHANGES = {
    "text": BASE,
    "style": BASE,
    "font": BASE + "font-codepoint-map = U+1780-U+17FF=Khmer Sangam MN\n",
    "scale": BASE.replace("size = 8", "size = 11"),
    "grid": BASE.replace("20%", "40%"),
}
STAGES = ["initial"] + [s for name in CHANGES for s in (name, name + "-back")]


def fixture(folder):
    dynamic.configure(folder / "size.json")
    stamps = {}
    for stage in STAGES:
        ready = folder / (stage + ".start")
        deadline = time.monotonic() + 30
        while not ready.exists():
            if time.monotonic() > deadline:
                raise TimeoutError(stage)
            time.sleep(.02)
        text = "កម្ពុជា" if stage == "text" else measure.WORD
        style = "\033[1;33m" if stage == "style" else "\033[0m"
        body = (style + "A  " + text * 5 + "  |\033[0m").encode()
        times = []
        for _ in range(2):
            times.append(dynamic.write(b"\033[?25l\033[2J\033[H" + body))
            time.sleep(.18)
        stamps[stage] = [*times, time.clock_gettime_ns(4), *os.get_terminal_size()]
        visual.checkpoint(folder / "ready.json", stage)
    (folder / "spans.json").write_text(json.dumps(stamps))


def capture(app, mode, folder):
    measure.check_presentation(app, True)
    folder.mkdir()
    conf = folder / "fixture.conf"
    conf.write_text(BASE)
    env = {k: v for k, v in os.environ.items() if not k.startswith("KHMER_")}
    if mode == "shared":
        env.update(KHMER_POC="1", KHMER_NATURAL="1", KHMER_AUTO_ROWS="1")
    args = [app, "--config-default-files=false", "--config-file=" + str(conf),
            "--window-save-state=never", "--shell-integration=none", "--window-decoration=none",
            "--window-vsync=false", "--resize-overlay=never", "--quit-after-last-window-closed=true",
            "--window-padding-x=0", "--window-padding-y=0", "--window-width=80", "--window-height=40",
            "-e", "/usr/bin/python3", Path(__file__).resolve(), "fixture", folder]
    log = folder / "probe.log"
    images = {}
    reloads = {}
    with log.open("wb") as stream, subprocess.Popen(args, env=env, stdout=stream, stderr=stream) as proc:
        try:
            current = BASE
            for stage in STAGES:
                config = CHANGES.get(stage, BASE)
                if current != config:
                    conf.write_text(config)
                    reloads[stage] = time.clock_gettime_ns(4)
                    proc.send_signal(signal.SIGUSR2)
                    time.sleep(.9)
                    current = config
                (folder / (stage + ".start")).touch()
                ready = folder / ("ready." + stage + ".ready")
                deadline = time.monotonic() + 20
                while not ready.exists():
                    if proc.poll() is not None or time.monotonic() > deadline:
                        raise RuntimeError(stage)
                    time.sleep(.04)
                path = folder / (stage + "-selection.png")
                # Grid dimensions vary on reload. Use the variable-size capture path.
                visual.capture(folder.parent / "window", proc.pid, path, True)
                images[stage] = visual.pixels(path)
                ready.unlink()
            if proc.wait(timeout=10):
                raise RuntimeError(mode)
        finally:
            if proc.poll() is None:
                proc.kill()
    logs = log.read_text(errors="replace")
    if "M2E_BACKGROUND_V2" not in logs:
        raise ValueError("wrong fixture")
    frames = [list(map(int, line.split())) for line in re.findall(r"M6_DYNAMIC ([0-9 ]+)", logs)]
    data = {}
    for stage, (a, b, c, cols, rows) in json.loads((folder / "spans.json").read_text()).items():
        # The row-marker probe is limited to widths 80/120/160. A font
        # resize may change that width. Cache hits and misses are unfiltered.
        data[stage] = dict(pixels=images[stage], size=[cols, rows],
                           reload=[f[1:] for f in frames if reloads.get(stage, a) <= f[0] < a
                                   and (f[6] or f[7])],
                           first=[f[1:] for f in frames if a <= f[0] < b and (f[6] or f[7])],
                           repeat=[f[1:] for f in frames if b <= f[0] < c and (f[6] or f[7])])
    return data


def validate(data):
    for mode, stages in data.items():
        baseline = stages["initial"]["pixels"]
        for stage in STAGES:
            sample = stages[stage]
            if (sample["pixels"] == baseline) != (stage not in CHANGES):
                raise ValueError((mode, stage, "unexpected image"))
            if not sample["first"] or not sample["repeat"]:
                raise ValueError((mode, stage, "missing draw"))
            if any(f[4] or any(f[6:]) or not f[5] for f in sample["repeat"]):
                raise ValueError((mode, stage, "missing warm hits or repeated work"))
            cold = sample["reload"] + sample["first"]
            if stage in CHANGES or stage == "initial":
                if not any(f[6] for f in cold):
                    raise ValueError((mode, stage, "no fresh shaping"))
                if mode == "shared" and not any(f[8] for f in cold):
                    raise ValueError((mode, stage, "no placement"))
            if mode != "shared" and any(any(f[7:]) for f in cold):
                raise ValueError("unexpected layout")


if __name__ == "__main__":
    if sys.argv[1] == "fixture":
        fixture(Path(sys.argv[2]))
    else:
        root, out = map(lambda p: Path(p).resolve(), sys.argv[1:])
        helper(out)
        data = {}
        for mode, app in apps(root).items():
            data[mode] = capture(app, mode, out / mode)
            (out / "cache.json").write_text(json.dumps(data, indent=2) + "\n")
            print(mode, flush=True)
        validate(data)
