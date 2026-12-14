import Foundation

/// All four book galleries and the orthogonal banks share one moving frame.
/// Yaw is deliberately unbounded so there is no seam on a full turn.
struct ArchiveCourse: Equatable {
    var yaw: Float = 0.12
    var pitch: Float = 0.04
    var roll: Float = -0.18
    var zoom: Float = 0
    var approach: Float = 0

    static func bearing(_ index: Int) -> Float { Float(index) * .pi / 2 }

    private static func ease(_ x: Float) -> Float {
        let t = min(1, max(0, x))
        return t * t * (3 - 2 * t)
    }

    static func entrance(_ time: TimeInterval) -> Self {
        let t = 1 - ease(Float((time - 0.76) / 2.28))
        return Self(yaw: 0.12 - t * 1.95, pitch: 0.04 + t * 0.82,
                    roll: -0.18 - 0.74 * t, zoom: 0)
    }

    func rotating(for time: TimeInterval) -> Self {
        // Linger near a gallery, then reveal the junction and the next bank.
        let phase = Float(max(0, time)) * 0.128
        let turn = phase - 0.13 * sin(4 * phase)
        var result = self
        result.yaw += turn
        result.pitch += 0.16 * sin(turn * 2)
        result.roll += 0.24 * sin(turn * 1.4)
        return result
    }

    func aimed(at index: Int, fraction: Float) -> Self {
        let angle = Self.bearing(index) - yaw
        let shortest = atan2(sin(angle), cos(angle))
        let t = Self.ease(fraction / 0.83)
        let push = Self.ease((fraction - 0.64) / 0.36)
        return Self(yaw: yaw + shortest * t, pitch: pitch * (1 - t),
                    roll: roll * (1 - t), zoom: zoom * (1 - t), approach: push)
    }

    /// Browsing stops far enough back to read the plaque and adjacent books.
    /// Preserve the current turn count so a second choice never unwinds it.
    func browsing(_ section: LibrarySection, fraction: Float) -> Self {
        let angle = Self.bearing(section.rawValue) - yaw
        let t = Self.ease(fraction)
        return Self(yaw: yaw + atan2(sin(angle), cos(angle)) * t,
                    pitch: pitch + (0.055 - pitch) * t, roll: roll * (1 - t),
                    zoom: zoom + (0.64 - zoom) * t)
    }

    static func demonstration(_ time: TimeInterval) -> Self {
        let t = Float(time)
        if t < 4 {
            let angle = t * .pi / 2
            return Self(yaw: angle, pitch: 0.33 * sin(2 * angle), roll: -0.39 * cos(angle))
        } else if t < 6 {
            let turn = (t - 4) * .pi
            return Self(yaw: 2 * .pi, pitch: 1.48 * sin(turn),
                        roll: -0.39 * cos(turn))
        }
        let close = ease(t - 6) - ease(t - 7)
        return Self(yaw: 2 * .pi, pitch: 0.11 * close,
                    roll: -0.39 * (1 - close), zoom: close)
    }
}
