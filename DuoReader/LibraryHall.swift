import RealityKit
import UIKit

/// Geometry for fixed books in the rear galleries. Open backs face the wall.
private struct ArchiveMesh {
    var positions: [SIMD3<Float>] = []
    var normals: [SIMD3<Float>] = []
    var triangles: [UInt32] = []

    mutating func volume(x: Float, y: Float, z: Float, height: Float) {
        let r: Float = 0.036
        let a: SIMD3<Float> = [x-r,y,z], b: SIMD3<Float> = [x+r,y,z]
        let up: SIMD3<Float> = [0,height,0], rear: SIMD3<Float> = [0,0,-0.26]
        face([a, b, b+up, a+up], normal: [0,0,1])
        face([b, b+rear, b+rear+up, b+up], normal: [1,0,0])
        face([a+rear, a, a+up, a+rear+up], normal: [-1,0,0])
        face([a+up, b+up, b+up+rear, a+up+rear], normal: [0,1,0])
    }

    private mutating func face(_ points: [SIMD3<Float>], normal: SIMD3<Float>) {
        let i = UInt32(positions.count)
        positions += points
        normals += [normal, normal, normal, normal]
        triangles += [i, i+1, i+2, i, i+2, i+3]
    }

    @MainActor func resource() -> MeshResource? {
        var mesh = MeshDescriptor(name: "Archive")
        mesh.positions = .init(positions)
        mesh.normals = .init(normals)
        mesh.primitives = .triangles(triangles)
        return try? MeshResource.generate(from: [mesh])
    }
}

/// The architecture and the reading bay share the same world coordinates.
/// The central aisle stays clear along the full camera dolly and orbit.
@MainActor
enum LibraryHall {
    static func install(in root: Entity) {
        let hall = Entity()
        hall.name = "atrium"
        root.addChild(hall)
        let frame = SimpleMaterial(color: UIColor(red: 0.16, green: 0.21, blue: 0.26, alpha: 1),
                                   roughness: 0.48, isMetallic: true)
        let stone = SimpleMaterial(color: UIColor(red: 0.055, green: 0.084, blue: 0.12, alpha: 1),
                                   roughness: 0.75, isMetallic: false)
        let ice = UnlitMaterial(color: UIColor(red: 0.54, green: 0.82, blue: 0.91, alpha: 1))
        let amber = UnlitMaterial(color: UIColor(red: 0.94, green: 0.76, blue: 0.5, alpha: 1))
        let cube = MeshResource.generateBox(size: 1)
        func panel(_ center: SIMD3<Float>, _ size: SIMD3<Float>, _ material: RealityKit.Material) {
            let model = ModelEntity(mesh: cube, materials: [material])
            model.scale = size
            model.position = center
            hall.addChild(model)
        }

        // Three suspended frames intersect the stacks at different depths.
        // Their sight lines converge on the distant archive as the camera orbits.
        for tier in 0..<4 {
            let distance = Float(tier)
            let z: Float = -1.4 - 1.82 * distance
            let half: Float = 1.67 + distance * 0.34
            let y: Float = 1.63 + distance * 0.38
            panel([0, y, z], [half * 2, 0.10, 0.21], frame)
            panel([0, y - 0.055, z + 0.104], [half * 2, 0.015, 0.018], ice)
            for sign: Float in [-1, 1] {
                panel([sign * half, 1.85, z], [0.13, 5.6, 0.24], frame)
                panel([sign * (half - 0.065), 1.85, z + 0.125], [0.018, 5.6, 0.011], amber)
                panel([sign * 1.13, y + 0.80, z], [0.038, 1.56, 0.04], frame)
            }
        }

        // Batch the distant volumes by binding. Every volume has a front,
        // sides and top with different depth, even when the view moves sideways.
        let colors: [UIColor] = [
            UIColor(red: 0.31, green: 0.33, blue: 0.34, alpha: 1),
            UIColor(red: 0.17, green: 0.25, blue: 0.31, alpha: 1),
            UIColor(red: 0.43, green: 0.32, blue: 0.21, alpha: 1),
            UIColor(red: 0.11, green: 0.15, blue: 0.2, alpha: 1)
        ]
        var stacks = Array(repeating: ArchiveMesh(), count: colors.count)
        for level in 0..<12 {
            let y = Float(level) * 0.48 - 0.88
            let z = Float(-6.25) + Float(level % 3) * 0.15
            panel([0, y, z], [10.4, 0.046, 0.41], frame)
            if level.isMultiple(of: 3) {
                panel([0, y, z + 0.21], [10.4, 0.014, 0.015], amber)
            }
            for idx in -62...62 {
                let seed = (idx + 63) * 37 + 83 * level
                if seed % 19 == 4 { continue }
                let h = Float(0.32) + Float(seed % 7) * 0.018
                let x = Float(idx) * 0.082
                let d = z + 0.13 + Float(seed % 5) * 0.018
                let group = (seed + seed / 7) % colors.count
                stacks[group].volume(x: x, y: y + 0.025, z: d, height: h)
            }
        }
        for (i, stack) in stacks.enumerated() {
            guard let mesh = stack.resource() else { continue }
            let material = SimpleMaterial(color: colors[i], roughness: 0.68, isMetallic: false)
            hall.addChild(ModelEntity(mesh: mesh, materials: [material]))
        }

        panel([0, -1.03, -3.5], [13, 0.08, 10], stone)
        panel([0, 5.3, -2], [13, 0.14, 14], stone)
        panel([0, 2, -8.4], [13, 7, 0.18], stone)
        for i in -7...7 {
            let x = Float(i) * 0.76
            panel([x, 2, -8.18], [0.10, 6.3, 0.32], frame)
            if i.isMultiple(of: 2) {
                panel([x, 2, -8.0], [0.023, 5.7, 0.02], amber)
            }
        }
        for sign: Float in [-1, 1] {
            panel([sign * 5.9, 2, -2], [0.18, 6.4, 14], stone)
            // Cantilevered galleries with recessed strip lighting.
            for level in 0..<3 {
                let y = 1.30 + Float(level) * 1.55
                panel([sign * 4.25, y, -2], [3.3, 0.12, 12], frame)
                panel([sign * 2.61, y, -2], [0.035, 0.026, 12], ice)
                panel([sign * 2.69, y + 0.38, -2], [0.05, 0.04, 12], frame)
                if sign > 0 { panel([0, y, -6.9], [5.3, 0.12, 1.6], frame) }
            }
            for bay in 0..<8 {
                let z = 3.1 - Float(bay) * 1.48
                panel([sign * 2.83, 2.1, z], [0.15, 6.26, 0.18], frame)
                panel([sign * 2.748, 2.15, z], [0.018, 5.8, 0.024], ice)
                panel([sign * 1.42, 4.99, z], [2.84, 0.33, 0.15], frame)
            }
            panel([sign * 0.58, 5.06, -2], [0.16, 0.03, 12], ice)
        }
    }
}
