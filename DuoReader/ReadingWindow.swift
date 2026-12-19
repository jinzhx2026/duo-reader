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

    // Only sheets already behind the front page contribute to the fold.
    // Unlike spread balance this excludes the sheet currently being read.
    func foldedDepth(turn: CGFloat = 0) -> CGFloat {
        guard count > 1 else { return 0 }
        let behind = CGFloat(anchor) + min(1, max(-1, turn))
        return min(1, max(0, behind / CGFloat(count - 1)))
    }

    // A forward turn transfers one leaf to the left. Keep the total
    // thickness fixed even during a reversal or an interrupted gesture.
    func leftFraction(turn: CGFloat) -> CGFloat {
        guard count > 1 else { return 0.5 }
        let resting = CGFloat(base) + (spread ? 1 : 0.5)
        let leaves = resting + CGFloat(step) * min(1, max(-1, turn))
        return min(1, max(0, leaves / CGFloat(count)))
    }

    // Only moving faces need Metal prints. The stationary page underneath
    // is already laid out by SwiftUI. A scripted return starts from the
    // destination without committing a new anchor, so plan both legs here.
    func texturePages(replayingReturn: Bool = false) -> Set<Int> {
        var pages = Set<Int>()
        func include(_ start: Int, backward: Bool) {
            let leaf = TurningLeaf(base: start, spread: spread, backward: backward)
            pages.insert(leaf.front)
            if let back = leaf.back { pages.insert(back) }
        }
        if !replayingReturn, previous != nil { include(base, backward: true) }
        if let next {
            include(base, backward: false)
            if replayingReturn { include(next, backward: true) }
        }
        return pages
    }

    func target(for drag: CGFloat) -> Int? {
        if drag > 0 { return next }
        if drag < 0 { return previous }
        return nil
    }
}

/// A spread turns around the spine. On a folded book, the previous leaf
/// feeds out of the left stack, over the stationary current page.
struct TurningLeaf {
    let front: Int
    // In single-page mode the destination is already on the stationary
    // sheet. Printing it again on the lifted sheet duplicates whole lines.
    let back: Int?
    let underLeft: Int
    let underRight: Int

    init(base: Int, spread: Bool, backward: Bool) {
        if spread {
            front = backward ? base - 1 : base + 1
            back = front + 1
            underLeft = backward ? base - 2 : base
            underRight = backward ? base + 1 : base + 3
        } else {
            front = backward ? base - 1 : base
            underLeft = base
            underRight = backward ? base : base + 1
            back = nil
        }
    }
}

/// Signed turn progress: positive toward the next page, negative toward the previous.
struct PageLanding {
    let start: Date
    let from: CGFloat
    let to: CGFloat
    let target: Int?
    let duration: TimeInterval

    let initialSlope: CGFloat

    init(start: Date, from: CGFloat, projected: CGFloat, window: ReadingWindow, speed: CGFloat = 0) {
        self.start = start
        self.from = from
        let projectedScreenTravel = (from > 0 ? projected : -projected) * (window.spread || from < 0 ? 1 : 2)
        let advance = projectedScreenTravel > 0.35
        target = advance ? window.target(for: from) : nil
        to = target == nil ? 0 : (from > 0 ? 1 : -1)
        let distance = abs(to - from)
        let along = speed.isFinite ? max(0, to > from ? speed : -speed) : 0
        let resting = 0.12 + 0.24 * Double(distance)
        duration = max(0.12, resting / (1 + 0.12 * Double(min(along, 5))))
        // Cubic Hermite with zero terminal velocity. Limit the starting
        // tangent so a fast flick can never overshoot or turn a second leaf.
        initialSlope = distance > 0 ? min(3, along * CGFloat(duration) / distance) : 0
    }

    // The broad edge seats more paper together. Use release velocity only
    // along the completed turn, never the speed of a retreating finger.
    func landingIntensity(grip: CGFloat) -> Double {
        guard target != nil else { return 0 }
        let edge = min(1, abs(2 * Double(grip) - 1))
        let flick = min(1, Double(initialSlope * abs(to - from)) / max(duration * 4, 0.001))
        return 0.24 + 0.15 * (1 - edge) + 0.14 * flick
    }

    // A new drag takes over at the interpolated position, even when
    // reversing a landing between display ticks.
    static func combined(resumed: CGFloat, translation: CGFloat) -> CGFloat {
        min(1, max(-1, resumed + translation))
    }

    // Use the gesture timestamp, even when the last displayed frame is stale.
    func pickup(at event: Date, translation: CGSize, corner: CGFloat) -> TurnPickup {
        TurnPickup(amount: progress(at: event), origin: translation, corner: corner)
    }

    func progress(at date: Date) -> CGFloat {
        let t = CGFloat(max(0, min(1, date.timeIntervalSince(start) / duration)))
        if t == 1 { return to }
        let u = t * t * (3 - 2 * t) + initialSlope * t * (1 - t) * (1 - t)
        return from + (to - from) * min(1, max(0, u))
    }
}
