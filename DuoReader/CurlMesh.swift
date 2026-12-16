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

    init(progress: CGFloat, grab: CGFloat, layout: ReaderLayout, backward: Bool = false) {
        let mirrored = backward && !layout.spread
        let p = Float(max(0, min(1, mirrored ? 1 - progress : progress)))
        let wave = max(0, sin(Float.pi * p))
        let curlLength = Float.pi * 0.17 * pow(wave, 0.7)
        let ds = 1 / Float(Self.columns)
        let stacked = layout.stacked
        var points = [Vertex]()
        points.reserveCapacity(Self.vertexCount)
        var left = [CGPoint](), right = [CGPoint]()

        let axis = Float(layout.spine / max(1, layout.extent))
        func screen(_ x: Float, _ v: Float) -> SIMD2<Float> {
            // Both endpoints follow the actual division, even in a window
            // whose fold isn't exactly at the geometric midpoint.
            let u = layout.spread ? axis + x * (x < 0 ? axis : (1 - axis)) : (mirrored ? 1 - x : x)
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
            let distance = abs(Float(grab) - v)
            let delay = 0.20 * wave * distance * distance
            let center = 1 - p + (backward && !mirrored ? -delay : delay)
            let arc = max(0.0001, min(curlLength, 2 * min(center, 1 - center)))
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
                }
                let xy = screen(x, v)
                let normal = angle(s)
                let facing: Float = normal == 0 ? 1 : (normal == .pi ? -1 : cos(normal))
                let pos = SIMD4(xy.x, xy.y, z, facing)
                let printX = mirrored ? 1 - s : s
                let uv = stacked ? SIMD4(v, s, v, 1 - s) : SIMD4(printX, v, 1 - printX, v)
                points.append(Vertex(position: pos, uv: uv))
            }
            left.append(point(min(0, x), v))
            right.append(point(maxX, v))
        }
        vertices = points
        silhouette = left + right.reversed()
    }
}
