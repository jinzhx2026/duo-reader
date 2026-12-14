import RealityKit
import UIKit

/// Static geometry shares a mesh per material. No skybox or painted walls.
private struct ArchiveMesh {
    var positions: [SIMD3<Float>] = []
    var normals: [SIMD3<Float>] = []
    var triangles: [UInt32] = []

    mutating func append(_ solid: ArchiveLattice.Solid) {
        let c = solid.center, half = solid.size * 0.5
        for axis in 0..<3 {
            var u = SIMD3<Float>.zero, v = SIMD3<Float>.zero
            let j = (axis + 1) % 3, k = (axis + 2) % 3
            u[j] = half[j]
            v[k] = half[k]
            var n = SIMD3<Float>.zero
            n[axis] = 1
            let offset = n * half[axis]
            face(center: c + offset, u: u, v: v, normal: n)
            face(center: c - offset, u: v, v: u, normal: -n)
        }
    }

    private mutating func face(center c: SIMD3<Float>, u: SIMD3<Float>, v: SIMD3<Float>,
                               normal: SIMD3<Float>) {
        let i = UInt32(positions.count)
        positions += [c-u-v, c+u-v, c+u+v, c-u+v]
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

@MainActor
enum LibraryHall {
    static func install(in root: Entity) {
        let hall = Entity()
        hall.name = "atrium"
        root.addChild(hall)
        let geometry = ArchiveLattice()
        var batches = Array(repeating: ArchiveMesh(), count: ArchiveLattice.Surface.allCases.count)
        for solid in geometry.solids { batches[solid.surface.rawValue].append(solid) }
        for surface in ArchiveLattice.Surface.allCases {
            guard let mesh = batches[surface.rawValue].resource() else { continue }
            let model = ModelEntity(mesh: mesh, materials: [finish(surface)])
            hall.addChild(model)
        }
    }

    private static func finish(_ surface: ArchiveLattice.Surface) -> RealityKit.Material {
        switch surface {
        case .distant: return UnlitMaterial(color: UIColor(red: 0.105, green: 0.122, blue: 0.15, alpha: 1))
        case .recess: return UnlitMaterial(color: UIColor(red: 0.043, green: 0.059, blue: 0.081, alpha: 1))
        case .patina: return UnlitMaterial(color: UIColor(red: 0.51, green: 0.40, blue: 0.26, alpha: 1))
        case .twilight: return UnlitMaterial(color: UIColor(red: 0.32, green: 0.46, blue: 0.56, alpha: 1))
        case .filament: return UnlitMaterial(color: UIColor(red: 1, green: 0.94, blue: 0.79, alpha: 1))
        case .ice: return UnlitMaterial(color: UIColor(red: 0.35, green: 0.61, blue: 0.76, alpha: 1))
        case .amber: return UnlitMaterial(color: UIColor(red: 0.94, green: 0.64, blue: 0.32, alpha: 1))
        default: break
        }
        let rgb: SIMD3<Float>
        switch surface {
        case .steel: rgb = [0.24, 0.26, 0.29]
        case .bronze: rgb = [0.40, 0.28, 0.16]
        case .paper: rgb = [0.50, 0.44, 0.35]
        case .slate: rgb = [0.08, 0.11, 0.14]
        case .pearl: rgb = [0.74, 0.71, 0.62]
        default: rgb = [0.02, 0.022, 0.028]
        }
        let color = UIColor(red: CGFloat(rgb.x), green: CGFloat(rgb.y), blue: CGFloat(rgb.z), alpha: 1)
        return SimpleMaterial(color: color, roughness: 0.38, isMetallic: surface == .steel || surface == .bronze)
    }
}
