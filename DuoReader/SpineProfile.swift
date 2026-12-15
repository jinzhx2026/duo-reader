import Foundation

/// Sawn end of a rounded-back case. The joint is flush with both boards.
/// s runs continuously along the wrapped title from left to right.
struct SpineProfile {
    let x, z, nx, nz, s: Float
    init(_ s: Float) {
        let a: Float = 1.16
        let t = (2 * s - 1) * a
        self.s = s
        x = sin(t) / (2 * sin(a))
        z = 0.18 * (cos(t) - cos(a)) / (1 - cos(a))
        let dx = cos(t) / (2 * sin(a))
        let dz = -0.18 * sin(t) / (1 - cos(a))
        let length = sqrt(dx * dx + dz * dz)
        nx = -dz / length
        nz = dx / length
    }
}
