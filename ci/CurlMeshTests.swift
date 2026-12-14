import Foundation

func testCurl() {
    precondition(MemoryLayout<CurlMesh.Vertex>.stride == 32)
    precondition(MemoryLayout<CurlMesh.Vertex>.offset(of: \.uv) == 16)
    let cols = CurlMesh.columns
    precondition(CurlMesh.indices.count == cols * CurlMesh.rows * 6)
    precondition(Set(CurlMesh.indices).count == CurlMesh.vertexCount)
    precondition(Int(CurlMesh.indices.max()!) < CurlMesh.vertexCount)
    let tall = ReaderLayout(size: CGSize(width: 669, height: 951),
                            division: CGRect(x: 0, y: 440, width: 669, height: 71), active: true)
    let layouts = [ReaderLayout(size: CGSize(width: 466, height: 852)),
                   ReaderLayout(size: CGSize(width: 951, height: 669)), tall]
    for layout in layouts {
        let axis = layout.stacked ? 1 : 0
        let spine: Float = layout.spread ? 0.5 : 0
        let width: Float = 1 - spine
        for step in 0...40 {
            for grab: CGFloat in [0.05, 0.5, 0.95] {
                let mesh = CurlMesh(progress: CGFloat(step) / 40, grab: grab, layout: layout)
                precondition(mesh.vertices.count == CurlMesh.vertexCount)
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
    print("CurlMesh: 369 poses, UVs, fixed spine, arc lengths, depth and landing passed")
}
