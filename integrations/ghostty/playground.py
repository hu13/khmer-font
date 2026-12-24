"""Prepare or package a separate local macOS Zig playground. Never launch it."""
from pathlib import Path
import shutil
import subprocess
import sys

from isolate import HERE, REV, replace

BUNDLE = "local.hu13.ghosttykhmerzig"
NAME = "Ghostty Khmer Zig.app"


def prepare(host):
    if subprocess.check_output(["git", "-C", host, "rev-parse", "HEAD"], text=True).strip() != REV:
        raise ValueError("unexpected Ghostty revision")
    if (host / "khmer-poc").exists() or (host / "src/m2e.zig").exists():
        raise ValueError("use a native Zig tree without benchmark instrumentation")
    layout = host / "src/font/shaper/khmer_layout.zig"
    if layout.read_bytes() != (HERE.parents[1] / "bindings/zig/khmer_native.zig").read_bytes():
        raise ValueError("prepare with KHMER_ENGINE=zig first")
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
    project.write_text(text)
    replace(host / "macos/Sources/Ghostty/Ghostty.Config.swift",
            "            } else {\n                ghostty_config_load_default_files(cfg)",
            '            } else if let play = Bundle.main.path(forResource: "khmer-play", ofType: "conf") {\n'
            '                ghostty_config_load_file(cfg, play)')
    for flag in ("POC", "AUTO_ROWS", "NATURAL", "MAPPING_ONLY", "POC_TRACE", "POC_FAIL"):
        replace(host / "src/global.zig", f'khmerFlag("KHMER_{flag}")',
                "true" if flag in ("POC", "AUTO_ROWS", "NATURAL") else "false")


def package(host, corpus, out):
    src = host / "macos/build/ReleaseLocal/Ghostty.app"
    ident = subprocess.check_output(["plutil", "-extract", "CFBundleIdentifier", "raw",
                                     src / "Contents/Info.plist"], text=True).strip()
    if ident != BUNDLE:
        raise ValueError("wrong bundle identifier")
    exe = src / "Contents/MacOS/ghostty"
    symbols = subprocess.check_output(["nm", "-g", exe])
    if any(s in symbols for s in (b"_khmer_", b"_crosscall2", b"_cgo_")) or b"M6_DYNAMIC" in exe.read_bytes():
        raise ValueError("unexpected Go library or diagnostic build")
    if out.with_suffix(".zip").exists() or out.suffix:
        raise ValueError("choose a fresh directory name without a suffix")
    out.mkdir()
    app = out / NAME
    subprocess.run(["ditto", src, app], check=True)
    resources = app / "Contents/Resources"
    shutil.copyfile(HERE / "playground/khmer-play.conf", resources / "khmer-play.conf")
    for folder in (out, resources / "ghostty"):
        shutil.copyfile(corpus, folder / "mixed-khmer.txt")
    shutil.copyfile(HERE / "playground/README.txt", out / "Read me.txt")
    shutil.copyfile(HERE / "LICENSE.ghostty", out / "LICENSE.ghostty")
    subprocess.run(["codesign", "--force", "--sign", "-", "--preserve-metadata=entitlements,flags", app], check=True)
    subprocess.run(["codesign", "--verify", "--deep", "--strict", app], check=True)
    subprocess.run(["ditto", "-c", "-k", "--sequesterRsrc", "--keepParent", out, out.with_suffix(".zip")], check=True)


if __name__ == "__main__":
    args = [Path(arg).resolve() for arg in sys.argv[2:]]
    if sys.argv[1:] and sys.argv[1] == "prepare" and len(args) == 1:
        prepare(*args)
    elif sys.argv[1:] and sys.argv[1] == "package" and len(args) == 3:
        package(*args)
    else:
        raise SystemExit("playground.py prepare HOST | package HOST CORPUS OUTPUT_DIRECTORY")
