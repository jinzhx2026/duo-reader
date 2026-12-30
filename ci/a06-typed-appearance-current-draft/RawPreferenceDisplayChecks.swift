import Foundation

// Dormant pure-value mirror of the held renderer normalization.
// Pins: LampSettings.swift 07c6a8a544dc6f88f1c625424c53848a4f078c66
// owned-appearance.patch 3abd5b84c3b622d89ada9334ed896a7e0179b76c
// recipe.json b2f3c89191f7ead07fa7d113d8ebf2bed13188b8
// RAW_PREFERENCE_PRESENTATION_BOUNDARY.review.md ace990fde9598fe647c5fb2cba8e7c81efa33d95
// Standalone only: swiftc -parse-as-library RawPreferenceDisplayChecks.swift
// then execute the isolated binary. Not compiled or executed here, no App/CI wiring.
private struct RawPreference {
    let points: Int
    let dim: Double
}

private struct DisplayProjection: Equatable {
    let points: Int
    let dim: Double
    init(_ raw: RawPreference) {
        points = min(24, max(16, raw.points))
        dim = raw.dim.isFinite ? min(0.36, max(0, raw.dim)) : 0
    }
    var sliderBrightness: Double { 1 - dim }
    var brightnessPercent: Int { Int((sliderBrightness * 100).rounded()) }
    var canDecrease: Bool { points > 16 }
    var canIncrease: Bool { points < 24 }
}

@main enum RawPreferenceDisplayChecks {
    static func main() {
        let cases: [(Int, Double, Int, Double, Int)] = [
            (15, .nan, 16, 0, 100),
            (25, .infinity, 24, 0, 100),
            (Int.min, -.infinity, 16, 0, 100),
            (Int.max, .greatestFiniteMagnitude, 24, 0.36, 64),
            (20, -0.1, 20, 0, 100),
            (20, 0.5, 20, 0.36, 64),
            (16, 0, 16, 0, 100),
            (21, 0.18, 21, 0.18, 82),
            (24, 0.36, 24, 0.36, 64)
        ]
        for (points, dim, expectedPoints, expectedDim, expectedPercent) in cases {
            let raw = RawPreference(points: points, dim: dim)
            let bits = raw.dim.bitPattern
            let display = DisplayProjection(raw)
            precondition(display.points == expectedPoints && display.dim == expectedDim)
            precondition(display.brightnessPercent == expectedPercent)
            precondition((0.64...1.0).contains(display.sliderBrightness))
            precondition(display.canDecrease == (expectedPoints > 16))
            precondition(display.canIncrease == (expectedPoints < 24))
            precondition(DisplayProjection(raw) == display)
            // Immutable synthetic value, not real settings persistence.
            precondition(raw.points == points && raw.dim.bitPattern == bits)
        }
        for points in 16...24 {
            for percent in 64...100 {
                let dim = min(0.36, 1 - Double(percent) / 100)
                let raw = RawPreference(points: points, dim: dim)
                let display = DisplayProjection(raw)
                precondition(display.points == points && display.dim == dim)
                precondition(display.brightnessPercent == percent)
            }
        }
        print("A06_RAW_PREFERENCE_DISPLAY_MIRROR_ONLY_OK")
    }
}
