import Foundation
#if canImport(simd)
import simd
#endif

/// All four galleries and the orthogonal banks stay in the archive frame.
/// Yaw is deliberately unbounded so there is no seam on a full turn.
struct ArchiveCourse: Equatable {
    var yaw: Float = 0.12
    var pitch: Float = 0.04
    var roll: Float = -0.18
    var zoom: Float = 0
    var approach: Float = 0
    var inspection: Float = 0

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
        let retreat = inspection * Self.ease(Float(time / 1.3))
        result.inspection -= retreat
        result.zoom *= 1 - retreat
        return result
    }

    /// Recede to the clear centre before crossing an intervening stack.
    private func transition(to index: Int, fraction f: Float, browsing: Bool) -> Self {
        let delta = Self.bearing(index) - yaw
        let shortest = atan2(sin(delta), cos(delta))
        let sameBay = abs(shortest) < 0.03
        let retreat = sameBay ? Float(0) : inspection * 0.28
        let t = Self.ease((f - retreat) / (0.76 - retreat))
        let push = Self.ease((f - 0.62) / 0.38)
        let staying = sameBay ? inspection : 0
        let source = (inspection - staying) * (1 - Self.ease(f / 0.28))
        let arriving = staying + (1 - staying) * push
        let move = browsing ? arriving : staying * (1 - t)
        let approach = browsing ? Float(0) : staying * t + (1 - staying) * push
        let z = zoom * (1 - t) + (browsing ? 0.34 * t : 0)
        return Self(yaw: yaw + shortest * t, pitch: pitch * (1 - t), roll: roll * (1 - t),
                    zoom: z, approach: approach, inspection: source + move)
    }

    func aimed(at index: Int, fraction: Float) -> Self {
        guard fraction > 0 else { return self }
        return transition(to: index, fraction: fraction, browsing: false)
    }

    func browsing(_ section: LibrarySection, fraction: Float) -> Self {
        transition(to: section.rawValue, fraction: fraction, browsing: true)
    }

    /// Short dolly and small off-axis angle show the shoulders of the
    /// books. Counter-translate the lens to keep the chosen spine in focus.
    struct Camera {
        let yaw, pitch, roll, fov: Float
        let position: SIMD3<Float>

        #if canImport(simd)
        /// Reproduce the view of a roll × tilt × spin archive by taking
        /// its inverse on the observer. The small local dolly is unchanged.
        var observerOrientation: simd_quatf {
            let tilt = simd_quatf(angle: pitch, axis: [1, 0, 0])
            let roll = simd_quatf(angle: self.roll, axis: [0, 0, 1])
            let spin = simd_quatf(angle: yaw, axis: [0, 1, 0])
            return (roll * tilt * spin).inverse
        }
        #endif
    }
    var camera: Camera {
        let side = -0.192 * inspection
        let elevation = -0.045 * inspection
        let d = approach + inspection
        let x = 0.30 * sin(yaw * 2 + 0.4) * (1 - d) - 4.20 * sin(side)
        let y = (-0.12 - 0.28 * zoom) * (1 - d) - 0.63 * approach - 0.855 * inspection
        let fov = 64 - 38 * zoom - 4 * approach
        return Camera(yaw: yaw + side, pitch: pitch + elevation, roll: roll, fov: fov,
                      position: [x, y, 0.22 - 3.05 * d])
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
        return Self(yaw: 2 * .pi, pitch: 0, roll: -0.39 * (1 - close),
                    zoom: 0.34 * close, inspection: close)
    }
}
