import Foundation
#if canImport(CoreGraphics)
import CoreGraphics
#endif

/// The anchor is the reader's chosen page. Opening a spread can reveal the
/// preceding page without changing that anchor when the device closes again.
struct ReadingWindow: Equatable {
    let count: Int
    let spread: Bool
    let anchor: Int

    init(count: Int, spread: Bool, anchor: Int) {
        self.count = max(0, count)
        self.spread = spread
        self.anchor = min(max(0, anchor), max(0, count - 1))
    }

    var step: Int { spread ? 2 : 1 }
    var base: Int { anchor / step * step }
    var previous: Int? { base >= step ? base - step : nil }
    var next: Int? { base + step < count ? base + step : nil }

    // Front/back pairs for one possible turn in either direction.
    var texturePages: Set<Int> {
        var result = Set<Int>()
        if previous != nil { result.formUnion([base - 1, base]) }
        if let next { result.formUnion([next - 1, next]) }
        return result
    }

    func target(for drag: CGFloat) -> Int? {
        if drag > 0 { return next }
        if drag < 0 { return previous }
        return nil
    }
}

/// Signed turn progress: positive toward the next page, negative toward the previous.
struct PageLanding {
    let start: Date
    let from: CGFloat
    let to: CGFloat
    let target: Int?
    let duration: TimeInterval

    init(start: Date, from: CGFloat, projected: CGFloat, window: ReadingWindow) {
        self.start = start
        self.from = from
        let advance = (from > 0 ? projected : -projected) > 0.35
        target = advance ? window.target(for: from) : nil
        to = target == nil ? 0 : (from > 0 ? 1 : -1)
        duration = 0.12 + 0.24 * Double(abs(to - from))
    }

    func progress(at date: Date) -> CGFloat {
        let t = CGFloat(max(0, min(1, date.timeIntervalSince(start) / duration)))
        return from + (to - from) * (t * t * (3 - 2 * t))
    }
}
