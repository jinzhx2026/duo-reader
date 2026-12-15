import Foundation

/// Retrieving a book first turns the whole library to the requested bay.
/// Only then can the cover clear its slot. Each phase is reversible.
struct BookTransit {
    static let navigation: TimeInterval = 1.45
    static let extraction: TimeInterval = 1.15
    static let duration = navigation + extraction
    static let handoff: TimeInterval = 0.26

    /// Shelf-relative translation in metres. The case must clear both
    /// neighbours before it can move across them or turn towards the reader.
    struct Extraction {
        let pull, turn, side, lift: Float

        // The recessed light is uncovered by the trailing paper edge.
        // No independent animation clock, including during reshelving.
        static let channel: ClosedRange<Float> = -0.082...0.102

        func aperture(depth: Float) -> Float {
            let slot = Self.channel
            let uncovered = pull - depth * 0.5 - slot.lowerBound
            return min(1, max(0, uncovered / (slot.upperBound - slot.lowerBound)))
        }

        init(_ progress: Float) {
            func ease(_ x: Float) -> Float {
                let u = min(1, max(0, x))
                return u * u * (3 - 2 * u)
            }
            pull = 0.43 * ease(progress / 0.32)
            turn = ease((progress - 0.38) / 0.62)
            // Reveal the slot while the spine still faces the reader. The
            // shoulder crosses the centre again as the front board opens up.
            let arc = ease((progress - 0.26) / 0.19) * (1 - ease((progress - 0.45) / 0.42))
            side = 0.175 * arc
            lift = 0.055 * arc + 0.072 * sin(turn * .pi)
        }
    }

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
