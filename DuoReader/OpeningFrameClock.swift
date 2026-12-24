import Foundation

/// Used only for an interactive first-open ceremony. Before the cover
/// moves and after it clears, retain ordinary elapsed time. Through the
/// turn, do not spend all time missed during a render stall at once.
struct OpeningFrameClock {
    private(set) var elapsed: TimeInterval = 0
    private var last: Date?
    private static let turnStart: TimeInterval = 0.55
    private static let turnEnd: TimeInterval = 1.40
    private static let maxTurnStep: TimeInterval = 0.10

    func at(_ tick: Date) -> Self {
        var next = self
        guard let last else {
            next.last = tick
            return next
        }
        let delta = tick.timeIntervalSince(last)
        guard delta > 0 else { return self }
        next.last = tick
        next.elapsed += delta
        if elapsed < Self.turnEnd && next.elapsed > Self.turnStart {
            next.elapsed = min(next.elapsed, max(elapsed, Self.turnStart) + Self.maxTurnStep)
        }
        return next
    }
}
