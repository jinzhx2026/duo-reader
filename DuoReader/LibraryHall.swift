import RealityKit
import UIKit

/// Static geometry shares a mesh per material. No skybox or painted walls.
private struct ArchiveMesh {
    var positions: [SIMD3<Float>] = []
    var coordinates: [SIMD2<Float>] = []
    var normals: [SIMD3<Float>] = []
    var triangles: [UInt32] = []

    mutating func append(_ solid: ArchiveLattice.Solid, faceAxis axis: Int) {
        let c = solid.center, half = solid.size * 0.5
        var u = SIMD3<Float>.zero, v = SIMD3<Float>.zero
        let j = (axis + 1) % 3, k = (axis + 2) % 3
        if half[j] <= half[k] {
            u[j] = half[j]
            v[k] = half[k]
        } else {
            u[k] = -half[k]
            v[j] = half[j]
        }
        var n = SIMD3<Float>.zero
        n[axis] = 1
        let offset = n * half[axis]
        face(center: c + offset, u: u, v: v, normal: n)
        face(center: c - offset, u: -u, v: v, normal: -n)
    }

    private mutating func face(center c: SIMD3<Float>, u: SIMD3<Float>, v: SIMD3<Float>,
                               normal: SIMD3<Float>) {
        let i = UInt32(positions.count)
        positions += [c-u-v, c+u-v, c+u+v, c-u+v]
        coordinates += [[0, 0], [1, 0], [1, 1], [0, 1]]
        normals += [normal, normal, normal, normal]
        triangles += [i, i+1, i+2, i, i+2, i+3]
    }

    @MainActor func resource() -> MeshResource? {
        var mesh = MeshDescriptor(name: "Archive")
        mesh.positions = .init(positions)
        mesh.textureCoordinates = .init(coordinates)
        mesh.normals = .init(normals)
        mesh.primitives = .triangles(triangles)
        return try? MeshResource.generate(from: [mesh])
    }
}

@MainActor
enum LibraryHall {
    static func install(in root: Entity, bindings: [ArchiveBinding.Style]) {
        let hall = Entity()
        hall.name = "atrium"
        root.addChild(hall)
        let geometry = ArchiveLattice()
        let finishes = ArchiveLattice.Surface.allCases
        let edge = finishes.count
        let printStart = edge + 1
        var batches = Array(repeating: ArchiveMesh(), count: printStart + bindings.count)
        for (id, solid) in geometry.solids.enumerated() {
            var batch = solid.surface.rawValue
            // On the banks around the observer the page heads, spines and
            // boards have different grain, foil, and reflectance. Reuse the
            // same printed materials as the active books across all axes.
            let close = solid.isBook && simd_length_squared(solid.center) < 100
            for axis in 0..<3 {
                if close {
                    if solid.size[axis] == 0.29 {
                        batch = printStart + (id * 13 + solid.surface.rawValue) % bindings.count
                    } else if solid.size[axis] > 0.24 {
                        batch = edge
                    } else {
                        batch = solid.surface.rawValue
                    }
                }
                batches[batch].append(solid, faceAxis: axis)
            }
        }
        for index in batches.indices {
            guard let mesh = batches[index].resource() else { continue }
            let material: RealityKit.Material
            if index == edge {
                material = ArchiveBinding.paperEdge()
            } else if index >= printStart {
                material = bindings[index - printStart].print
            } else {
                material = finish(finishes[index])
            }
            hall.addChild(ModelEntity(mesh: mesh, materials: [material]))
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
