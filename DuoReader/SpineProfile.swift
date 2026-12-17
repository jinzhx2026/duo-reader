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

/// Projected section of a flexible book folded back onto itself.
/// Radius is an optical measurement in points, bounded by the type margin.
struct ReturnBend {
    let radius, stack, bow, remaining: CGFloat
    init(width: CGFloat, depth: CGFloat, fold: CGFloat) {
        let d = min(1, max(0, depth))
        let f = min(1, max(0, fold))
        let budget = min(22, max(0, width) * 0.049)
        let thickness = d * f
        radius = budget * (0.06 + f * 0.025 + thickness * 0.78)
        stack = budget * (0.035 + 0.34 * thickness)
        bow = radius * (0.075 + 0.095 * thickness)
        remaining = budget * (0.055 + 0.40 * (1 - d))
    }

    // Orthographic projection of a quarter cylinder. The crown meets
    // the flat sheet tangentially. Both ends recede from the viewer.
    func setback(_ x: CGFloat) -> CGFloat {
        guard radius > 0 else { return 0 }
        let u = min(1, max(0, x / radius))
        return radius * 0.76 * (1 - sqrt(max(0, u * (2 - u))))
    }
}

/// Cross-section outside the printed rectangle during fold-back.
/// x is distance left of the joint. z is distance behind the top sheet.
struct WrappedSection {
    let radius: CGFloat
    let lines: Int
    init(width: CGFloat, depth: CGFloat, progress: CGFloat, limit: CGFloat) {
        let d = min(1, max(0, depth))
        let t = min(1, max(0, (progress - 0.32) / 0.6))
        let wrap = t * t * (3 - 2 * t)
        let cap = max(0, min(limit, width * 0.069))
        let board = min(cap, max(0, min(1.6, width * 0.007)))
        radius = (board + (cap - board) * d) * wrap
        lines = min(7, Int(max(0, radius - board) / 1.65))
    }

    func point(_ angle: CGFloat, layer: CGFloat = 1) -> (x: CGFloat, z: CGFloat) {
        let r = radius * layer
        return (r * sin(angle), radius - r * cos(angle))
    }
}
