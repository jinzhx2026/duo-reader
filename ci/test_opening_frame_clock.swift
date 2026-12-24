import Foundation

@main
enum OpeningFrameClockChecks {
    static func main() {
        let base = Date(timeIntervalSince1970: 1000)
        func time(_ seconds: Double) -> Date { base.addingTimeInterval(seconds) }
        func near(_ a: Double, _ b: Double) { precondition(abs(a-b) < 0.00001, "\(a) != \(b)") }

        // A healthy refresh rate runs at the unmodified speed.
        var smooth = OpeningFrameClock().at(base)
        for frame in 1...180 {
            let t = Double(frame) / 60
            smooth = smooth.at(time(t))
            near(smooth.elapsed, t)
        }

        // Reproduce the measured early stall, then check continued motion.
        var stalled = OpeningFrameClock().at(base).at(time(0.03)).at(time(0.98))
        near(stalled.elapsed, 0.65)
        stalled = stalled.at(time(1.405))
        near(stalled.elapsed, 0.75)
        near(stalled.at(time(1.405)).elapsed, 0.75)
        near(stalled.at(time(1.3)).elapsed, 0.75)
        stalled = stalled.at(time(1.422))
        near(stalled.elapsed, 0.767)
        for frame in 1...8 {
            stalled = stalled.at(time(1.422 + Double(frame) * 0.2))
        }
        precondition(stalled.elapsed >= 1.40)
        let before = stalled.elapsed
        near(stalled.at(time(4.022)).elapsed, before + 1.0)
        print("OpeningFrameClock normal speed and stall recovery passed")
    }
}
