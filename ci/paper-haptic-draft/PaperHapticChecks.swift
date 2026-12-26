import Foundation
#if canImport(CoreGraphics)
import CoreGraphics
#endif

@main struct PaperHapticChecks {
    static func near(_ a: Double, _ b: Double) {
        precondition(abs(a - b) < 0.000001, "expected \(a) ≈ \(b)")
    }
    static func main() {
        let sameClock = Date(timeIntervalSince1970: 100)
        for spread in [false, true] {
            let window = ReadingWindow(count: 12, spread: spread, anchor: 4)
            for sign: CGFloat in [-1, 1] {
                for drag: CGFloat in [0.2, 0.42, 0.85, 0.99, 1] {
                    let slow = PageLanding(start: sameClock, from: sign * drag, projected: sign * 0.95,
                                           window: window, speed: 0, grip: 0.5)
                    let fast = PageLanding(start: sameClock, from: sign * drag, projected: sign * 0.95,
                                           window: window, speed: sign * 5, grip: 0.5)
                    let retreat = PageLanding(start: sameClock, from: sign * drag, projected: sign * 0.95,
                                              window: window, speed: -sign * 5, grip: 0.5)
                    let cancel = PageLanding(start: sameClock, from: sign * drag, projected: 0,
                                             window: window, speed: sign * 5, grip: 0.5)
                    precondition(slow.target != nil && fast.target == slow.target)
                    precondition(slow.id != fast.id && slow.start == fast.start)
                    near(slow.landingIntensity(grip: 0.5), 0.39)
                    near(fast.landingIntensity(grip: 0.5), 0.53)
                    near(retreat.landingIntensity(grip: 0.5), 0.39)
                    near(fast.landingIntensity(grip: 0), 0.38)
                    near(fast.landingIntensity(grip: 1), 0.38)
                    near(cancel.landingIntensity(grip: 0.5), 0)
                    near(fast.landingIntensity(grip: -.infinity), 0.53)
                    near(fast.landingIntensity(grip: .nan), 0.53)
                    near(fast.landingIntensity(grip: -20), 0.38)
                    near(fast.landingIntensity(grip: 20), 0.38)
                    // Exact endpoints and zero terminal overshoot remain.
                    near(Double(fast.progress(at: sameClock)), Double(sign * drag))
                    near(Double(fast.progress(at: sameClock.addingTimeInterval(fast.duration + 1))), Double(sign))
                    let a = PageImpact.idle.committing(fast, reduced: false, quiet: false)
                    let b = a.committing(fast, reduced: false, quiet: false)
                    precondition(a.sequence != b.sequence && a.intensity == b.intensity)
                    near(a.feedbackIntensity(after: .idle, reduced: false, quiet: false)!, 0.53)
                    near(b.feedbackIntensity(after: a, reduced: false, quiet: false)!, 0.53)
                    precondition(a.feedbackIntensity(after: a, reduced: false, quiet: false) == nil)
                    precondition(a.feedbackIntensity(after: .idle, reduced: true, quiet: false) == nil)
                    precondition(a.feedbackIntensity(after: .idle, reduced: false, quiet: true) == nil)
                    precondition(a.committing(cancel, reduced: false, quiet: false) == a)
                    precondition(a.committing(fast, reduced: true, quiet: false) == a)
                    precondition(a.committing(fast, reduced: false, quiet: true) == a)
                }
            }
        }
        let front = ReadingWindow(count: 12, spread: false, anchor: 0)
        let boundary = PageLanding(start: sameClock, from: -0.8, projected: -1, window: front, speed: -9)
        precondition(boundary.target == nil && PageImpact.idle.committing(boundary, reduced: false, quiet: false) == .idle)
        let bad = PageLanding(start: sameClock, from: 0.4, projected: 1, window: front, speed: .nan, grip: .nan)
        near(bad.landingIntensity(grip: bad.releaseGrip), 0.39)
        let phone = ReaderLayout(size: CGSize(width: 466, height: 678))
        let start = CGPoint(x: 460, y: 0)
        near(Double(PageLanding.grip(start: start, translation: .zero, format: phone, pickup: nil)), 0)
        let released = PageLanding.grip(start: start, translation: CGSize(width: -120, height: 64), format: phone, pickup: nil)
        precondition(released > 0)
        let pickup = TurnPickup(amount: 0.3, origin: CGSize(width: -120, height: 64), corner: 0.8)
        near(Double(PageLanding.grip(start: start, translation: pickup.origin, format: phone, pickup: pickup)), 0.8)
        print("B08 pure paper impact: direction, full/partial release, corner/center, quiet/reduced, cancel and repeat passed")
    }
}
