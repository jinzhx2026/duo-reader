import Foundation
#if canImport(CoreGraphics)
import CoreGraphics
#endif

/// The OS determines posture. Degrees are continuous lighting input, never a
/// threshold for flipping between the inner and outer displays.
struct ReaderHinge: Equatable {
    enum Status: String { case unavailable, unknown, closed, partial, open }
    let status: Status
    let degrees: Double?
    static let unavailable = ReaderHinge(.unavailable, degrees: nil)

    init(_ status: Status, degrees: Double?) {
        self.status = status
        self.degrees = degrees.flatMap { $0.isFinite ? min(180, max(0, $0)) : nil }
    }

    // A static binding remains when the system cannot supply a reliable angle.
    func relief(reduced: Bool) -> Double {
        guard !reduced, status == .partial, let degrees else { return 0 }
        let t = 1 - degrees / 180
        return t * t * (3 - 2 * t)
    }

    func shadow(active: Bool) -> Double {
        if status == .closed { return 0 }
        if status == .partial || status == .open, let degrees { return max(0, cos(degrees * .pi / 360)) }
        return active ? 0.7 : 0
    }
}

enum ReadingMode: String { case book, notes, atlas }

struct ReaderLayout: Equatable {
    let size: CGSize
    let spread: Bool
    let stacked: Bool
    let fold: CGRect?
    let spine: CGFloat

    init(size: CGSize, division: CGRect? = nil, active: Bool = false,
         forceSpread: Bool = false, posture: ReaderHinge.Status = .unavailable,
         compactPane: Bool = false) {
        self.size = size
        // .includeInactive keeps the physical axis when the device lies flat.
        // A stale division must never imprint a seam on the closed cover.
        let region = posture == .closed ? nil : division.flatMap { frame -> CGRect? in
            let clipped = frame.intersection(CGRect(origin: .zero, size: size))
            guard !clipped.isNull else { return nil }
            let horizontal = clipped.width > clipped.height
            let length = horizontal ? size.height : size.width
            let center = horizontal ? clipped.midY : clipped.midX
            return center > 0 && center < length ? clipped : nil
        }
        let inner = posture == .open || posture == .partial
        spread = forceSpread || (!compactPane && posture != .closed &&
            (region != nil || inner || min(size.width, size.height) >= 600))
        stacked = spread && (region.map { $0.width > $0.height } ?? (inner && size.height > size.width))
        fold = spread && active ? region : nil
        let length = stacked ? size.height : size.width
        spine = spread ? (stacked ? region?.midY : region?.midX) ?? length / 2 : 0
    }

    /// A comparison pane turns as a single page even if it is iPad-sized.
    private init(single size: CGSize) {
        self.size = size
        spread = false
        stacked = false
        fold = nil
        spine = 0
    }

    var extent: CGFloat { stacked ? size.height : size.width }
    var pageSize: CGSize { leafSize(second: false) }

    func leafSize(second: Bool) -> CGSize {
        guard spread else { return size }
        let length = second ? extent - spine : spine
        return stacked ? CGSize(width: size.width, height: length)
                       : CGSize(width: length, height: size.height)
    }

    func comparison(_ mode: ReadingMode) -> Bool { spread && mode != .book }

    // The binding belongs to the book, not the display divider.
    var readingSecond: Bool { false }

    func pages(for mode: ReadingMode, second: Bool = false) -> Self {
        comparison(mode) ? ReaderLayout(single: leafSize(second: second)) : self
    }

    // Measure the outer thirds on visible paper, including when a split
    // window moves to the other side without changing its width.
    func acceptsTurn(start: CGFloat, forward: Bool, before: CGFloat, after: CGFloat,
                     resuming: Bool = false) -> Bool {
        let first = max(0, before)
        let last = extent - max(0, after)
        guard first < last, start >= first, start <= last else { return false }
        // A moving leaf can be caught in the middle, but never under the toolbar.
        if resuming { return true }
        let length = last - first
        let edge = length * 0.33
        return forward ? start >= last - edge : start <= first + edge
    }

    // Transform a velocity locally, without crossing the single-page
    // forward/backward breakpoint as a one-second translation would.
    func turnSpeed(_ velocity: CGSize, at amount: CGFloat) -> CGFloat {
        let axis = stacked ? velocity.height : velocity.width
        return -axis / max(turnLength, 1) / (!spread && amount < 0 ? 1 : 2)
    }

    func dragProgress(_ translation: CGSize, resuming held: CGFloat = 0) -> CGFloat {
        let distance = stacked ? translation.height : translation.width
        // A forward curl doubles back on itself. When pulling from the
        // stack the free edge travels directly with the finger.
        let start = held * (!spread && held < 0 ? 1 : 2)
        let travel = start - distance / max(turnLength, 1)
        return travel / (!spread && travel < 0 ? 1 : 2)
    }

    var turnLength: CGFloat { spread ? extent / 2 : extent }
    var crossLength: CGFloat { stacked ? size.width : size.height }

    var foldInset: CGFloat {
        guard let fold else { return 0 }
        return (stacked ? fold.height : fold.width) / 2
    }

    // Only a known hinge can opt in. A wide phone in landscape is
    // still a phone. The entire column must fit on one side of the fold.
    func sideTools(_ status: ReaderHinge.Status, safeHeight: CGFloat, trailing: CGFloat) -> Bool {
        guard status == .closed || status == .open || status == .partial else { return false }
        guard !stacked, safeHeight >= 560 else { return false }
        let start = spread ? (fold?.maxX ?? spine) : 0
        return size.width - start - trailing >= 320
    }

    // Keep search and volume selection within one uninterrupted panel.
    func shelfWidth(leading: CGFloat, trailing: CGFloat) -> CGFloat {
        let right = spread && !stacked ? (fold?.minX ?? spine) : size.width - trailing
        return max(0, min(size.width - trailing, right) - leading)
    }

    var controlsOffset: CGFloat {
        guard spread, !stacked else { return 0 }
        let right = fold?.maxX ?? spine
        let left = fold?.minX ?? spine
        return size.width - right >= left ? right / 2 : (left - size.width) / 2
    }
}

/// In reduced motion the entire comparison is either mounted, fully opaque,
/// or absent. The spread underneath has a different text layout.
struct ComparisonPhase {
    let progress: CGFloat
    let reduced: Bool

    var stageOpacity: CGFloat { reduced ? 1 : interval(0, 0.16) }
    var cardOpacity: CGFloat { reduced ? 1 : interval(0.64, 1) }
    var fold: CGFloat { reduced ? 1 : interval(0.05, 0.62) }

    func interval(_ start: CGFloat, _ end: CGFloat) -> CGFloat {
        let x = min(1, max(0, (progress - start) / (end - start)))
        return x * x * (3 - 2 * x)
    }
}

/// The drag recognizer already spent part of the motion reaching its threshold.
/// On a moving leaf that distance is not a second displacement of the paper.
struct TurnPickup {
    let amount: CGFloat
    let origin: CGSize
    let corner: CGFloat

    func progress(_ translation: CGSize, in layout: ReaderLayout) -> CGFloat {
        let delta = CGSize(width: translation.width - origin.width, height: translation.height - origin.height)
        return layout.dragProgress(delta, resuming: amount)
    }

    func grip(_ location: CGFloat, translation: CGSize) -> CGFloat {
        let distance = hypot(translation.width - origin.width, translation.height - origin.height)
        let u = min(1, distance / 42)
        return corner + (location - corner) * u * u * (3 - 2 * u)
    }
}
