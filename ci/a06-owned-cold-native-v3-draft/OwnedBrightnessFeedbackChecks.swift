import Foundation

@main struct OwnedBrightnessFeedbackChecks {
    static func requested(_ decision: OwnedBrightnessFeedback.Decision) -> Double {
        guard case .adjust(let value) = decision else { preconditionFailure("expected normal adjustment") }
        return value
    }
    static func close(_ a: Double, _ b: Double) { precondition(abs(a-b) < 1e-12) }
    static func main() {
        var actual = OwnedBrightnessFeedback()
        close(requested(actual.begin(observed: 100)), 0.5)
        close(requested(actual.observe(81)), 0.5 + 1.0/36.0)
        precondition(actual.observe(82) == .reached && actual.attempts == 2)
        precondition(actual.observe(82) == .rejected)
        var crossed = OwnedBrightnessFeedback()
        let lower = requested(crossed.begin(observed: 100))
        let upper = requested(crossed.observe(81))
        close(requested(crossed.observe(83)), (lower+upper)/2)
        precondition(crossed.observe(82) == .reached && crossed.attempts == 3)
        var wrong = OwnedBrightnessFeedback()
        precondition(wrong.begin(observed: 99) == .rejected)
        var stalled = OwnedBrightnessFeedback()
        _ = stalled.begin(observed: 100)
        precondition(stalled.observe(100) == .rejected)
        var reversed = OwnedBrightnessFeedback()
        _ = reversed.begin(observed: 100); _ = reversed.observe(81)
        precondition(reversed.observe(80) == .rejected)
        var invalid = OwnedBrightnessFeedback()
        _ = invalid.begin(observed: 100)
        precondition(invalid.observe(63) == .rejected)
        var capped = OwnedBrightnessFeedback()
        _ = capped.begin(observed: 100)
        _ = requested(capped.observe(78))
        _ = requested(capped.observe(79))
        _ = requested(capped.observe(80))
        precondition(capped.attempts == 4 && capped.observe(81) == .rejected)
        precondition(capped.observe(82) == .rejected)
        var duplicate = OwnedBrightnessFeedback()
        _ = duplicate.begin(observed: 100)
        precondition(duplicate.begin(observed: 100) == .rejected)
        precondition(duplicate.observe(82) == .rejected)
        print("A06_BRIGHTNESS_FEEDBACK_HOST_OK")
    }
}
