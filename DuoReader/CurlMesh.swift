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
        // A return spans one width from the stack to the fore-edge.
        let p = Float(max(0, min(1, pull ? 1 - progress : progress)))
        let wave = max(0, sin(Float.pi * p))
        let finger = min(1, max(0, Float(grab)))
        let corner = abs(2 * finger - 1)
        let curlLength = Float.pi * (0.225 - 0.023 * corner) * pow(wave, 0.74)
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

        // Project height across the sheet around the held row. Along the
        // drag axis the tip must remain under the finger. The unprojected
        // coordinates still determine texture sampling and the floor shadow.
        let parallax = Float(min(0.105, max(0.045, 0.125 * layout.turnLength / max(1, layout.crossLength))))
        for r in 0...Self.rows {
            let v = Float(r) / Float(Self.rows)
            // Delay rows away from the fingertip on either corner. Reverse the
            // delay on a back turn so the grabbed row leads in both directions.
            func apparentRow(_ height: Float) -> Float {
                v + (v - finger) * (parallax * height / (1 - parallax * height))
            }
            let distance = abs(finger - v)
            // A broad central lift has little twist. Corner drag produces
            // a diagonal fold, relaxing as the page settles onto the block.
            // Smooth the transition through the contact patch. Absolute distance
            // alone would give the free edge a sharp V at an interior grip.
            let rounded = (sqrt(distance * distance + 0.0225) - 0.15) / 0.8611874
            let local = rounded * (1.25 - 0.25 * rounded)
            let delay = wave * (0.026 * distance * distance + 0.112 * corner * local)
            if pull {
                // Integrate from the held fore-edge back toward the stack.
                // The unexposed length stays left of the book clip. Keep
                // every segment inextensible, including during a reversal.
                let tip = max(0, p - delay)
                let height = max(0, sin(.pi * tip)) * (0.099 + 0.024 * corner)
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
                    points.append(Vertex(position: SIMD4(x, apparentRow(z), z, dx / ds), uv: SIMD4(1-u, v, u, v)))
                }
                points[start...].reverse()
                peak = max(peak, height)
                near.append(point(0, v))
                far.append(point(projected, v))
                left.append(point(0, v))
                right.append(point(tip, v))
                continue
            }
            let radiusScale = 1 - 0.12 * corner * wave * (1 - local)
            let center = 1 - p + (backward ? -delay : delay)
            let arc = max(0.0001, min(curlLength * radiusScale, 2 * min(center, 1 - center)))
            let start = center - arc / 2
            func angle(_ s: Float) -> Float {
                if p == 0 { return 0 }
                if p == 1 { return .pi }
                if s <= start { return 0 }
                if s >= start + arc { return .pi }
                let t = (s - start) / arc
                return .pi * (0.58 * t + 0.42 * t * t * (3 - 2 * t))
            }
            var x: Float = 0, z: Float = 0, maxX: Float = 0, crest: Float = 0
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
                    if x > maxX { maxX = x; crest = z }
                    // Project the raised arc onto the stationary paper. The
                    // bound edge stays in contact and casts no displaced shade.
                    let projected = x + z * 0.32
                    low = min(low, projected)
                    high = max(high, projected)
                }
                let xy = screen(x, apparentRow(z))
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
            left.append(point(min(0, x), x < 0 ? apparentRow(z) : v))
            right.append(point(maxX, apparentRow(crest)))
        }
        shadow = near + far.reversed()
        lift = CGFloat(peak)
        vertices = points
        silhouette = left + right.reversed()
    }
}
