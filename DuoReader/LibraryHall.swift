import RealityKit
import UIKit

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
