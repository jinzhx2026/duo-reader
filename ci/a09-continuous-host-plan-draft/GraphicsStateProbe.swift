// Independent synthetic bitmap CoreText probe; actual frozen measurement only.
import Foundation
import CoreGraphics
import CoreText

@main struct GraphicsStateProbe {
    static let width = 240
    static let height = 240
    static let extent = CGSize(width: CGFloat(width), height: CGFloat(height))
    static let rect = CGRect(origin: .zero, size: extent)
    static let stride = width * 4

    struct Element: Equatable {
        let type: Int32
        let points: [CGPoint]
    }
    struct State: Equatable {
        let ctm: CGAffineTransform
        let textMatrix: CGAffineTransform
        let textPosition: CGPoint
        let clip: CGRect
        let path: [Element]
    }
    static func state(_ cg: CGContext) -> State {
        var items: [Element] = []
        cg.path?.applyWithBlock { pointer in
            let element = pointer.pointee
            let count: Int
            switch element.type {
            case .moveToPoint, .addLineToPoint: count = 1
            case .addQuadCurveToPoint: count = 2
            case .addCurveToPoint: count = 3
            case .closeSubpath: count = 0
            @unknown default: preconditionFailure("unknown CGPath element")
            }
            items.append(Element(type: Int32(element.type.rawValue), points: Array(UnsafeBufferPointer(start: element.points, count: count))))
        }
        return State(ctm: cg.ctm, textMatrix: cg.textMatrix, textPosition: cg.textPosition,
                     clip: cg.boundingBoxOfClipPath, path: items)
    }
    // Default raw CoreGraphics bitmap has lower-left user space; establish
    // a distinct synthetic top-left canvas before applying the actual reader
    // transform separately. Calibrate row orientation rather than assume it.
    static func canvas() -> CGContext {
        let flags = CGImageAlphaInfo.premultipliedLast.rawValue | CGBitmapInfo.byteOrder32Big.rawValue
        let cg = CGContext(data: nil, width: width, height: height, bitsPerComponent: 8,
                           bytesPerRow: stride, space: CGColorSpaceCreateDeviceRGB(), bitmapInfo: flags)!
        precondition(cg.bytesPerRow == stride)
        cg.clear(rect)
        cg.translateBy(x: 0, y: extent.height)
        cg.scaleBy(x: 1, y: -1)
        return cg
    }
    static func data(_ cg: CGContext) -> Data {
        cg.flush()
        return Data(bytes: cg.data!, count: stride * height)
    }
    static func alpha(_ bytes: Data, _ x: Int, _ row: Int) -> UInt8 { bytes[row * stride + 4*x + 3] }
    static func topRowIsFirst() -> Bool {
        let cg = canvas()
        cg.setFillColor(CGColor(gray: 1, alpha: 1))
        cg.fill(CGRect(x: 7, y: 0, width: 1, height: 1))
        let bytes = data(cg)
        let first = alpha(bytes, 7, 0)
        let last = alpha(bytes, 7, height-1)
        precondition((first == 255 && last == 0) || (first == 0 && last == 255), "uncalibrated bitmap row orientation")
        return first == 255
    }
    static func prepared(_ adversarialState: Bool = false) -> CGContext {
        let cg = canvas()
        // Actual reader's same CoreText transform on an already top-left canvas.
        cg.textMatrix = .identity
        cg.translateBy(x: 0, y: extent.height)
        cg.scaleBy(x: 1, y: -1)
        cg.clip(to: rect)
        cg.beginPath()
        cg.move(to: CGPoint(x: 3, y: 4))
        cg.addLine(to: CGPoint(x: 7, y: 9))
        cg.addQuadCurve(to: CGPoint(x: 8, y: 18), control: CGPoint(x: 4, y: 12))
        if adversarialState {
            cg.textMatrix = CGAffineTransform(a: 0.97, b: 0.02, c: 0.03, d: 1.1, tx: 4, ty: 6)
            cg.textPosition = CGPoint(x: 11, y: 13)
        }
        return cg
    }
    static func run(_ text: String, points: CGFloat, firstRowTop: Bool,
                    wrongCanvas: Bool = false, wrongRange: Bool = false, adversarialState: Bool = false,
                    requireMeasured: Bool, requireLargeTail: Bool = false) {
        let font = CTFontCreateWithName("Helvetica" as CFString, points, nil)
        let attrs: [NSAttributedString.Key: Any] = [NSAttributedString.Key(kCTFontAttributeName as String): font,
            NSAttributedString.Key(kCTForegroundColorAttributeName as String): CGColor(gray: 0, alpha: 1)]
        let attributed = NSAttributedString(string: text, attributes: attrs)
        let framesetter = CTFramesetterCreateWithAttributedString(attributed)
        let frame = CTFramesetterCreateFrame(framesetter, CFRange(location: 0, length: 0), CGPath(rect: rect, transform: nil), nil)
        let v = CTFrameGetVisibleStringRange(frame)
        let exact = NSRange(location: v.location, length: v.length)
        let slice = (text as NSString).substring(with: exact)
        let baseline = prepared(adversarialState)
        let observed = prepared(adversarialState)
        let baselineBefore = state(baseline)
        let observedBefore = state(observed)
        precondition(baselineBefore == observedBefore && !observedBefore.path.isEmpty, "synthetic input state mismatch")
        let before = data(observed)
        let result = ContinuousTailAudit.measure(frame: frame,
            expected: wrongRange ? NSRange(location: exact.location + 1, length: exact.length) : exact,
            printedSlice: slice, extent: extent,
            canvas: wrongCanvas ? CGSize(width: extent.width + 1, height: extent.height) : extent, cg: observed)
        precondition(state(observed) == observedBefore, "measurement mutated current graphics state/path")
        precondition(data(observed) == before, "measurement drew pixels")
        if requireMeasured { precondition(result != nil, "measurement rejected known ordinary fixture") }
        if wrongCanvas || wrongRange { precondition(result == nil, "invalid bound admitted") }
        if requireLargeTail { precondition((result?.tail?.height ?? 0) > 100, "short fixture lost clear tail") }
        CTFrameDraw(frame, baseline)
        CTFrameDraw(frame, observed)
        let a = data(baseline), b = data(observed)
        precondition(a == b, "measurement changed subsequent CoreText pixels")
        var ink = 0
        for row in 0..<height {
            let y = firstRowTop ? row : height-1-row
            for x in 0..<width where alpha(b, x, row) != 0 {
                ink += 1
                // The actual product uses identity text matrix at the reader
                // transform; adversarial state is state-restoration only.
                if !adversarialState, let tail = result?.tail {
                    precondition(!tail.contains(CGPoint(x: CGFloat(x)+0.5, y: CGFloat(y)+0.5)), "measured tail contains drawn ink")
                }
            }
        }
        if text.contains(where: { !$0.isWhitespace }) { precondition(ink > 0, "empty draw") }
    }
    static func main() {
        let orientation = topRowIsFirst()
        run("Short printed glyphs gjQ with descenders.", points: 20, firstRowTop: orientation, requireMeasured: true, requireLargeTail: true)
        run(String(repeating: "A full line with descenders gjyp. ", count: 150), points: 20, firstRowTop: orientation, requireMeasured: true)
        run("Large text gjQ", points: 28, firstRowTop: orientation, requireMeasured: true)
        // Mixed fallback fonts may fail closed; they must never invent a tail
        // intersecting pixels nor modify the actual output.
        run("原文页题\n文字 gyp 読書 🙂", points: 20, firstRowTop: orientation, requireMeasured: false)
        run("Invalid canvas", points: 20, firstRowTop: orientation, wrongCanvas: true, requireMeasured: false)
        run("Invalid source range", points: 20, firstRowTop: orientation, wrongRange: true, requireMeasured: false)
        run("Text matrix state restoration", points: 20, firstRowTop: orientation, adversarialState: true, requireMeasured: false)
        print("A09_CONTINUOUS_TAIL_GRAPHICS_STATE_SYNTHETIC_OK")
    }
}
