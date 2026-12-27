// Synthetic CoreText API/geometry tests only; no native Duo acceptance.
import Foundation
import CoreGraphics
import CoreText

@main struct Probe {
    static func main() {
        let size = CGSize(width: 800, height: 600)
        let divider = CGRect(x: 396, y: 0, width: 8, height: 600)
        func admitted(_ source: String = "api", _ status: String = "partial", _ spread: Bool = true,
                      _ stacked: Bool = false, _ fold: CGRect? = CGRect(x: 396, y: 0, width: 8, height: 600), _ spine: CGFloat = 400,
                      _ flags: [String] = ["-a09ContinuousTailAudit"]) -> Bool {
            ContinuousTailAudit.admits(source: source, status: status, spread: spread, stacked: stacked,
                                       divider: fold, spine: spine, size: size, arguments: flags)
        }
        precondition(admitted())
        precondition(!admitted("fixture") && !admitted("api", "closed") && !admitted("api", "unknown"))
        precondition(!admitted("api", "partial", false) && !admitted("api", "partial", true, true))
        precondition(!admitted("api", "open", true, false, nil))
        precondition(!admitted("api", "open", true, false, divider, 401))
        precondition(!admitted("api", "partial", true, false, divider, 400, ["-a09ContinuousTailAudit", "-spread"]))
        precondition(!admitted("api", "partial", true, false, divider, 400, []))

        let extent = CGSize(width: 240, height: 240)
        let rect = CGRect(origin: .zero, size: extent)
        let font = CTFontCreateWithName("Helvetica" as CFString, 20, nil)
        let attrs: [NSAttributedString.Key: Any] = [NSAttributedString.Key(kCTFontAttributeName as String): font]
        func sample(_ text: String, wrongRange: Bool = false, wrongCanvas: Bool = false) -> ContinuousTailMeasurement? {
            let attributed = NSAttributedString(string: text, attributes: attrs)
            let fs = CTFramesetterCreateWithAttributedString(attributed)
            let frame = CTFramesetterCreateFrame(fs, CFRange(location: 0, length: 0), CGPath(rect: rect, transform: nil), nil)
            let visible = CTFrameGetVisibleStringRange(frame)
            let range = NSRange(location: visible.location, length: visible.length)
            let slice = (text as NSString).substring(with: range)
            let context = CGContext(data: nil, width: Int(extent.width), height: Int(extent.height), bitsPerComponent: 8,
                                    bytesPerRow: 0, space: CGColorSpaceCreateDeviceRGB(),
                                    bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
            context.translateBy(x: 0, y: extent.height)
            context.scaleBy(x: 1, y: -1)
            context.textMatrix = .identity
            let position = context.textPosition
            let matrix = context.textMatrix
            let measurement = ContinuousTailAudit.measure(frame: frame,
                expected: wrongRange ? NSRange(location: range.location + 1, length: range.length) : range,
                printedSlice: slice, extent: extent,
                canvas: wrongCanvas ? CGSize(width: extent.width + 1, height: extent.height) : extent, cg: context)
            precondition(context.textPosition == position && context.textMatrix == matrix)
            CTFrameDraw(frame, context)
            return measurement
        }
        let short = sample("A short printed leaf with glyphs: gjQ.")
        precondition(short != nil && (short?.tail?.height ?? 0) > 100)
        let full = sample(String(repeating: "The actual printed line has descenders gjyp. ", count: 150))
        precondition(full != nil && (full?.tail?.height ?? 0) < (short?.tail?.height ?? 0))
        precondition(sample(" \n\n") == nil)
        precondition(sample("Printed body", wrongRange: true) == nil)
        precondition(sample("Printed body", wrongCanvas: true) == nil)
        print("A09_CONTINUOUS_TAIL_SYNTHETIC_CORETEXT_OK")
    }
}
