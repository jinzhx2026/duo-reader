import Foundation

/// Actual visible paper-brightness feedback. The owned slider covers
/// 64...100%, one-percent steps; positions are normal XCUI adjustments.
struct OwnedBrightnessFeedback {
    enum Decision: Equatable { case adjust(Double), reached, rejected }
    private(set) var attempts = 0
    private let target = 82
    private let limit = 4
    private var previousPosition = 1.0
    private var previousPercent = 100
    private var requested: Double?
    private var low: Double?
    private var high: Double?
    private var tried: [Double] = []

    private mutating func request(_ position: Double) -> Decision {
        guard attempts < limit, position.isFinite, (0...1).contains(position),
              !tried.contains(where: { abs($0 - position) < 1e-9 }) else {
            requested = nil
            return .rejected
        }
        attempts += 1
        tried.append(position)
        requested = position
        return .adjust(position)
    }

    mutating func begin(observed: Int) -> Decision {
        guard attempts == 0, observed == 100 else { requested = nil; return .rejected }
        return request(0.5)
    }

    mutating func observe(_ percent: Int) -> Decision {
        guard let position = requested, (64...100).contains(percent),
              percent != previousPercent,
              (position - previousPosition) * Double(percent - previousPercent) > 0 else {
            requested = nil
            return .rejected
        }
        requested = nil
        if percent == target { return .reached }
        if percent < target { low = max(low ?? position, position) }
        else { high = min(high ?? position, position) }
        let next: Double
        if let low, let high {
            guard low < high else { return .rejected }
            next = (low + high) / 2
        } else {
            next = min(1, max(0, position + Double(target - percent) / 36))
        }
        previousPosition = position
        previousPercent = percent
        return request(next)
    }
}
