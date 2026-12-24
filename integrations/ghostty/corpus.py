"""Compare stock Ghostty and the shared engine on the pinned KTE corpus (macOS)."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import termios


PAGES = ((1, 12), (13, 16), (17, 25), (26, 34))
SHA256 = "9b1c7a810d4c38f8d5345fe5748ddd9b9c935c73252bb9aefe2f89a37e737977"


def show(source, prefix):
    # The fixture owns a short-lived PTY. Never echo incidental keystrokes
    # into a screenshot or read the user's input.
    attrs = termios.tcgetattr(0)
    attrs[3] &= ~(termios.ICANON | termios.ECHO | termios.ECHONL)
    termios.tcsetattr(0, termios.TCSAFLUSH, attrs)
    data = source.read_bytes()
    if hashlib.sha256(data).hexdigest() != SHA256:
        raise ValueError("Expected the pinned KTE corpus")
    rows = json.loads(data)
    time.sleep(0.5)
    style = os.environ.get("KTE_LIVE_STYLE", "regular")
    codes = {"regular": "0", "bold": "1", "italic": "3", "bold-italic": "1;3"}
    def styled(text):
        if style == "mixed":
            return " ".join(f"\033[{list(codes.values())[i % 4]}m{word}"
                            for i, word in enumerate(text.split(" ")))
        return f"\033[{codes[style]}m{text}"

    interaction = os.environ.get("KTE_INTERACTION") == "1"
    for page, (start, end) in enumerate(PAGES):
        text = "\033[?25l\033[2J\033[H" + "\r\n".join(
            "\033[36m%02d  \033[0m" % n + styled(rows[n - 1]["text"]) + "\033[0m"
            for n in range(start, end + 1)
        )
        if os.environ.get("KTE_MATRIX") == "1":
            style = tuple(codes)[page]
            lines = [f"{n:02d}  " + styled(rows[n - 1]["text"]) + "\033[0m" for n in (1, 6, 14)]
            text = "\033[?25l\033[2J\033[H" + "\r\n".join(lines) + "\r\nក្រ\033[9;35H"
        if interaction:
            word = rows[5]["text"]
            # Keep the glyphs identical. Park the hidden cursor on another
            # row, far right of a padded word, far right of a bare word,
            # and finally back on the original row.
            sample = styled(word) + "\033[0m"
            lines = ["06  " + sample, sample, " " + sample, "X " + sample,
                     "\033[36m" + word + "\033[0m", sample + "|", "ក្រ"]
            text = "\033[?25l\033[2J\033[H" + "\r\n".join(lines)
            # Move only the cursor after the first frame so we exercise
            # row invalidation and cached shaping without repainting text.
            if page:
                text = ""
            text += f"\033[{(9, 1, 2, 9)[page]};35H"
        if os.environ.get("KTE_EDITS") == "1":
            # Converge on the same pixels by four different input histories.
            # Pause between writes to force a render of the partial cluster.
            reset = "\033[?25l\033[2J\033[H"
            sample = "Aក្រB| " + rows[5]["text"]
            if page == 0:
                text = reset + sample
            elif page == 1:
                for part in (reset + "Aក", "្"):
                    os.write(1, part.encode())
                    time.sleep(.12)
                text = sample[3:]
            elif page == 2:
                os.write(1, (reset + sample.replace("ក", "ខ", 1)).encode())
                time.sleep(.12)
                text = "\033[1;2Hក្រ"
            else:
                os.write(1, (reset + "\033[2;1H" + sample).encode())
                time.sleep(.12)
                text = "\033[1S"
            text += "\033[9;35H"
        if os.environ.get("KTE_INK") == "1":
            # A real space before a distant sentinel keeps the word in the
            # occupied-neighbour fallback. Compare its painted ink with a bar.
            word = rows[5]["text"]
            bar = ("|", "\033[36m|\033[0m", "\033[1m|\033[0m", "\033[3m|\033[0m")[page]
            lines = [word + bar, word + "  X", "      " + bar, word, "ក្រ"]
            text = "\033[?25l\033[2J\033[H" + "\r\n".join(lines) + "\033[9;35H"
        if os.environ.get("KTE_NEIGHBOURS") == "1":
            from neighbours import draw
            draw(rows, page, prefix)
        else:
            os.write(1, text.encode())
        ready = Path(f"{prefix}{page}.ready")
        ready.touch()
        for _ in range(700):
            if not ready.exists():
                break
            time.sleep(0.05)
        else:
            raise TimeoutError("No capture acknowledgement")


def comparison(out, natural=False, extra_height=0, auto=False):
    """Bundle the original screenshots so the demo also works offline."""
    import base64

    candidate = "Ghostty + natural advances" if natural else "Ghostty + Go fitting"
    spacing = f"+{extra_height}% cell height" if extra_height else "Default spacing"
    if auto:
        candidate = "Ghostty + shared engine"
        spacing = "Stock rows vs automatic Khmer rows"
    sections = []
    titles = ("Words and numbers", "Sentences and wrapping", "Stacks and marks", "Mixed scripts")
    for i, (start, end) in enumerate(PAGES):
        figures = []
        for mode, label in (("baseline", "Stock Ghostty"), ("embedded", candidate)):
            data = (out / f"{mode}{i}.png").read_bytes()
            encoded = base64.b64encode(data).decode("ascii")
            figures.append(f'<figure><figcaption>{label}</figcaption>'
                           f'<img alt="{label}, samples {start} to {end}" '
                           f'src="data:image/png;base64,{encoded}"></figure>')
        sections.append(f'<section><h2>{start:02}–{end} &nbsp; {titles[i]}</h2>'
                        f'<div>{"".join(figures)}</div></section>')
    (out / "comparison.html").write_text("""<!doctype html>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Khmer in Ghostty · Native rendering comparison</title>
<style>
body{margin:3vw auto;width:94vw;max-width:1900px;background:#11151c;color:#f2f6fc;font:16px system-ui}
p,figcaption{color:#b6c1d2}h1{font-size:clamp(24px,3vw,40px);margin-bottom:0}
h2{font-size:18px;margin:32px 0 12px}div{display:grid;grid-template-columns:1fr 1fr;gap:1.5vw}
figure{margin:0;min-width:0}img{width:100%;margin-top:10px;cursor:zoom-in}
figure+figure figcaption{color:#8ddac6}dialog{background:#1c212b;color:white;border:none;border-radius:12px}
dialog img{display:block;width:auto;max-width:90vw;max-height:78vh;cursor:pointer}
dialog::backdrop{background:#000c}button{background:#c7eee4;color:#132127;border:0;padding:8px 16px;border-radius:6px;cursor:pointer}
</style><h1>Khmer in Ghostty</h1>
<p>34 KTE samples · CoreText / Metal · 56 × 14 cells · 18 pt · """ + spacing + """</p>
<p>Select a capture to enlarge it. Click the enlarged image to switch between the two builds.</p>
""" + "".join(sections) + """
<dialog><button>Close</button> &nbsp; <span></span><img alt="Enlarged comparison"></dialog>
<script>
const dlg=document.querySelector('dialog'), zoom=dlg.querySelector('img');
let current;
function show(im){
  current=im;
  zoom.src=im.src;
  dlg.querySelector('span').textContent=im.alt;
}
for(const im of document.querySelectorAll('figure img')){
  im.onclick=()=>{show(im);dlg.showModal()};
}
zoom.onclick=()=>show([...current.closest('div').querySelectorAll('img')].find(im=>im!==current));
dlg.querySelector('button').onclick=()=>dlg.close();
</script>""", encoding="utf-8")



def capture(base, patched, source, out, natural=False, extra_height=0, *, repeats=0, points=18, style="regular", auto=False, family=None, interaction=False, edits=False, matrix=False, ink=False, borderless=False, neighbours=False, stock_neighbours=False):
    if repeats:
        from PIL import Image, ImageChops
    out.mkdir()
    here = Path(__file__).resolve()
    helper = out / "window"
    subprocess.run(["swiftc", here.with_name("window.swift"), "-o", helper], check=True)
    # Leave room for the window on a 2x display at 32 pt. The longest
    # page has 12 rows and no trailing newline.
    grid_rows = 12 if points == 32 or family == "Khmer Sangam MN" else 14
    dimensions = None
    full = os.environ.get("KHMER_FULL_MATRIX") == "1"
    modes = ("baseline", "off", "mapping", "embedded") if full else ("baseline", "embedded")
    if repeats:
        modes = ["embedded"] * repeats
    if not full:
        natural = True
        auto = not extra_height
    if stock_neighbours:
        modes = ["baseline"] * repeats
    for attempt, mode in enumerate(modes):
        if auto:
            # Stock and automatic Khmer rows have different pixel heights.
            dimensions = None
        label = f"run{attempt}-" if repeats else mode
        print("Testing", mode if full else {"baseline": "stock", "embedded": "shared"}[mode], flush=True)
        env = dict(os.environ, GHOSTTY_LOG="stderr")
        for flag in ("KHMER_POC", "KHMER_POC_FAIL", "KHMER_POC_TRACE", "KHMER_MAPPING_ONLY", "KHMER_NATURAL", "KHMER_AUTO_ROWS"):
            env.pop(flag, None)
        if mode in ("mapping", "embedded"):
            env.update(KHMER_POC="1", KHMER_POC_TRACE="1")
        if mode == "mapping":
            env["KHMER_MAPPING_ONLY"] = "1"
        if natural and mode == "embedded":
            env["KHMER_NATURAL"] = "1"
        env["KTE_LIVE_STYLE"] = style
        env["KTE_NEIGHBOURS"] = "1" if neighbours else "0"
        env["KTE_INK"] = "1" if ink else "0"
        env["KTE_MATRIX"] = "1" if matrix else "0"
        env["KTE_EDITS"] = "1" if edits else "0"
        env["KTE_INTERACTION"] = "1" if interaction else "0"
        if auto and mode == "embedded":
            env["KHMER_AUTO_ROWS"] = "1"
        title = {"baseline": "Stock", "off": "Disabled", "mapping": "Mapping only",
                 "embedded": "Shared" if auto else ("Natural" if natural else "Legacy fit")}[mode]
        title = f"Ghostty · {title} · {points} pt"
        args = [
            base if mode == "baseline" else patched, "--title=" + title,
            "--config-default-files=false", "--window-save-state=never",
            "--shell-integration=none", "--quit-after-last-window-closed=true",
            "--window-width=56", f"--window-height={grid_rows}", f"--font-size={points}",
            "--window-inherit-font-size=false", "--resize-overlay=never",
            *([f"--font-codepoint-map=U+1780-U+17FF={family}"] if family else []),
            *(["--window-padding-x=0", "--window-padding-y=0"] if neighbours or ink else []),
            *(["--window-decoration=none"] if natural or borderless else []),
            *([f"--adjust-cell-height={extra_height}%"] if extra_height else []),
            "-e", "/bin/zsh", "-f", "-c", 'exec /usr/bin/python3 "$@"',
            "fixture", here, "--show", source, out / label,
        ]
        with (out / f"{label}.log").open("w") as log, subprocess.Popen(
            args, env=env, stdout=log, stderr=subprocess.STDOUT
        ) as app:
            badge = subprocess.Popen([helper, str(app.pid), title], stdout=subprocess.DEVNULL)
            try:
                for index in range(len(PAGES)):
                    prefix = out / f"{label}{index}"
                    ready = prefix.with_suffix(".ready")
                    for _ in range(200):
                        if ready.exists():
                            break
                        if app.poll() is not None:
                            raise RuntimeError(f"Check {mode}.log")
                        time.sleep(0.05)
                    else:
                        raise TimeoutError(mode)
                    time.sleep(1.5 if index == 0 else 0.6)
                    target = prefix.with_suffix(".png")
                    previous = None
                    for _ in range(35):
                        wid = subprocess.check_output([helper, str(app.pid)], text=True).strip()
                        if not wid.isdigit() or int(wid) == 0:
                            time.sleep(0.3)
                            continue
                        shot = subprocess.run(["screencapture", "-x", "-o", "-l", wid, target])
                        if shot.returncode:
                            time.sleep(0.3)
                            continue
                        frame = target.read_bytes()
                        # PNG IHDR dimensions. macOS may briefly show a thumbnail.
                        size = frame[16:24]
                        if int.from_bytes(size[:4], "big") < 560 or (dimensions and dimensions != size):
                            previous = None
                            time.sleep(0.35)
                            continue
                        if repeats:
                            with Image.open(target) as shot_image:
                                frame = shot_image.convert("RGBA").tobytes()
                        if previous == frame:
                            dimensions = size
                            break
                        previous = frame
                        time.sleep(0.3)
                    else:
                        raise RuntimeError(f"Unstable window for {prefix}")
                    ready.unlink()
                if app.wait(timeout=15):
                    raise RuntimeError(f"Check {mode}.log")
            finally:
                if app.poll() is None:
                    app.kill()
                if badge.poll() is None:
                    badge.terminate()
                badge.wait(timeout=5)
        if mode in ("mapping", "embedded") and "khmer-poc: groups=1" not in (out / f"{label}.log").read_text():
            raise RuntimeError(f"Missing mapping trace in {mode}")
        if (repeats or auto) and mode == "embedded":
            log_text = (out / f"{label}.log").read_text()
            if auto and "auto_rows=true" not in log_text:
                raise RuntimeError("Missing grid measurement")
            if not auto and "natural=true" not in log_text:
                raise RuntimeError("Missing natural placement")
    if repeats:
        differences = []
        for page in range(len(PAGES)):
            with Image.open(out / f"run0-{page}.png") as first:
                reference = first.convert("RGBA")
            for run in range(1, repeats):
                with Image.open(out / f"run{run}-{page}.png") as frame:
                    delta = ImageChops.difference(reference, frame.convert("RGBA"))
                boxes = [band.getbbox() for band in delta.split() if band.getbbox()]
                if boxes:
                    differences.append((run, page, boxes))
        if differences:
            raise RuntimeError(f"Decoded pixel changes {differences}")
        if neighbours:
            from neighbours import check
            report = check(out, grid_rows, repeats)
            (out / "metrics.json").write_text(json.dumps(report, indent=2) + "\n")
            orphan = {k: report[k] for k in ("24", "25")}
            print("Raw isolated mark differences (no independent base)", orphan)
            changed = {k: v for k, v in report.items() if k not in orphan and any(v)}
            if stock_neighbours:
                print("Stock control differences", changed)
                return
            if changed:
                raise ValueError(f"Changed neighbour cells {changed}")
            print("32 unmodified entries and 2 additional base-plus-mark cases matched on both sides")
            return
        if ink:
            from clearance import check_occupied_ink, occupied_ink
            report = occupied_ink(out, grid_rows)
            (out / "metrics.json").write_text(json.dumps(report, indent=2) + "\n")
            print(report)
            check_occupied_ink(report)
            return
        if matrix:
            from clearance import horizontal_matrix
            report = horizontal_matrix(out, points, grid_rows)
            (out / "metrics.json").write_text(json.dumps(report, indent=2) + "\n")
            print(report)
            return
        if interaction or edits:
            for run in range(repeats):
                with Image.open(out / f"run{run}-0.png") as first:
                    reference = first.convert("RGB")
                for page in range(1, len(PAGES)):
                    with Image.open(out / f"run{run}-{page}.png") as frame:
                        box = ImageChops.difference(reference, frame.convert("RGB")).getbbox()
                    if box:
                        raise RuntimeError(f"Text changed on page {page}, bounds {box}")
            if edits:
                if reference.convert("L").getextrema()[1] < 100:
                    raise RuntimeError("Empty edit fixture")
                print("Identical pixels after one write, split coeng, overwrite and scroll")
                return
            from clearance import interaction_spacing
            report = interaction_spacing(out, points, grid_rows)
            (out / "metrics.json").write_text(json.dumps(report) + "\n")
            print("Stable pixels with cursor on and off both test rows")
            return
        if auto:
            from clearance import clearance
            metrics = [clearance(out, run, grid_rows) for run in range(repeats)]
            if any(item != metrics[0] for item in metrics):
                raise RuntimeError("Grid metrics changed across launches")
            report = dict(points=points, style=style, family=family or "system", launches=repeats, rows=grid_rows, **metrics[0])
            if points == 18 and style == "regular" and not family and report["width"] == 22:
                from clearance import sample1_spaces, sample6_gaps, sample14_spaces
                height = report["height"]
                with Image.open(out / "run0-1.png") as frame:
                    top = (frame.height - grid_rows * height) // 2 + height
                report["sample1_spans"] = sample1_spaces(out / "run0-0.png", top - height, top, 315)
                report["sample6_gaps"] = sample6_gaps(
                    out / "run0-0.png", top + 4 * height, top + 5 * height)
                report["sample14_word_gaps"] = sample14_spaces(out / "run0-1.png", top, top + height)
            (out / "metrics.json").write_text(json.dumps(report) + "\n")
            print(report)
            if not report["probe_natural"]:
                raise RuntimeError("Probe used host fallback. See metrics.json for row measurements.")
        print(f"{points} pt {style}, {repeats} launches, all four pages identical")
        return
    if natural and "khmer-poc: natural=true" not in (out / "embedded.log").read_text():
        raise RuntimeError("Natural advance probe did not reach Core Text")
    comparison(out, natural, extra_height, auto)
    if not full:
        return
    for i, (start, end) in enumerate(PAGES):
        def read(mode):
            return (out / f"{mode}{i}.png").read_bytes()
        if read("baseline") != read("off"):
            raise RuntimeError(f"Disabled image differs on page {i}")
        print(f"{start}–{end}: mapping changed stock = {read('mapping') != read('baseline')}, "
              f"candidate changed mapping = {read('embedded') != read('mapping')}")


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "--show":
        show(Path(sys.argv[2]), sys.argv[3])
    else:
        import argparse

        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("paths", type=Path, nargs=4, metavar="PATH",
                            help="stock executable, patched executable, KTE corpus, new results folder")
        parser.add_argument("--natural", action="store_true")
        parser.add_argument("--borderless", action="store_true", help="exclude app title bars when comparing the original fit mode")
        parser.add_argument("--extra-height", type=int, default=0)
        parser.add_argument("--repeats", type=int, choices=range(2, 11))
        parser.add_argument("--auto", action="store_true")
        parser.add_argument("--points", type=int, choices=(18, 24, 32), default=18)
        parser.add_argument("--style", choices=("regular", "bold", "italic", "bold-italic", "mixed"), default="regular")
        parser.add_argument("--family", choices=("Khmer MN", "Khmer Sangam MN"))
        probes = parser.add_mutually_exclusive_group()
        probes.add_argument("--edits", action="store_true")
        probes.add_argument("--interaction", action="store_true")
        probes.add_argument("--stock-neighbours", action="store_true")
        probes.add_argument("--neighbours", action="store_true")
        probes.add_argument("--ink", action="store_true")
        probes.add_argument("--matrix", action="store_true")
        args = parser.parse_args()
        if (args.interaction or args.edits or args.matrix or args.ink or args.neighbours or args.stock_neighbours) and not (args.auto and args.repeats):
            parser.error("live probes require --auto and --repeats")
        if (args.auto or args.family or args.points != 18 or args.style != "regular") and not args.repeats:
            parser.error("live metrics and styles require --repeats")
        if args.auto and args.extra_height:
            parser.error("automatic rows require unmodified height")
        capture(*(p.resolve() for p in args.paths), natural=args.natural or bool(args.repeats), extra_height=args.extra_height,
                repeats=args.repeats, borderless=args.borderless, neighbours=args.neighbours or args.stock_neighbours, stock_neighbours=args.stock_neighbours, interaction=args.interaction, edits=args.edits, matrix=args.matrix, ink=args.ink, auto=args.auto, family=args.family, points=args.points, style=args.style)
