"""Prepare or package a separate local macOS Zig playground. Never launch it."""
import hashlib
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unicodedata

from isolate import HERE, REV, replace

BUNDLE = "local.hu13.ghosttykhmerzig"
NAME = "Ghostty Khmer Zig.app"


def check_source(host):
    if subprocess.check_output(["git", "-C", host, "rev-parse", "HEAD"], text=True).strip() != REV:
        raise ValueError("unexpected Ghostty revision")
    if (host / "khmer-poc").exists() or (host / "src/m2e.zig").exists():
        raise ValueError("use a native Zig tree without benchmark instrumentation")
    layout = host / "src/font/shaper/khmer_layout.zig"
    if layout.read_bytes() != (HERE.parents[1] / "bindings/zig/khmer_native.zig").read_bytes():
        raise ValueError("prepare with KHMER_ENGINE=zig first")


def compact(host):
    return "// Khmer stock grid." in (host / "src/font/SharedGrid.zig").read_text()


def overflow(host):
    return (host / "src/font/shaper/khmer_overflow.zig").exists()


def variant(host, balanced):
    if overflow(host):
        if balanced:
            raise ValueError("Overflow requires stock row spacing")
        return "Overflow"
    return "Balanced" if balanced else "Uniform"


def bundle_id(host, balanced=False):
    if not compact(host):
        if balanced:
            raise ValueError("Balanced requires KHMER_GRID=stock")
        return BUNDLE
    return BUNDLE + "." + variant(host, balanced).lower()


def config_bytes(balanced=False):
    base = (HERE / "playground/khmer-play.conf").read_bytes()
    if balanced:
        return base + b"\n" + (HERE / "playground/balanced.conf").read_bytes()
    return base


def prepare(host, balanced=False):
    check_source(host)
    ident = bundle_id(host, balanced)
    project = host / "macos/Ghostty.xcodeproj/project.pbxproj"
    text = project.read_text()
    for old, new, count in (
        ("INFOPLIST_KEY_CFBundleDisplayName = Ghostty;", 'INFOPLIST_KEY_CFBundleDisplayName = "Ghostty Khmer Zig";', 2),
        ("PRODUCT_BUNDLE_IDENTIFIER = com.mitchellh.ghostty;", f"PRODUCT_BUNDLE_IDENTIFIER = {BUNDLE};", 2),
        ('"com.mitchellh.ghostty-dock-tile"', f'"{BUNDLE}-dock-tile"', 3),
    ):
        if text.count(old) != count:
            raise ValueError(old)
        text = text.replace(old, new)
    if compact(host):
        label = variant(host, balanced)
        text = text.replace(BUNDLE, ident).replace('"Ghostty Khmer Zig"', f'"Ghostty Khmer Zig {label}"')
    project.write_text(text)
    replace(host / "macos/Sources/Ghostty/Ghostty.Config.swift",
            "            } else {\n                ghostty_config_load_default_files(cfg)",
            '            } else if let play = Bundle.main.path(forResource: "khmer-play", ofType: "conf") {\n'
            '                ghostty_config_load_file(cfg, play)\n'
            '            } else {\n'
            '                NSLog("Ghostty Khmer Zig is missing khmer-play.conf. Using built-in defaults.")')
    for flag in ("POC", "AUTO_ROWS", "NATURAL", "MAPPING_ONLY", "POC_TRACE", "POC_FAIL"):
        replace(host / "src/global.zig", f'khmerFlag("KHMER_{flag}")',
                "true" if flag in ("POC", "AUTO_ROWS", "NATURAL") else "false")


def check_binary(exe):
    data = exe.read_bytes()
    for marker in (b"M2E_FRAME", b"M2E_GRID", b"M2E_SELECTION", b"M6_DYNAMIC",
                   b"runtime.goexit", b"\xff Go buildinf:"):
        if marker in data:
            raise ValueError(f"unexpected executable marker {marker!r}")
    symbols = subprocess.check_output(["nm", "-g", exe])
    linked = subprocess.check_output(["otool", "-L", exe])
    if any(s in symbols for s in (b"_khmer_", b"_crosscall2", b"_cgo_")) or b"libkhmer" in linked:
        raise ValueError("unexpected Go library")


def normalize_themes(themes):
    # Archive Utility decomposes accented filenames. Sign that exact spelling.
    for path in themes.iterdir():
        name = unicodedata.normalize("NFD", path.name)
        if name == path.name:
            continue
        target = path.with_name(name)
        if target.exists() and not target.samefile(path):
            raise ValueError(f"theme filename collision: {name}")
        path.rename(target)
    if any(not unicodedata.is_normalized("NFD", p.name) for p in themes.iterdir()):
        raise ValueError("theme filename normalization failed")


def sign_and_archive(app, balanced=False):
    out = app.parent
    resources = app / "Contents/Resources"
    normalize_themes(resources / "ghostty/themes")
    subprocess.run(["codesign", "--force", "--sign", "-", "--preserve-metadata=entitlements,flags", app], check=True)
    subprocess.run(["codesign", "--verify", "--deep", "--strict", app], check=True)
    if (resources / "khmer-play.conf").read_bytes() != config_bytes(balanced):
        raise ValueError("missing or incorrect playground config")
    subprocess.run(["ditto", "-c", "-k", "--sequesterRsrc", "--keepParent", out, out.with_suffix(".zip")], check=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        subprocess.run(["ditto", "-x", "-k", out.with_suffix(".zip"), tmp], check=True)
        extracted = Path(tmp) / out.name / app.name
        subprocess.run(["codesign", "--verify", "--deep", "--strict", extracted], check=True)


def package(host, corpus, out, balanced=False):
    check_source(host)
    src = host / "macos/build/ReleaseLocal/Ghostty.app"
    ident = subprocess.check_output(["plutil", "-extract", "CFBundleIdentifier", "raw",
                                     src / "Contents/Info.plist"], text=True).strip()
    if ident != bundle_id(host, balanced):
        raise ValueError("wrong bundle identifier")
    exe = src / "Contents/MacOS/ghostty"
    check_binary(exe)
    if out.with_suffix(".zip").exists() or out.suffix:
        raise ValueError("choose a fresh directory name without a suffix")
    out.mkdir()
    label = variant(host, balanced)
    app = out / (f"Ghostty Khmer Zig {label}.app" if compact(host) else NAME)
    subprocess.run(["ditto", src, app], check=True)
    resources = app / "Contents/Resources"
    (resources / "khmer-play.conf").write_bytes(config_bytes(balanced))
    for folder in (out, resources / "ghostty"):
        shutil.copyfile(corpus, folder / "mixed-khmer.txt")
    rev = subprocess.check_output(["git", "-C", HERE, "rev-parse", "HEAD"], text=True).strip()
    digest = hashlib.sha256((out / "mixed-khmer.txt").read_bytes()).hexdigest()
    readme = (HERE / "playground/README.txt").read_text()
    if compact(host):
        height = "20% extra row height for all text" if balanced else "stock row height"
        if overflow(host):
            height = "stock row height with controlled overflow into clear neighboring space"
        readme = readme.replace(NAME, app.name).replace("automatic row height", height + " with one Khmer size and baseline per grid")
    (out / "Read me.txt").write_text(readme + f"khmer-font packaging checkout {rev}\nCorpus SHA-256 {digest}\n")
    shutil.copyfile(HERE / "LICENSE.ghostty", out / "LICENSE.ghostty")
    sign_and_archive(app, balanced)


def select_balanced(host, flag=None):
    eligible = compact(host) and not overflow(host)
    if flag is not None and not eligible:
        raise ValueError(f"{flag} requires KHMER_GRID=stock")
    return eligible and flag != "--uniform"


if __name__ == "__main__":
    flag = sys.argv[-1] if sys.argv[-1] in ("--balanced", "--uniform") else None
    args = [Path(arg).resolve() for arg in (sys.argv[2:-1] if flag else sys.argv[2:])]
    if sys.argv[1:] and sys.argv[1] == "prepare" and len(args) == 1:
        prepare(*args, balanced=select_balanced(args[0], flag))
    elif sys.argv[1:] and sys.argv[1] == "package" and len(args) == 3:
        package(*args, balanced=select_balanced(args[0], flag))
    else:
        raise SystemExit("playground.py prepare HOST | package HOST CORPUS OUTPUT_DIRECTORY [--balanced | --uniform]")
