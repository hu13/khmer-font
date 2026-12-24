import AppKit
import CoreGraphics
import Foundation

// Capture only the main window belonging to this test process.
let pid = Int(CommandLine.arguments[1])!
let background = CommandLine.arguments.last == "--background"
if background {
    if NSWorkspace.shared.frontmostApplication?.processIdentifier == pid_t(pid) { exit(2) }
} else if let app = NSRunningApplication(processIdentifier: pid_t(pid)), !app.isActive {
    app.activate(options: [])
    Thread.sleep(forTimeInterval: 0.5)
}
let windows = CGWindowListCopyWindowInfo(
    background ? [.optionAll] : [.optionOnScreenOnly, .excludeDesktopElements], kCGNullWindowID
) as! [[String: Any]]
let targetLayer = background ? Int(CGWindowLevelForKey(.desktopWindow)) - 1 : 0
for window in windows where (window[kCGWindowOwnerPID as String] as? Int) == pid
    && (window[kCGWindowLayer as String] as? Int) == targetLayer {
    print(window[kCGWindowNumber as String] as! Int)
    break
}

// Borderless fixtures need a visible label without changing the grid or
// contributing pixels to a window-only screencapture.
if !background && CommandLine.arguments.count == 3 {
    let app = NSApplication.shared
    app.setActivationPolicy(.accessory)
    let title = CommandLine.arguments[2]
    let label = NSTextField(labelWithString: title)
    label.font = .boldSystemFont(ofSize: 14)
    label.textColor = .white
    label.sizeToFit()
    let size = NSSize(width: label.frame.width + 28, height: 32)
    let panel = NSPanel(contentRect: NSRect(origin: .zero, size: size),
                        styleMask: [.borderless, .nonactivatingPanel],
                        backing: .buffered, defer: false)
    panel.backgroundColor = title.contains("Shared") ? .systemTeal : .darkGray
    panel.hidesOnDeactivate = false
    panel.ignoresMouseEvents = true
    panel.level = .floating
    label.setFrameOrigin(NSPoint(x: 14, y: (size.height - label.frame.height) / 2))
    panel.contentView?.addSubview(label)
    // A cold launch may register with AppKit after the badge starts.
    var owner: NSRunningApplication?
    let deadline = ProcessInfo.processInfo.systemUptime + 10
    repeat {
        owner = NSRunningApplication(processIdentifier: pid_t(pid))
        if owner != nil { break }
        Thread.sleep(forTimeInterval: 0.05)
    } while ProcessInfo.processInfo.systemUptime < deadline
    func position() {
        guard owner?.isTerminated == false else { exit(0) }
        let info = CGWindowListCopyWindowInfo([.optionOnScreenOnly, .excludeDesktopElements],
                                              kCGNullWindowID) as! [[String: Any]]
        guard let target = info.first(where: {
            ($0[kCGWindowOwnerPID as String] as? Int) == pid &&
            ($0[kCGWindowLayer as String] as? Int) == 0
        }), let bounds = target[kCGWindowBounds as String] as? NSDictionary,
            let rect = CGRect(dictionaryRepresentation: bounds),
            let screen = NSScreen.screens.first else { return }
        let top = screen.frame.maxY - rect.minY
        let y = min(top, screen.visibleFrame.maxY - size.height)
        panel.setFrameOrigin(NSPoint(x: rect.minX, y: y))
        if !panel.isVisible { panel.orderFrontRegardless() }
    }
    position()
    Timer.scheduledTimer(withTimeInterval: 0.8, repeats: true) { _ in position() }
    app.run()
}
