// Run from the repository root with "swift scripts/check-macos.swift" on macOS.
// Fonts are opened from files for this process only.
import Foundation
import CoreText

let root = URL(fileURLWithPath:FileManager.default.currentDirectoryPath)
let normal = ["Regular","Medium","SemiBold","Bold","ExtraBold"]
let slanted = ["Italic","MediumItalic","SemiBoldItalic","BoldItalic","ExtraBoldItalic"]
let tones = ["", "\u{0300}", "\u{0301}", "\u{0309}", "\u{0303}", "\u{0323}"]
let forms = "aăâeêioôơuưyAĂÂEÊIOÔƠUƯY".flatMap { c in tones.map { String(c)+$0 } }
let samples = [forms.joined(separator:" ")+" đ Đ ₫ π", "Khám phá · Tiến độ dự án · Hôm nay",
               "Gửi từ Hà Nội. Tết Ất Tỵ, thư gửi, lưỡi, những, ưu tiên, sự thật, vở kịch.",
               "Rau muống xào tỏi, đĩa nhỏ 35.000 ₫. Nước mía 12.000 ₫.",
               "TƯỞNG TƯỢNG CHUYẾN ĐI QUA CẦU LONG BIÊN · Ở LẠI MỘT ĐÊM"]
let sizes : [CGFloat] = [11,12,13,14,15,16,17,18,20,24,32,48,72]
let key = NSNumber(value: 0x77676874)
var checked = 0, errors = 0
func fail(_ message: String) {
    if errors < 10 { print(message) }
    errors += 1
}
func load(_ url: URL, size: CGFloat, weight: Int?) -> CTFont {
    guard let desc = CTFontManagerCreateFontDescriptorsFromURL(url as CFURL) as? [CTFontDescriptor],
          let first = desc.first else { fatalError("Missing font at \(url.path)") }
    if let weight = weight {
        let modified = CTFontDescriptorCreateCopyWithVariation(first,key,CGFloat(weight))
        return CTFontCreateWithFontDescriptor(modified,size,nil)
    }
    return CTFontCreateWithFontDescriptor(first,size,nil)
}
func shape(_ font:CTFont,_ str:String) -> ([CGGlyph],Double) {
    let attrs : [NSAttributedString.Key:Any] = [.init(kCTFontAttributeName as String):font]
    let line=CTLineCreateWithAttributedString(NSAttributedString(string:str,attributes:attrs))
    var result = [CGGlyph]()
    for run in CTLineGetGlyphRuns(line) as! [CTRun] {
        let info=CTRunGetAttributes(run) as NSDictionary
        let runFont=info[kCTFontAttributeName] as! CTFont
        if (CTFontCopyPostScriptName(runFont) as String) != (CTFontCopyPostScriptName(font) as String) {
            fail("Fallback in \(str.prefix(54)) to \(CTFontCopyPostScriptName(runFont))")
        }
        var ids=[CGGlyph](repeating:0,count:CTRunGetGlyphCount(run))
        CTRunGetGlyphs(run,CFRange(),&ids)
        if ids.contains(0) { fail("Missing glyph in \(str.prefix(24))") }
        result.append(contentsOf:ids)
    }
    return (result, CTLineGetTypographicBounds(line,nil,nil,nil))
}
func check(_ path:String,_ italic:Bool,_ weight:Int?=nil) {
    let url = root.appendingPathComponent("fonts").appendingPathComponent(path)
    for size in sizes {
        let f=load(url,size:size,weight:weight)
        let ps=CTFontCopyPostScriptName(f) as String
        let version=CTFontCopyName(f,kCTFontVersionNameKey) as String?
        let traits=CTFontGetSymbolicTraits(f)
        if !ps.hasPrefix("RethinkSansVN2") || version != "Version 2.000" ||
              traits.contains(.traitItalic) != italic {
            fail("Unexpected face \(ps) \(version ?? "?") \(italic) \(traits.rawValue)")
        }
        if let w=weight {
            let values=CTFontCopyVariation(f) as NSDictionary?
            if let actual=values?[key] as? NSNumber {
                if abs(Double(w)-actual.doubleValue)>0.01 { fail("Unexpected weight \(actual), expected \(w)") }
            } else if w != 400 { fail("Missing weight \(w)") }
        }
        for sample in samples {
            let first=shape(f,sample.precomposedStringWithCanonicalMapping)
            let second=shape(f,sample.decomposedStringWithCanonicalMapping)
            if first.0 != second.0 || abs(first.1-second.1)>0.01 { fail("Different shaping in \(ps) at \(size) pt") }
            checked += 1
        }
    }
}
for i in 0..<5 {
    check("static/RethinkSansVN2-\(normal[i]).ttf",false)
    check("static/RethinkSansVN2-\(slanted[i]).ttf",true)
}
for w in [400,425,450,475,500,535,550,575,600,615,640,675,700,720,745,750,785,800] {
    check("variable/RethinkSansVN2[wght].ttf",false,w)
    check("variable/RethinkSansVN2-Italic[wght].ttf",true,w)
}
print("Core Text | \(checked) NFC/NFD comparisons | \(sizes.count) sizes | \(errors) errors")
exit(errors == 0 ? 0 : 1)
