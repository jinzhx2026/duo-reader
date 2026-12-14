import Foundation

/// Retrieving a book first turns the whole library to the requested bay.
/// Only then can the cover clear its slot. Each phase is reversible.
struct BookTransit {
    static let navigation: TimeInterval = 1.45
    static let extraction: TimeInterval = 1.15
    static let duration = navigation + extraction
    static let handoff: TimeInterval = 0.26

    let focus: Float
    let progress: Float

    init(elapsed: TimeInterval, returning: Bool) {
        let time = returning ? Self.duration - elapsed : elapsed
        focus = Float(min(1, max(0, time / Self.navigation)))
        progress = Float(min(1, max(0, (time - Self.navigation) / Self.extraction)))
    }

    static func demonstration(_ time: TimeInterval) -> BookTransit {
        let reversal = duration + handoff
        return time < reversal
            ? BookTransit(elapsed: time, returning: false)
            : BookTransit(elapsed: time - reversal, returning: true)
    }
}
