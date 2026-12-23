// Draw the same HarfBuzz glyph IDs and offsets under three spacing policies.
// Core Text draws the supplied IDs directly. Only the control uses CTLine shaping.
import AppKit
import CoreText

struct Glyph: Decodable {
    let g: UInt16
    let ax, dx, dy: CGFloat
}

struct Group: Decodable {
    let text: String
    let host, cli: Int
    let glyphs: [Glyph]
    var advance: CGFloat { glyphs.reduce(0) { $0 + $1.ax / 64 } }
}

let folder = URL(fileURLWithPath: CommandLine.arguments[1])
let rows = try JSONDecoder().decode([[Group]].self, from: Data(contentsOf: folder.appendingPathComponent("shaped.json")))
let args = CommandLine.arguments
let testingStyles = args.contains("--styles")
let points = testingStyles ? CGFloat(Int(args[args.firstIndex(of: "--styles")! + 1])!) : 18
let bold = args.contains("--bold")
let italic = args.contains("--italic")
let shear: CGFloat = italic ? tan(12 * CGFloat.pi / 180) : 0
let name = bold ? "KhmerMN-Bold" : "KhmerMN"
let font = CTFontCreateWithName(name as CFString, 2 * points, nil)
precondition(CTFontCopyPostScriptName(font) as String == name)
let monoStyle = bold ? (italic ? "BoldItalic" : "Bold") : (italic ? "Italic" : "Regular")
let mono = CTFontCreateWithName(("Menlo-" + monoStyle) as CFString, 2 * points, nil)
let padding: CGFloat = testingStyles ? 24 : 5
let rightEdge: CGFloat = testingStyles ? 1248 - padding : 5 + 56 * 22
let gap: CGFloat = ceil(8 * points / 18)
let white = CGColor(gray: 1, alpha: 1)
let teal = CGColor(red: 0.54, green: 0.75, blue: 0.73, alpha: 1)
let cell: CGFloat = ceil(22 * points / 18)
let pages = [0..<12, 12..<16, 16..<25, 25..<34]

func line(_ text: String, _ face: CTFont, _ color: CGColor) -> CTLine {
    let attrs: [NSAttributedString.Key: Any] = [.font: face, .foregroundColor: color]
    return CTLineCreateWithAttributedString(NSAttributedString(string: text, attributes: attrs))
}

func draw(_ l: CTLine, _ ctx: CGContext, _ x: CGFloat, _ y: CGFloat) {
    ctx.saveGState()
    ctx.textMatrix = .identity
    ctx.textPosition = CGPoint(x: x, y: y)
    CTLineDraw(l, ctx)
    ctx.restoreGState()
    ctx.textMatrix = .identity
}

// Compare the two shapers before imposing any terminal spacing.
var total = 0, sameIDs = 0, samePositions = 0
func compare(_ segment: [Group]) {
    guard !segment.isEmpty else { return }
    let ct = line(segment.map(\.text).joined(), font, white)
    var ids = [CGGlyph]()
    var points = [CGPoint]()
    for run in CTLineGetGlyphRuns(ct) as! [CTRun] {
        let n = CTRunGetGlyphCount(run)
        var glyphs = [CGGlyph](repeating: 0, count: n)
        var positions = [CGPoint](repeating: .zero, count: n)
        CTRunGetGlyphs(run, CFRange(), &glyphs)
        CTRunGetPositions(run, CFRange(), &positions)
        ids += glyphs
        points += positions
    }
    let hb = segment.flatMap(\.glyphs)
    total += 1
    guard hb.map(\.g) == ids else { print("Different glyphs", segment.map(\.text), ids, hb.map(\.g)); return }
    sameIDs += 1
    var x: CGFloat = 0
    for (glyph, pos) in zip(hb, points) {
        if abs(x + glyph.dx / 64 - pos.x) > 0.5 || abs(glyph.dy / 64 - pos.y) > 0.5 { return }
        x += glyph.ax / 64
    }
    if abs(x - CTLineGetTypographicBounds(ct, nil, nil, nil)) <= 0.5 { samePositions += 1 }
}
for row in rows where !testingStyles {
    var segment = [Group]()
    for group in row {
        if group.glyphs.isEmpty {
            compare(segment)
            segment = []
        } else { segment.append(group) }
    }
    compare(segment)
}
if !testingStyles {
    print("Khmer runs", total, "same glyph IDs", sameIDs, "within 0.5 px including advance", samePositions)
}

struct Ink: Codable {
    var ascent: CGFloat = 0
    var descent: CGFloat = 0

    mutating func include(_ box: CGRect, dy: CGFloat = 0) {
        guard !box.isEmpty else { return }
        ascent = max(ascent, box.maxY + dy)
        descent = max(descent, -box.minY - dy)
    }
}

struct Spacing: Decodable {
    let steps: [[CGFloat]]
    let fixed: CGFloat
}

let measuring = CommandLine.arguments.contains("--measure")
let schedule = measuring ? nil : try JSONDecoder().decode(Spacing.self,
    from: Data(contentsOf: folder.appendingPathComponent("spacing.json")))
var measurements = [[Ink]]()
let modes = measuring ? ["natural"] : testingStyles ? ["spaced"] : ["natural", "cli", "host", "core", "spaced", "fixed"]
for mode in modes {
    for (page, range) in pages.enumerated() {
        let natural = ["natural", "spaced", "fixed"].contains(mode)
        var ink = [Ink()]
        let steps = schedule?.steps[page] ?? []
        let fixed = schedule?.fixed ?? 48
        let extra = mode == "fixed" ? (fixed - 48) * CGFloat(steps.count - 1)
            : mode == "spaced" ? steps.dropFirst().reduce(0) { $0 + $1 - 48 } : 0
        let height = testingStyles ? (measuring ? 1 : Int(ceil(2 * points * 4 + steps.reduce(0,+)))) : 752 + Int(extra)
        let ctx = CGContext(data: nil, width: 1248, height: height, bitsPerComponent: 8,
                            bytesPerRow: 0, space: CGColorSpace(name: CGColorSpace.sRGB)!,
                            bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
        ctx.setFillColor(CGColor(red: 0.153, green: 0.169, blue: 0.2, alpha: 1))
        ctx.fill(CGRect(x: 0, y: 0, width: 1248, height: height))
        ctx.setFillColor(white)
        ctx.textMatrix = .identity
        var y = CGFloat(height) - (testingStyles ? 4 * points : 105)
        func nextLine() {
            let i = ink.count
            let step = mode == "fixed" ? fixed : mode == "spaced" ? steps[i] : 48
            y -= step
            ink.append(Ink())
        }
        for row in range {
            var x: CGFloat = padding
            let label = line(String(format: "%02d", row + 1), mono, teal)
            ink[ink.count - 1].include(CTLineGetBoundsWithOptions(label, .useGlyphPathBounds))
            draw(label, ctx, x, y)
            x += 4 * cell
            var index = 0
            while index < rows[row].count {
                let group = rows[row][index]
                index += 1
                var width = CGFloat(mode == "cli" ? group.cli : group.host) * cell
                var control: CTLine?
                if !group.glyphs.isEmpty {
                    if natural { width = group.advance }
                    if mode == "core" {
                        var text = group.text
                        while index < rows[row].count && !rows[row][index].glyphs.isEmpty {
                            text += rows[row][index].text
                            index += 1
                        }
                        control = line(text, font, white)
                        width = CTLineGetTypographicBounds(control!, nil, nil, nil)
                    }
                }
                if x + width > rightEdge + 0.01 {
                    x = padding
                    nextLine()
                }
                precondition((measuring || y >= 32) && x + width <= 1248)
                if let control = control {
                    draw(control, ctx, x, y)
                } else if group.glyphs.isEmpty {
                    let context = line(group.text, mono, white)
                    ink[ink.count - 1].include(CTLineGetBoundsWithOptions(context, .useGlyphPathBounds))
                    draw(context, ctx, x, y)
                } else {
                    var pen = x + (width - group.advance) / 2
                    var ids = group.glyphs.map(\.g)
                    var positions = group.glyphs.map { g -> CGPoint in
                        defer { pen += g.ax / 64 }
                        return CGPoint(x: pen + g.dx / 64, y: y + g.dy / 64)
                    }
                    let count = ids.count
                    var boxes = [CGRect](repeating: .zero, count: count)
                    CTFontGetBoundingRectsForGlyphs(font, .horizontal, &ids, &boxes, count)
                    for (box, g) in zip(boxes, group.glyphs) {
                        ink[ink.count - 1].include(box, dy: g.dy / 64)
                    }
                    ctx.textMatrix = .identity
                    ctx.setFillColor(white)
                    ctx.saveGState()
                    if italic {
                        // Shear about the common baseline, preserving all advances.
                        ctx.concatenate(CGAffineTransform(a: 1, b: 0, c: shear, d: 1, tx: -shear * y, ty: 0))
                    }
                    CTFontDrawGlyphs(font, &ids, &positions, count, ctx)
                    ctx.restoreGState()
                }
                x += width
            }
            if row + 1 < range.upperBound { nextLine() }
        }
        if measuring {
            measurements.append(ink)
            continue
        }
        if mode == "fixed" || mode == "spaced" {
            precondition(steps.count == ink.count)
            for i in 1..<ink.count {
                let step = mode == "fixed" ? fixed : steps[i]
                precondition(step - ink[i-1].descent - ink[i].ascent >= gap)
            }
        }
        if testingStyles {
            // Independently check the rendered pixels, including italic overhangs.
            let bytes = ctx.data!.assumingMemoryBound(to: UInt8.self)
            var baseline = Int(4 * points)
            var minGap = height
            var previous = -1
            var count = 0
            for row in 0..<height {
                var occupied = false
                for col in 0..<1248 where bytes[row * ctx.bytesPerRow + col * 4 + 1] > 80 {
                    precondition(col >= 2 && col < 1246 && row >= 2 && row < height - 2, "Ink touches edge")
                    occupied = true
                }
                if !occupied { continue }
                while count + 1 < steps.count && row >= baseline + Int(ceil(ink[count].descent)) + Int(gap/2) {
                    minGap = min(minGap, row - previous - 1)
                    count += 1
                    baseline += Int(steps[count])
                }
                previous = row
            }
            precondition(count + 1 == steps.count && minGap >= Int(gap), "Insufficient raster clearance")
            print("page", page, "lines", steps.count, "minimum clear pixels", minGap)
        }
        let bitmap = NSBitmapImageRep(cgImage: ctx.makeImage()!)
        let png = bitmap.representation(using: .png, properties: [:])!
        try png.write(to: folder.appendingPathComponent("\(mode)\(page).png"))
    }
}

if measuring {
    try JSONEncoder().encode(measurements).write(to: folder.appendingPathComponent("ink.json"))
}
