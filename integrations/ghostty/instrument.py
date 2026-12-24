"""Inject diagnostic-only probes into a disposable pinned stock or shared tree."""
from pathlib import Path
import subprocess
import sys

host = Path(sys.argv[1]).resolve()
if subprocess.check_output(["git", "-C", host, "rev-parse", "HEAD"], text=True).strip() != "3b9972e41e7644502d808d324c3ba61697d490cd":
    raise SystemExit("wrong Ghostty revision")
if (host / "src/m2e.zig").exists():
    raise SystemExit("already instrumented")

def edit(name, before, after):
    path = host / name
    text = path.read_text()
    if text.count(before) != 1:
        raise ValueError(name)
    path.write_text(text.replace(before, after))

(host / "src/m2e.zig").write_text(r"""
const std = @import("std");
extern "c" fn clock_gettime_nsec_np(id: c_uint) u64;
pub threadlocal var maps: usize = 0;
pub threadlocal var places: usize = 0;
pub threadlocal var misses: usize = 0;
pub fn start() u64 {
    maps = 0;
    places = 0;
    misses = 0;
    return clock_gettime_nsec_np(4);
}
pub fn finish(begin: u64) void {
    const elapsed = clock_gettime_nsec_np(4) - begin;
    std.debug.print("M2E_FRAME {d} {d} {d} {d}\n", .{elapsed, maps, places, misses});
}
""")
edit("src/renderer/Thread.zig", "    // Update our frame data", '''    const probe = @import("../m2e.zig");
    const begin = probe.start();
    // Update our frame data''')
edit("src/renderer/Thread.zig", "    t.drawFrame(false);\n\n    // Schedule", """    t.drawFrame(false);
    probe.finish(begin);

    // Schedule""")
if (host / "khmer-poc").exists():
    path = "src/font/shaper/khmer_layout.zig"
    for call, field in [("const status = c.khmer_layout_v1", "maps"), ("const rc = c.khmer_place_v1", "places")]:
        edit(path, call, f'@import("../../m2e.zig").{field} += 1;\n    ' + call)
    edit(path, 'if (c.khmer_row_metrics_v1',r'''std.debug.print("M2E_GRID\n", .{});
    if (c.khmer_row_metrics_v1''')
elif (host / "src/font/shaper/khmer_layout.zig").exists():
    # For Zig, count equivalent algorithm invocations, never FFI calls.
    path = "src/font/shaper/khmer_layout.zig"
    edit(path, "const groups = try run.map(end);", '@import("../../m2e.zig").maps += 1;\n            const groups = try run.map(end);')
    edit(path, "    if (!automatic) {", '    @import("../../m2e.zig").places += 1;\n    if (!automatic) {')
    grid = "src/font/SharedGrid.zig"
    marker = "    // Khmer stock grid."
    if marker in (host / grid).read_text():
        edit(grid, marker, r'''    if (@import("../global.zig").khmer.enabled) std.debug.print("M2E_GRID\n", .{});
    // Khmer stock grid.''')
    else:
        edit(path, "    const margin = ", '    std.debug.print("M2E_GRID\\n", .{});\n    const margin = ')
if (host / "src/font/shaper/khmer_layout.zig").exists():
    edit("src/font/shaper/coretext.zig","            // On a shape-cache miss,",'''            if (run.khmer_natural) @import("../../m2e.zig").misses += 1;
            // On a shape-cache miss,''')

# Exercise only this test surface. Never post OS events or use the system clipboard.
edit("macos/Sources/Ghostty/Surface View/SurfaceView_AppKit.swift",
     "        private func setSurfaceSize(width: UInt32, height: UInt32) {", r"""
        private var probeStarted = false
        private func probeSelection(_ row: Double, _ start: Double, _ end: Double) {
            guard let surface = self.surface, let window = self.window else { return }
            let size = ghostty_surface_size(surface)
            let scale = window.backingScaleFactor
            func move(_ x: Double) {
                ghostty_surface_mouse_pos(surface, x * Double(size.cell_width_px) / scale,
                    (row + 0.5) * Double(size.cell_height_px) / scale, GHOSTTY_MODS_NONE)
            }
            move(start)
            ghostty_surface_mouse_button(surface, GHOSTTY_MOUSE_PRESS, GHOSTTY_MOUSE_LEFT, GHOSTTY_MODS_NONE)
            move(end)
            ghostty_surface_mouse_button(surface, GHOSTTY_MOUSE_RELEASE, GHOSTTY_MOUSE_LEFT, GHOSTTY_MODS_NONE)
            var text = ghostty_text_s()
            guard ghostty_surface_read_selection(surface, &text) else { NSLog("M2E_SELECTION empty"); return }
            defer { ghostty_surface_free_text(surface, &text) }
            let bytes = Data(bytes: text.text, count: Int(text.text_len))
            let copied = NSPasteboard.ghosttySelection.string(forType: .string)
            let matches = copied.map { Data($0.utf8) == bytes } ?? false
            NSLog("M2E_COPY %d", matches ? 1 : 0)
            NSLog("M2E_SELECTION %d %@", Int(size.columns), bytes.base64EncodedString())
        }
        private func setSurfaceSize(width: UInt32, height: UInt32) {
            if !probeStarted && ProcessInfo.processInfo.environment["M2E_SELECTION"] == "1" {
                probeStarted = true
                DispatchQueue.main.asyncAfter(deadline: .now() + 2) { [weak self] in
                    self?.probeSelection(0, 0.1, 3.9)
                }
                DispatchQueue.main.asyncAfter(deadline: .now() + 3) { [weak self] in
                    self?.probeSelection(1, 4.1, 9.9)
                }
                DispatchQueue.main.asyncAfter(deadline: .now() + 4) { [weak self] in
                    guard let window = self?.window else { return }
                    window.setContentSize(NSSize(width: window.contentLayoutRect.width + 80, height: window.contentLayoutRect.height))
                }
                DispatchQueue.main.asyncAfter(deadline: .now() + 5) { [weak self] in
                    self?.probeSelection(0, 0.1, 3.9)
                }
                DispatchQueue.main.asyncAfter(deadline: .now() + 6) { [weak self] in
                    self?.probeSelection(2, 5.05, 5.95)
                }
                DispatchQueue.main.asyncAfter(deadline: .now() + 7) { [weak self] in
                    self?.probeSelection(2, 6.05, 6.95)
                }
                DispatchQueue.main.asyncAfter(deadline: .now() + 8) { [weak self] in
                    self?.probeSelection(2, 5.05, 6.95)
                }
                DispatchQueue.main.asyncAfter(deadline: .now() + 9) { [weak self] in
                    self?.probeSelection(2, 6.95, 6.05)
                }
            }
""")

# Scope copy-on-select to a private, unique pasteboard in this instrumented build.
edit("macos/Sources/Helpers/Extensions/NSPasteboard+Extension.swift",
     'NSPasteboard(name: .init("com.mitchellh.ghostty.selection"))',
     "NSPasteboard.withUniqueName()")
