import Foundation
#if canImport(CoreGraphics)
import CoreGraphics
#endif

/// A single sheet, with vertices shared along every face boundary. Positions
/// and UVs are normalized, so neither the display scale nor the fold axis
/// changes the paper length. Keep the two float4 fields in sync with Paper.metal.
struct CurlMesh {
    struct Vertex {
        let position: SIMD4<Float> // viewport x/y, height in page widths, facing
        let uv: SIMD4<Float>       // printed front xy, printed reverse zw
    }

    static let columns = 96
    static let rows = 48
    static let vertexCount = (columns + 1) * (rows + 1)
    static let indices: [UInt16] = {
        var result = [UInt16]()
        let stride = UInt16(columns + 1)
        for r in 0..<rows {
            for c in 0..<columns {
                let a = UInt16(r * (columns + 1) + c)
                result += [a, a + stride, a + 1, a + 1, a + stride, a + stride + 1]
            }
        }
        return result
    }()

    let vertices: [Vertex]
    let silhouette: [CGPoint]
    let shadow: [CGPoint]
    let lift: CGFloat

    init(progress: CGFloat, grab: CGFloat, layout: ReaderLayout, backward: Bool = false) {
        let pull = backward && !layout.spread
        // Single-page drag distances are measured in half units. The
        // previous leaf reaches its full width after one screen of travel.
        let p = Float(max(0, min(1, pull ? 2 * (1 - progress) : progress)))
        let wave = max(0, sin(Float.pi * p))
        let curlLength = Float.pi * 0.17 * pow(wave, 0.7)
        let ds = 1 / Float(Self.columns)
        let stacked = layout.stacked
        var points = [Vertex]()
        points.reserveCapacity(Self.vertexCount)
        var left = [CGPoint](), right = [CGPoint]()

        var near = [CGPoint](), far = [CGPoint]()
        var peak: Float = 0
        let axis = Float(layout.spine / max(1, layout.extent))
        func screen(_ x: Float, _ v: Float) -> SIMD2<Float> {
            // Both endpoints follow the actual division, even in a window
            // whose fold isn't exactly at the geometric midpoint.
            let u = layout.spread ? axis + x * (x < 0 ? axis : (1 - axis)) : x
            return stacked ? SIMD2(v, u) : SIMD2(u, v)
        }
        func point(_ x: Float, _ v: Float) -> CGPoint {
            let xy = screen(x, v)
            return CGPoint(x: CGFloat(xy.x) * layout.size.width, y: CGFloat(xy.y) * layout.size.height)
        }

        for r in 0...Self.rows {
            let v = Float(r) / Float(Self.rows)
            // Delay rows away from the fingertip on either corner. Reverse the
            // delay on a back turn so the grabbed row leads in both directions.
            let finger = min(1, max(0, Float(grab)))
            let distance = abs(finger - v)
            let corner = abs(2 * finger - 1)
            // A corner pull gradually engages neighbouring rows. The far
            // corner lags most at lift-off, then catches up before landing.
            let local = distance * (2 - distance)
            let delay = wave * (0.19 * distance * distance + 0.105 * corner * local)
            if pull {
                // Integrate from the held fore-edge back toward the stack.
                // The unexposed length stays left of the book clip. Keep
                // every segment inextensible, including during a reversal.
                let tip = max(0, p - delay)
                let height = max(0, sin(.pi * tip)) * (0.13 + 0.04 * corner)
                let start = points.count
                var x = tip, z: Float = 0
                var projected = tip
                for c in 0...Self.columns {
                    let u = Float(c) * ds
                    let nextZ: Float = c == Self.columns ? 0 : height * sin(.pi * u)
                    let dz = nextZ - z
                    let dx = sqrt(max(0, ds * ds - dz * dz))
                    if c > 0 { x -= dx }
                    z = nextZ
                    projected = max(projected, x + 0.32 * z)
                    points.append(Vertex(position: SIMD4(x, v, z, dx / ds), uv: SIMD4(1-u, v, u, v)))
                }
                points[start...].reverse()
                peak = max(peak, height)
                near.append(point(0, v))
                far.append(point(projected, v))
                left.append(point(0, v))
                right.append(point(tip, v))
                continue
            }
            let radiusScale = 1 - 0.25 * corner * wave * (1 - local)
            let center = 1 - p + (backward ? -delay : delay)
            let arc = max(0.0001, min(curlLength * radiusScale, 2 * min(center, 1 - center)))
            let start = center - arc / 2
            func angle(_ s: Float) -> Float {
                if p == 0 { return 0 }
                if p == 1 { return .pi }
                if s <= start { return 0 }
                if s >= start + arc { return .pi }
                let t = (s - start) / arc
                return .pi * t * t * (3 - 2 * t)
            }
            var x: Float = 0, z: Float = 0, maxX: Float = 0
            var low: Float = 0, high: Float = 0
            for c in 0...Self.columns {
                let s = Float(c) * ds
                if c > 0 {
                    let theta = angle(s - ds / 2)
                    // Only the curved band needs trigonometry. The flat
                    // lengths on either side run parallel to the paper.
                    if theta == 0 { x += ds }
                    else if theta == .pi { x -= ds }
                    else {
                        x += cos(theta) * ds
                        z += sin(theta) * ds
                    }
                    maxX = max(maxX, x)
                    // Project the raised arc onto the stationary paper. The
                    // bound edge stays in contact and casts no displaced shade.
                    let projected = x + z * 0.32
                    low = min(low, projected)
                    high = max(high, projected)
                }
                let xy = screen(x, v)
                let normal = angle(s)
                let facing: Float = normal == 0 ? 1 : (normal == .pi ? -1 : cos(normal))
                let pos = SIMD4(xy.x, xy.y, z, facing)
                let printX = s
                let uv = stacked ? SIMD4(v, s, v, 1 - s) : SIMD4(printX, v, 1 - printX, v)
                points.append(Vertex(position: pos, uv: uv))
            }
            peak = max(peak, z)
            near.append(point(low, v))
            far.append(point(high, v))
            left.append(point(min(0, x), v))
            right.append(point(maxX, v))
        }
        shadow = near + far.reversed()
        lift = CGFloat(peak)
        vertices = points
        silhouette = left + right.reversed()
    }
}
