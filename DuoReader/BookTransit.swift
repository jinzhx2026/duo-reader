import Foundation

/// One coordinate for the entire route, measured from the original slot.
/// A return runs through the very same positions in reverse.
struct BookTransit {
    static let duration: TimeInterval = 1.15
    static let handoff: TimeInterval = 0.26

    let progress: Float

    init(elapsed: TimeInterval, returning: Bool) {
        let fraction = Float(min(1, max(0, elapsed / Self.duration)))
        progress = returning ? 1 - fraction : fraction
    }

    static func demonstration(_ time: TimeInterval) -> BookTransit {
        let reversal = duration + handoff
        return time < reversal
            ? BookTransit(elapsed: time, returning: false)
            : BookTransit(elapsed: time - reversal, returning: true)
    }
}
