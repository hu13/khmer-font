"""Enable background-only presentation in a disposable macOS fixture app."""
from pathlib import Path
import subprocess
import sys


def prepare(host):
    rev = subprocess.check_output(["git", "-C", host, "rev-parse", "HEAD"], text=True).strip()
    if rev != "3b9972e41e7644502d808d324c3ba61697d490cd":
        raise ValueError("wrong Ghostty revision")
    src = host / "macos/Sources"
    app = src / "App/AppDelegate.swift"
    terminal = src / "Features/Terminal/TerminalController.swift"
    base = terminal.with_name("BaseTerminalController.swift")
    files = {path: path.read_text() for path in (app, terminal, base)}

    def replace(path, old, new, count=1):
        if files[path].count(old) != count:
            raise ValueError(f"unexpected source in {path}")
        files[path] = files[path].replace(old, new)

    replace(app, """            // We run in the background, this forces us to the front.
            DispatchQueue.main.async {
                NSApp.setActivationPolicy(.regular)
                NSApp.activate(ignoringOtherApps: true)
                NSApp.unhide(nil)
                NSApp.arrangeInFront(nil)
            }""", '''            fputs("M2E_BACKGROUND_V1\\n", stderr)''')
    replace(app, "            // This never gets called until we click the dock icon. This forces it\n            // activate immediately.",
            "            NSApp.setActivationPolicy(.prohibited)")
    replace(terminal, "            NSApp.activate(ignoringOtherApps: true)", "", 2)
    replace(base, """            view.window?.makeKeyAndOrderFront(nil)
            if !NSApp.isActive {
                NSApp.activate(ignoringOtherApps: true)
            }""", "")
    replace(terminal, "        super.showWindow(sender)", """        terminalWindow.ignoresMouseEvents = true
        terminalWindow.level = NSWindow.Level(rawValue: Int(CGWindowLevelForKey(.desktopWindow)) - 1)
        terminalWindow.orderBack(nil)""")
    # A covered window would otherwise suspend drawing. These runs are
    # functional checks only and cannot establish foreground performance.
    replace(base, "let visible = self.window?.occlusionState.contains(.visible) ?? false",
            "let visible = true")
    for path, text in files.items():
        path.write_text(text)


if __name__ == "__main__":
    prepare(Path(sys.argv[1]).resolve())
