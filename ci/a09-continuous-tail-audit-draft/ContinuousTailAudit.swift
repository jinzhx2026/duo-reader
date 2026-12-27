import Foundation
import CoreGraphics
import CoreText

/// An opt-in observation, not a new paper layout or a decoration. The original
/// renderer remains the owner of both the text frame and its real Canvas.
struct ContinuousTailAuditRequest: Equatable {
    let leaf: Int
    let sourceRange: NSRange
    let firstPrintedOffset: Int
    let originalPage: Int
    let divider: CGRect
    let viewportSize: CGSize
    let posture: String
}

struct ContinuousTailMeasurement: Equatable {
    let occupied: CGRect
    let tail: CGRect?
    let lineCount: Int
}

enum ContinuousTailAudit {
    private static let clearance: CGFloat = 4

    private static func finite(_ rect: CGRect) -> Bool {
        !rect.isNull && !rect.isInfinite && rect.minX.isFinite && rect.minY.isFinite &&
        rect.maxX.isFinite && rect.maxY.isFinite && rect.width >= 0 && rect.height >= 0
    }

    /// Only an already proven real native side-by-side active divider is
    /// admitted. This cannot turn a wide/forced/fixture window into two panes.
    static func admits(source: String, status: String, spread: Bool, stacked: Bool,
                       divider: CGRect?, spine: CGFloat, size: CGSize,
                       arguments: [String]) -> Bool {
        guard arguments.contains("-a09ContinuousTailAudit"),
              !arguments.contains(where: { ["-spread", "-folioLab", "-innerprobe", "-flip"].contains($0) }),
              source == "api", status == "open" || status == "partial", spread, !stacked,
              let divider, finite(divider), divider.height > divider.width,
              size.width.isFinite, size.height.isFinite, size.width > 0, size.height > 0,
              spine.isFinite, spine == divider.midX, divider.minX > 0, divider.maxX < size.width,
              divider.minY >= 0, divider.maxY <= size.height else { return false }
        return true
    }

    /// Same CTFrame and CGContext used for CTFrameDraw, independently checked
    /// against the actual Canvas and exact existing pagination UTF-16 range.
    /// A nil result is unknown (never a claim of empty paper). A nil tail on a
    /// valid result is a measured absence of spare vertical area.
    static func measure(frame: CTFrame, expected: NSRange, printedSlice: String,
                        extent: CGSize, canvas: CGSize, cg: CGContext) -> ContinuousTailMeasurement? {
        guard expected.location >= 0, expected.length > 0,
              expected.location <= Int.max - expected.length,
              extent == canvas, extent.width.isFinite, extent.height.isFinite,
              extent.width > 0, extent.height > 0,
              printedSlice.utf16.count == expected.length,
              printedSlice.contains(where: { !$0.isWhitespace }) else { return nil }
        let bounds = CGRect(origin: .zero, size: extent)
        let visible = CTFrameGetVisibleStringRange(frame)
        guard visible.location == expected.location, visible.length == expected.length,
              CTFrameGetPath(frame).boundingBoxOfPath == bounds,
              let lines = CTFrameGetLines(frame) as? [CTLine], !lines.isEmpty else { return nil }
        var origins = [CGPoint](repeating: .zero, count: lines.count)
        CTFrameGetLineOrigins(frame, CFRange(location: 0, length: 0), &origins)
        let oldMatrix = cg.textMatrix
        let oldPosition = cg.textPosition
        cg.saveGState()
        defer {
            cg.restoreGState()
            cg.textMatrix = oldMatrix
            cg.textPosition = oldPosition
        }
        cg.textMatrix = .identity
        cg.textPosition = .zero
        var occupied = CGRect.null
        var previousEnd = expected.location
        var priorY = CGFloat.infinity
        var hasInk = false
        for (i, line) in lines.enumerated() {
            let origin = origins[i]
            guard origin.x.isFinite, origin.y.isFinite, origin.y < priorY else { return nil }
            priorY = origin.y
            let range = CTLineGetStringRange(line)
            guard range.location >= previousEnd, range.length > 0,
                  range.location <= expected.location + expected.length,
                  range.length <= expected.location + expected.length - range.location else { return nil }
            // Any unaccounted gap must be actual whitespace from this exact
            // source slice, not inferred from a missing line or a separator.
            let gap = NSRange(location: previousEnd - expected.location, length: range.location - previousEnd)
            guard let gapText = Range(gap, in: printedSlice),
                  printedSlice[gapText].allSatisfy({ $0.isWhitespace }) else { return nil }
            previousEnd = range.location + range.length
            let local = NSRange(location: range.location - expected.location, length: range.length)
            guard let slice = Range(local, in: printedSlice),
                  let runs = CTLineGetGlyphRuns(line) as? [CTRun] else { return nil }
            let nonblank = printedSlice[slice].contains(where: { !$0.isWhitespace })
            if nonblank && runs.isEmpty { return nil }
            for run in runs {
                let attrs = CTRunGetAttributes(run) as NSDictionary
                // Do not guess image/attachment/custom transformed run bounds.
                guard attrs.object(forKey: kCTRunDelegateAttributeName) == nil,
                      !CTRunGetStatus(run).contains(.hasNonIdentityMatrix) else { return nil }
            }
            var up: CGFloat = 0, down: CGFloat = 0, leading: CGFloat = 0
            let width = CGFloat(CTLineGetTypographicBounds(line, &up, &down, &leading))
            guard width.isFinite, up.isFinite, down.isFinite, leading.isFinite,
                  width >= 0, up >= 0, down >= 0, leading >= 0, up + down > 0 else { return nil }
            // Conservatively retain both sides of typographic leading plus
            // actual glyph/image bounds (overshoot, descenders, fallback).
            var localBounds = CGRect(x: 0, y: -down - leading, width: max(width, 0.01),
                                     height: up + down + 2 * leading)
            if nonblank {
                let image = CTLineGetImageBounds(line, cg)
                let glyph = CTLineGetBoundsWithOptions(line, .useGlyphPathBounds)
                guard finite(image), finite(glyph), image.width > 0, image.height > 0,
                      glyph.width > 0, glyph.height > 0 else { return nil }
                localBounds = localBounds.union(image).union(glyph)
                hasInk = true
            }
            let raw = localBounds.offsetBy(dx: origin.x, dy: origin.y)
            guard finite(raw) else { return nil }
            // The real canvas transforms y upward for CTFrameDraw. Restrict
            // observation to its existing rectangle; overshoot outside the
            // sides/top cannot manufacture spare space below the lowest line.
            // A bound extending below the canvas saturates its bottom edge.
            let flipped = CGRect(x: raw.minX, y: extent.height - raw.maxY,
                                 width: raw.width, height: raw.height)
            let within = flipped.intersection(bounds)
            guard finite(within), within.width > 0, within.height > 0 else { return nil }
            occupied = occupied.union(within)
        }
        let remaining = NSRange(location: previousEnd - expected.location,
                                length: expected.location + expected.length - previousEnd)
        guard let remainder = Range(remaining, in: printedSlice),
              printedSlice[remainder].allSatisfy({ $0.isWhitespace }),
              hasInk, finite(occupied), bounds.contains(occupied) else { return nil }
        let top = occupied.maxY + clearance
        let bottom = extent.height - clearance
        let tail: CGRect? = top < bottom && extent.width > 2 * clearance
            ? CGRect(x: clearance, y: top, width: extent.width - 2 * clearance, height: bottom - top) : nil
        return ContinuousTailMeasurement(occupied: occupied, tail: tail, lineCount: lines.count)
    }

    #if targetEnvironment(simulator)
    private final class Observations: @unchecked Sendable {
        let lock = NSLock()
        var rows: Set<String> = []
    }
    private static let observations = Observations()

    /// Bounded numeric simulator diagnostic only, no book title, source text,
    /// notes, document path or file access. Never writes observable UI state.
    static func observe(_ request: ContinuousTailAuditRequest, frame: CTFrame, printedSlice: String,
                        extent: CGSize, canvas: CGSize, cg: CGContext) {
        guard request.leaf >= 0, request.leaf.isMultiple(of: 2), request.originalPage >= 0,
              NSLocationInRange(request.firstPrintedOffset, request.sourceRange) else { return }
        let result = measure(frame: frame, expected: request.sourceRange, printedSlice: printedSlice,
                             extent: extent, canvas: canvas, cg: cg)
        let divider = request.divider
        let prefix = "leaf=\(request.leaf) range=\(request.sourceRange.location):\(request.sourceRange.length) sourceOffset=\(request.firstPrintedOffset) original=\(request.originalPage) canvas=\(canvas.width)x\(canvas.height) viewport=\(request.viewportSize.width)x\(request.viewportSize.height) posture=\(request.posture) activeDivider=\(divider.minX),\(divider.minY),\(divider.maxX),\(divider.maxY) overlayProof=0"
        let value: String
        if let result {
            let q = result.occupied
            let tail = result.tail?.height ?? 0
            value = "\(prefix) measured=1 lines=\(result.lineCount) occupied=\(q.minX),\(q.minY),\(q.maxX),\(q.maxY) tailHeight=\(tail)"
        } else { value = "\(prefix) measured=0" }
        observations.lock.lock()
        defer { observations.lock.unlock() }
        guard observations.rows.count < 32, observations.rows.insert(value).inserted else { return }
        print("A09_CONTINUOUS_TAIL_OBSERVATION \(value)")
    }
    #endif
}
