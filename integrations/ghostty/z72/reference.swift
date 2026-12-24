import CoreText
import Foundation

let name = CommandLine.arguments[1]
let font = CTFontCreateWithName(name as CFString, CGFloat(Double(CommandLine.arguments[2])!), nil)
precondition(CTFontCopyPostScriptName(font) as String == name)
let version = CTFontCopyName(font, kCTFontVersionNameKey)! as String
for text in ["ខ", "ខ្ញុំ", "ក្រ", "សក្តានុពល", "ដំណើរ"] {
    let attr = NSAttributedString(string: text, attributes: [
        NSAttributedString.Key(kCTFontAttributeName as String): font
    ])
    let line = CTLineCreateWithAttributedString(attr)
    var glyphs = [[String: Any]]()
    for run in CTLineGetGlyphRuns(line) as! [CTRun] {
        let actual = (CTRunGetAttributes(run) as NSDictionary)[kCTFontAttributeName] as! CTFont
        precondition(CTFontCopyPostScriptName(actual) as String == name)
        for i in 0..<CTRunGetGlyphCount(run) {
            let range = CFRange(location: i, length: 1)
            var glyph = CGGlyph()
            var pos = CGPoint.zero
            var advance = CGSize.zero
            var index = 0
            CTRunGetGlyphs(run, range, &glyph)
            CTRunGetPositions(run, range, &pos)
            CTRunGetAdvances(run, range, &advance)
            CTRunGetStringIndices(run, range, &index)
            let bounds = CTFontGetBoundingRectsForGlyphs(actual, .horizontal, &glyph, nil, 1)
            glyphs.append(["id": Int(glyph), "index": index, "x": pos.x, "y": pos.y,
                           "advance": advance.width, "bottom": pos.y + bounds.minY,
                           "top": pos.y + bounds.maxY])
        }
    }
    let entry: [String: Any] = ["text": text, "name": name, "version": version,
                                "size": CTFontGetSize(font), "glyphs": glyphs]
    print(String(data: try JSONSerialization.data(withJSONObject: entry, options: .sortedKeys),
                 encoding: .utf8)!)
}
