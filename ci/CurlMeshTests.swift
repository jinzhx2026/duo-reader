import Foundation
#if canImport(CoreGraphics)
import CoreGraphics
#endif

func testCurl() {
    precondition(MemoryLayout<CurlMesh.Vertex>.stride == 32)
    precondition(MemoryLayout<CurlMesh.Vertex>.offset(of: \.uv) == 16)
    let pair = ReadingWindow(count: 12, spread: true, anchor: 4)
    let slow = PageLanding(start: Date(), from: 0.42, projected: 0.5, window: pair)
    let fast = PageLanding(start: Date(), from: 0.42, projected: 0.9, window: pair, speed: 5)
    let cancel = PageLanding(start: Date(), from: 0.12, projected: 0.1, window: pair)
    precondition(cancel.landingIntensity(grip: 0.5) == 0)
    precondition(slow.landingIntensity(grip: 0) == slow.landingIntensity(grip: 1))
    precondition(slow.landingIntensity(grip: 0) < slow.landingIntensity(grip: 0.5))
    precondition(fast.landingIntensity(grip: 0.5) > slow.landingIntensity(grip: 0.5))
    precondition(fast.landingIntensity(grip: 0.5) < 0.54)
    let cols = CurlMesh.columns
    precondition(CurlMesh.indices.count == cols * CurlMesh.rows * 6)
    precondition(Set(CurlMesh.indices).count == CurlMesh.vertexCount)
    precondition(Int(CurlMesh.indices.max()!) < CurlMesh.vertexCount)
    let tall = ReaderLayout(size: CGSize(width: 669, height: 951),
                            division: CGRect(x: 0, y: 440, width: 669, height: 71), active: true)
    let layouts = [ReaderLayout(size: CGSize(width: 466, height: 678)),
                   ReaderLayout(size: CGSize(width: 951, height: 669)), tall]
    for layout in layouts {
        let axis = layout.stacked ? 1 : 0
        let spine: Float = layout.spread ? 0.5 : 0
        let width: Float = 1 - spine
        for step in 0...40 {
            for grab: CGFloat in [0.05, 0.5, 0.95] {
                let mesh = CurlMesh(progress: CGFloat(step) / 40, grab: grab, layout: layout)
                precondition(mesh.vertices.count == CurlMesh.vertexCount)
                precondition(mesh.shadow.count == 2 * (CurlMesh.rows + 1))
                precondition(mesh.shadow.allSatisfy { $0.x.isFinite && $0.y.isFinite })
                if step == 0 || step == 40 {
                    precondition(mesh.lift < 0.00001)
                } else { precondition(mesh.lift > 0) }
                for row in 0...CurlMesh.rows {
                    let base = row * (cols + 1)
                    let root = mesh.vertices[base].position
                    precondition(root[axis] == spine && root.z == 0)
                    for col in 1...cols {
                        let vertex = mesh.vertices[base + col]
                        let pos = vertex.position
                        let delta = pos - mesh.vertices[base + col - 1].position
                        let length = hypot(delta[axis] / width, delta.z)
                        precondition(abs(length - 1 / Float(cols)) < 0.00001)
                        precondition(pos.z >= 0 && pos.z <= 1 && pos.w.isFinite)
                        precondition(abs(vertex.uv[axis] + vertex.uv[axis + 2] - 1) < 0.00001)
                        if step == 0 || step == 40 {
                            let direction: Float = step == 0 ? 1 : -1
                            let expected = spine + width * direction * Float(col) / Float(cols)
                            precondition(abs(pos[axis] - expected) < 0.00001)
                            precondition(abs(pos.z) < 0.00001 && pos.w * direction > 0.99)
                        }
                    }
                }
            }
        }
    }
    let topTip = cols
    let bottomTip = CurlMesh.vertexCount - 1
    for layout in layouts {
        let axis = layout.stacked ? 1 : 0
        for back in [false, true] {
            func skew(_ grip: CGFloat) -> Float {
                let paper = CurlMesh(progress: 0.5, grab: grip, layout: layout, backward: back)
                return paper.vertices[topTip].position[axis] - paper.vertices[bottomTip].position[axis]
            }
            precondition(abs(skew(0.5)) < 0.0001)
            precondition(abs(skew(0) + skew(1)) < 0.0001)
            precondition(abs(skew(0)) > 0.06 && abs(skew(0)) < 0.34)
        }
    }
    // Perspective affects only raised rows and leaves the held row fixed.
    // Check the printed grid cannot fold over across the page height.
    for layout in layouts {
        let across = layout.stacked ? 0 : 1
        for back in [false, true] {
            for held in [0, CurlMesh.rows / 2, CurlMesh.rows] {
                for step in 0...20 {
                    let grip = CGFloat(held) / CGFloat(CurlMesh.rows)
                    let mesh = CurlMesh(progress: CGFloat(step) / 20, grab: grip, layout: layout, backward: back)
                    var displacement: Float = 0
                    for row in 0...CurlMesh.rows {
                        let v = Float(row) / Float(CurlMesh.rows)
                        for col in 0...cols {
                            let i = row * (cols + 1) + col
                            let p = mesh.vertices[i].position
                            let shift = p[across] - v
                            if row == held || p.z == 0 { precondition(abs(shift) < 0.00001) }
                            if row > 0 { precondition(p[across] > mesh.vertices[i - cols - 1].position[across]) }
                            precondition(abs(shift) < 0.05)
                            displacement = max(displacement, abs(shift))
                        }
                    }
                    if step == 10 { precondition(displacement > 0.001) }
                }
            }
        }
    }
    print("CurlMesh: 378 projected poses preserve grip, row order and resting paper")
    var touches = 0
    for layout in layouts {
        let axis = layout.stacked ? 1 : 0
        let length = layout.stacked ? layout.size.height : layout.size.width
        for backward in [false, true] {
            for corner: CGFloat in [0, 1] {
                let tip = corner == 0 ? topTip : bottomTip
                let other = corner == 0 ? bottomTip : topTip
                for fraction: CGFloat in [0.1, 0.2, 0.35, 0.5, 0.7, 0.9] {
                    let distance = length * fraction * (backward ? 1 : -1)
                    let delta = layout.stacked ? CGSize(width: 0, height: distance)
                                               : CGSize(width: distance, height: 0)
                    let amount = layout.dragProgress(delta)
                    let p = backward ? 1 + amount : amount
                    let mesh = CurlMesh(progress: p, grab: corner, layout: layout, backward: backward)
                    let x = mesh.vertices[tip].position[axis]
                    let otherX = mesh.vertices[other].position[axis]
                    precondition(backward ? x > otherX : x < otherX)
                    let touch = backward ? fraction : 1 - fraction
                    precondition(abs(CGFloat(x) - touch) * length < 0.25)
                    touches += 1
                }
            }
        }
    }
    for step in 0...40 {
        let q = Float(step) / 40
        let sheet = CurlMesh(progress: CGFloat(1 - q), grab: 0, layout: layouts[0], backward: true)
        precondition(abs(sheet.vertices[cols].position.x - q) < 0.0001)
        for i in 1...cols {
            let delta = sheet.vertices[i].position - sheet.vertices[i - 1].position
            precondition(abs(hypot(delta.x, delta.z) - 1 / Float(cols)) < 0.00001)
        }
        if step == 0 { precondition(sheet.vertices.allSatisfy { $0.position.x <= 0 }) }
    }
    let previous = CurlMesh(progress: 0, grab: 0, layout: layouts[0], backward: true)
    for v in previous.vertices {
        precondition(abs(v.position.x - v.uv.x) < 0.00001 && v.position.w > 0.99)
    }
    print("CurlMesh: both directions, both corners, \(touches) samples on cover and both fold axes passed")
    print("CurlMesh: 369 poses, UVs, fixed spine, arc lengths, depth and landing passed")
}
