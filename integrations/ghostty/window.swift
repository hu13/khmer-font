import AppKit
import CoreGraphics
import Foundation

// Capture only the main window belonging to this test process.
let pid = Int(CommandLine.arguments[1])!
if let app = NSRunningApplication(processIdentifier: pid_t(pid)), !app.isActive {
    app.activate(options: [])
    Thread.sleep(forTimeInterval: 0.5)
}
let windows = CGWindowListCopyWindowInfo(
    [.optionOnScreenOnly, .excludeDesktopElements], kCGNullWindowID
) as! [[String: Any]]
for window in windows where (window[kCGWindowOwnerPID as String] as? Int) == pid
    && (window[kCGWindowLayer as String] as? Int) == 0 {
    print(window[kCGWindowNumber as String] as! Int)
    break
}
