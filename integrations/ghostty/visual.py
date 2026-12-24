"""Window-only benchmark captures and fail-closed rendering checks."""
from contextlib import nullcontext
import hashlib
import html
import json
import os
from pathlib import Path
import subprocess
import time

from PIL import Image

WORKLOADS = ("ascii", "mixed", "dense", "occupied")


def checkpoint(dimensions, name):
    # The fixture owns the PTY. Hold the final frame until the parent has
    # captured it. Never run screencapture during the timed update loop.
    ready = dimensions.with_suffix("." + name + ".ready")
    ready.touch()
    for _ in range(1500):
        if not ready.exists():
            return
        time.sleep(.02)
    raise TimeoutError(name)


def pixels(path):
    with Image.open(path) as im:
        rgb = im.convert("RGB")
        if rgb.width < 400 or rgb.height < 150 or rgb.convert("L").getextrema()[1] < 100:
            raise ValueError(f"Empty or undersized capture: {path}")
        return rgb.size, hashlib.sha256(rgb.tobytes()).hexdigest()


def check_grid(path, case):
    if case == "selection":
        return
    # The 120-column fixture fills 40 rows. Allow one cell for a stock
    # glyph overhang, but reject stale content left by a longer workload.
    end = {"ascii": 117, "mixed": 102, "dense": 117, "occupied": 115}[case]
    with Image.open(path) as im:
        gray = im.convert("L")
    width, dx = divmod(gray.width, 120)
    height, dy = divmod(gray.height, 40)
    if dx or dy:
        raise ValueError("Unexpected 120 × 40 grid dimensions")
    if gray.crop(((end + 1) * width, 0, gray.width, gray.height)).getextrema()[1] > 100:
        raise ValueError("Unexpected ink beyond the workload")
    if path.name.startswith("shared-"):
        projection = gray.point(lambda x: 255 if x > 100 else 0).getprojection()[1]
        if any(projection[y - 1] and projection[y] for y in range(height, gray.height, height)):
            raise ValueError("No clear scanline at a shared row boundary")
    for row in range(40):
        band = gray.crop((width * 3, row * height, (end - 1) * width, (row + 1) * height))
        if band.getextrema()[1] < 100:
            raise ValueError(f"Empty workload row {row + 1}")


def capture(helper, pid, path, background=False, width=120):
    previous = None
    for _ in range(12):
        time.sleep(.2)
        cmd = [helper, str(pid)] + (["--background"] if background else [])
        wid = subprocess.check_output(cmd, text=True).strip()
        if not wid.isdigit() or int(wid) == 0:
            continue
        shot = subprocess.run(["screencapture", "-x", "-o", "-l", wid, path])
        if shot.returncode:
            previous = None
            continue
        try:
            current = pixels(path)
        except (OSError, ValueError):
            # macOS may briefly return a scaled thumbnail during a transition.
            previous = None
            continue
        if not path.name.endswith("-selection.png") and (current[0][0] % width or current[0][1] % 40):
            previous = None
            continue
        if current == previous:
            return
        previous = current
    raise RuntimeError(f"Unstable frame: {path}")


def run_window(args, env, log, helper, title, dimensions, case, mode, *, background=False, cases=None, width=120):
    cases = cases or (WORKLOADS if case == "redraw" else (case,))
    with subprocess.Popen(args, env=env, stdout=log, stderr=log) as app:
        try:
            label = nullcontext() if background else subprocess.Popen(
                [helper, str(app.pid), title], stdout=subprocess.DEVNULL)
            with label as badge:
                try:
                    for name in cases:
                        ready = dimensions.with_suffix("." + name + ".ready")
                        deadline = time.monotonic() + (120 if case in ("dynamic", "scroll") else 25)
                        while not ready.exists():
                            if app.poll() is not None or (badge and badge.poll() is not None) or time.monotonic() > deadline:
                                raise RuntimeError(f"Window closed or timed out before {name}, see {log.name}")
                            time.sleep(.05)
                        capture(helper, app.pid, dimensions.parent / f"{mode}-{name}.png", background, width)
                        ready.unlink()
                    if app.wait(timeout=10):
                        raise RuntimeError(log.name)
                finally:
                    if badge and badge.poll() is None:
                        badge.terminate()
        finally:
            if app.poll() is None:
                app.kill()


def validate(out, modes, redraw, trials=5):
    # Only publish report.json after every expected image matches a
    # separately reviewed reference. Never bootstrap goldens from a run.
    approved = os.environ.get("KHMER_APPROVED_IMAGES")
    root = Path(approved).resolve() if approved else None
    if root and (root == out.resolve() or out.resolve() in root.parents):
        raise ValueError("Use a separate reviewed reference directory")
    cases = WORKLOADS if redraw else ("selection", *WORKLOADS)
    issues = []
    records = {}
    page = ["""<!doctype html><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Ghostty visual review</title>
<style>
body{background:#11161e;color:#edf3fa;font:16px system-ui;margin:3vw}
main{display:flex;gap:2vw}article{flex:1;min-width:0}img{width:100%;cursor:zoom-in}
h1{letter-spacing:-.04em}h2{font-size:18px;border-top:1px solid #384153;padding-top:1.5em;margin-top:2em}
h3{color:#94dad0;margin-bottom:.4em}p{color:#bdc7d4;font-size:14px}
.warn{color:#ffcc80}strong{display:block;padding:1em;background:#212a39}
@media(max-width:760px){main{display:block}}
</style>
<h1>Ghostty visual review</h1>
<p>Open any capture at native size to check Khmer marks, spacing and bar alignment.</p>"""]
    for trial in range(trials if redraw else 1):
        folder = out / str(trial) if redraw else out
        for name in cases:
            points = 18 if name == "selection" else 8
            page.append(f'<h2>Run {trial+1} · {name} · {points} pt</h2><main>')
            for mode, _ in sorted(modes, key=lambda item: item[0] != "stock"):
                path = folder / f"{mode}-{name}.png"
                rel = path.relative_to(out).as_posix()
                before = len(issues)
                actual = pixels(path)
                records[rel] = actual
                try:
                    check_grid(path, name)
                except ValueError as exc:
                    issues.append(f"{rel} {exc}")
                if not root or not (root / path.name).is_file():
                    issues.append(f"{rel} needs a reviewed reference")
                elif pixels(root / path.name) != actual:
                    issues.append(f"{rel} differs from reference")
                status = " · ".join(issue[len(rel)+1:] for issue in issues[before:])
                css = "warn" if status else ""
                page.append(f'<article><h3>{html.escape(mode.title())} Ghostty</h3>'
                            f'<p class="{css}">{actual[0][0]} × {actual[0][1]} px · '
                            f'{html.escape(status or "Matched reviewed reference")}</p>'
                            f'<a href="{rel}"><img alt="{rel}" src="{rel}"></a></article>')
            page.append('</main>')
    summary = "Performance results withheld" if issues else "All visual checks passed"
    page.insert(1, f"<strong>{summary} · {len(records)} captures</strong>")
    (out / 'review.html').write_text('\n'.join(page))
    (out / 'visual.json').write_text(json.dumps(dict(images=records, issues=issues), indent=2))
    if issues:
        raise SystemExit(f"Performance results withheld. {len(issues)} visual checks pending or failed. See {out}/review.html and visual.json")
    (out / "timings.pending.json").rename(out / "report.json")
    print("All captures matched reviewed references.", out / "report.json")
