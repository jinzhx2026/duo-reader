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

    /// Sweep a square section along a line in world space. Tiny overlaps
    /// close the seam between adjacent facets of a curved rail.
    mutating func append(_ rod: GalleryLandmark.Rod) {
        let center = (rod.a + rod.b) * 0.5
        let d = simd_normalize(rod.b - rod.a)
        let axis: SIMD3<Float> = abs(d.y) < 0.88 ? [0, 1, 0] : [1, 0, 0]
        let i = simd_normalize(simd_cross(axis, d))
        let j = simd_cross(d, i)
        let u = i * (rod.width * 0.5)
        let v = j * (rod.width * 0.5)
        let w = (rod.b - rod.a) * 0.5 + d * (rod.width * 0.08)
        face(center: center + w, u: u, v: v, normal: d)
        face(center: center - w, u: -u, v: v, normal: -d)
        face(center: center + u, u: v, v: w, normal: i)
        face(center: center - u, u: -v, v: w, normal: -i)
        face(center: center + v, u: w, v: u, normal: j)
        face(center: center - v, u: -w, v: u, normal: -j)
    }

    private mutating func face(center c: SIMD3<Float>, u: SIMD3<Float>, v: SIMD3<Float>,
                               normal: SIMD3<Float>) {
        let i = UInt32(positions.count)
        // Write the four vertices and two triangles directly, in winding order.
        positions.append(c-u-v)
        positions.append(c+u-v)
        positions.append(c+u+v)
        positions.append(c-u+v)
        coordinates.append([0, 0])
        coordinates.append([1, 0])
        coordinates.append([1, 1])
        coordinates.append([0, 1])
        normals.append(normal)
        normals.append(normal)
        normals.append(normal)
        normals.append(normal)
        triangles.append(i)
        triangles.append(i+1)
        triangles.append(i+2)
        triangles.append(i)
        triangles.append(i+2)
        triangles.append(i+3)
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
    /// A continuous rolled cap carries one contact map in real shelf
    /// coordinates. All four galleries share the profile and brushed finish.
    struct Ledge {
        private let cap: MeshResource
        private let core: MeshResource
        private let metal: PhysicallyBasedMaterial

        @MainActor init() {
            let w = ArchiveLattice.pitch
            let d = GalleryPacking.Ledge.depth
            core = .generateBox(size: [w, 0.033, d], cornerRadius: 0.001)
            // Roll both outer edges down onto the core. Leave the middle
            // flat and flush with the feet of the books and the lamp.
            let half = d * 0.5
            let edge: Float = 0.004
            let profile: [(Float, Float)] = [
                (half, 0), (half - 0.0012, 0.0028), (half - edge, edge),
                (-half + edge, edge), (-half + 0.0012, 0.0028), (-half, 0)
            ]
            var points = [SIMD3<Float>](), normals = [SIMD3<Float>]()
            var uv = [SIMD2<Float>](), indices = [UInt32]()
            for i in profile.indices.dropFirst() {
                let (z0, h0) = profile[i-1], (z1, h1) = profile[i]
                let n = simd_normalize(SIMD3<Float>(0, z0 - z1, h1 - h0))
                let base = UInt32(points.count)
                for (z, h) in [profile[i-1], profile[i]] {
                    for side: Float in [-1, 1] {
                        points.append([side * w / 2, h, z])
                        uv.append([(side + 1) / 2, 0.5 - z / d])
                        normals.append(n)
                    }
                }
                indices += [base,base+1,base+2,base+2,base+1,base+3]
            }
            var mesh = MeshDescriptor(name: "Rolled ledge")
            mesh.positions = .init(points)
            mesh.normals = .init(normals)
            mesh.textureCoordinates = .init(uv)
            mesh.primitives = .triangles(indices)
            cap = (try? MeshResource.generate(from: [mesh])) ?? .generateBox(size: [w, edge, d])
            var finish = PhysicallyBasedMaterial()
            finish.baseColor = .init(tint: UIColor(red: 0.145, green: 0.12, blue: 0.096, alpha: 1))
            finish.metallic = .init(floatLiteral: 0.38)
            finish.specular = .init(floatLiteral: 0.19)
            finish.roughness = .init(floatLiteral: 0.64)
            // Irregular longitudinal grinding marks modulate the breadth of
            // the reflection. The metal has no painted specular highlight.
            var state: UInt32 = 1731
            var grain = [UInt8]()
            for _ in 0..<512 {
                state = state &* 1664525 &+ 1013904223
                let line = 134 + Int(state >> 27)
                for _ in 0..<64 {
                    state = state &* 1664525 &+ 1013904223
                    grain.append(UInt8(line + Int(state >> 28)))
                }
            }
            if let texture = ArchiveBinding.scalar(grain, width: 64, height: 512) {
                finish.roughness = .init(scale: 1, texture: .init(texture))
            }
            metal = finish
        }

        @MainActor func make(row: GalleryPacking, occupiedOnly: Bool = false) -> Entity {
            let body = ModelEntity(mesh: core, materials: [metal])
            typealias Map = GalleryPacking.Ledge
            var top = metal
            if !occupiedOnly, let map = ArchiveBinding.scalar(Map(row: row).visibility, width: Map.width, height: Map.height) {
                top.ambientOcclusion = .init(texture: .init(map))
            }
            let lip = ModelEntity(mesh: cap, materials: [top])
            lip.position.y = 0.0165
            body.addChild(lip)
            return body
        }
    }

    static func install(in root: Entity, bindings: [ArchiveBinding.Style], tiers: Int = 8) {
        let hall = Entity()
        hall.name = "atrium"
        root.addChild(hall)
        let count = min(8, max(1, tiers))
        #if targetEnvironment(simulator)
        ArchiveAudit.mark("atrium-lattice")
        #endif
        let geometry = ArchiveLattice(tiers: count, includePlaceholderBooks: false)
        #if targetEnvironment(simulator)
        ArchiveAudit.mark("atrium-setup")
        #endif
        let stamp = Entity()
        stamp.name = "tiers-\(count)"
        hall.addChild(stamp)
        let finishes = ArchiveLattice.Surface.allCases
        var batches = Array(repeating: ArchiveMesh(), count: finishes.count)
        // Only real editions occupy the ledges. Keep the luminous structure and landmarks.
        #if targetEnvironment(simulator)
        ArchiveAudit.mark("atrium-faces")
        #endif
        for solid in geometry.solids where !solid.isBook {
            for axis in 0..<3 { batches[solid.surface.rawValue].append(solid, faceAxis: axis) }
        }
        #if targetEnvironment(simulator)
        ArchiveAudit.mark("atrium-chart-panels")
        #endif
        var chart = ArchiveMesh()
        chart.chartPanels(tiers: count)
        #if targetEnvironment(simulator)
        ArchiveAudit.mark("atrium-chart-mesh")
        #endif
        if let mesh = chart.resource() {
            #if targetEnvironment(simulator)
            ArchiveAudit.mark("atrium-chart-material")
            let chartMaterial = chartFinish()
            ArchiveAudit.mark("atrium-chart-entity")
            hall.addChild(ModelEntity(mesh: mesh, materials: [chartMaterial]))
            #else
            hall.addChild(ModelEntity(mesh: mesh, materials: [chartFinish()]))
            #endif
        }
        // Reuse material batches, with no per-frame rebuild or independent
        // overlay. Real bindings in front can occlude the distant exhibits.
        #if targetEnvironment(simulator)
        ArchiveAudit.mark("atrium-landmarks")
        #endif
        for section in LibrarySection.allCases {
            for rod in GalleryLandmark(section).rods {
                batches[rod.finish.rawValue].append(rod)
            }
        }
        #if targetEnvironment(simulator)
        ArchiveAudit.mark("atrium-batch-start")
        #endif
        for index in batches.indices {
            #if targetEnvironment(simulator)
            ArchiveAudit.mark("atrium-mesh-\(index)")
            #endif
            guard let mesh = batches[index].resource() else { continue }
            #if targetEnvironment(simulator)
            ArchiveAudit.mark("atrium-material-\(index)")
            #endif
            let material = finish(finishes[index])
            #if targetEnvironment(simulator)
            ArchiveAudit.mark("atrium-entity-\(index)")
            #endif
            hall.addChild(ModelEntity(mesh: mesh, materials: [material]))
            #if targetEnvironment(simulator)
            ArchiveAudit.mark("atrium-done-\(index)")
            #endif
        }
    }

    // Curved highlights, fine longitudinal tool marks and dark contact edges
    // in object-space. The metal roughness still responds to real lights as
    // these rails travel through the scene, independent of the camera.
    private static func brushed(_ color: UIColor, metal: Bool) -> PhysicallyBasedMaterial {
        #if targetEnvironment(simulator)
        ArchiveAudit.mark("finish-draw")
        #endif
        let bounds = CGRect(x: 0, y: 0, width: 128, height: 512)
        let format = UIGraphicsImageRendererFormat()
        format.scale = 1
        format.opaque = true
        let image = UIGraphicsImageRenderer(bounds: bounds, format: format).image { output in
            let c = output.cgContext
            c.setFillColor(color.cgColor)
            c.fill(bounds)
            for x in 0..<128 {
                let stripe = (x * x * 13 + x * 7) % 43
                let tint: UIColor = stripe < 12 ? .white : .black
                c.setFillColor(tint.withAlphaComponent(0.012 * CGFloat(stripe % 9)).cgColor)
                c.fill(CGRect(x: x, y: 0, width: 1, height: 512))
            }
            let edge: [UIColor] = [UIColor.black.withAlphaComponent(0.92), .white.withAlphaComponent(0.32),
                        .clear, .black.withAlphaComponent(0.37), .white.withAlphaComponent(0.12),
                        .black.withAlphaComponent(0.56), .black.withAlphaComponent(0.93)]
            let stops: [CGFloat] = [0, 0.054, 0.088, 0.37, 0.79, 0.94, 1]
            if let g = CGGradient(colorsSpace: CGColorSpaceCreateDeviceRGB(),
                                  colors: edge.map { $0.cgColor } as CFArray, locations: stops) {
                c.drawLinearGradient(g, start: .zero, end: CGPoint(x: 128, y: 0), options: [])
            }
        }
        #if targetEnvironment(simulator)
        ArchiveAudit.mark("finish-init")
        #endif
        var finish = PhysicallyBasedMaterial()
        #if targetEnvironment(simulator)
        ArchiveAudit.mark("finish-texture")
        #endif
        if let cg = image.cgImage,
           let texture = try? TextureResource.generate(from: cg, options: .init(semantic: .color)) {
            #if targetEnvironment(simulator)
            ArchiveAudit.mark("finish-base")
            #endif
            finish.baseColor = .init(texture: .init(texture))
        } else {
            #if targetEnvironment(simulator)
            ArchiveAudit.mark("finish-fallback")
            #endif
            finish.baseColor = .init(tint: color)
        }
        #if targetEnvironment(simulator)
        ArchiveAudit.mark("finish-roughness")
        #endif
        finish.roughness = .init(floatLiteral: metal ? 0.29 : 0.51)
        #if targetEnvironment(simulator)
        ArchiveAudit.mark("finish-metallic")
        #endif
        finish.metallic = .init(floatLiteral: metal ? 0.68 : 0.12)
        #if targetEnvironment(simulator)
        ArchiveAudit.mark("finish-return")
        #endif
        return finish
    }

    // A linear diffusion profile in fixture coordinates. The grooves are
    // part of the lamp, so turning the gallery can hide part of the light.
    private static func diffuser(warm: Bool) -> UnlitMaterial {
        let format = UIGraphicsImageRendererFormat()
        format.scale = 1
        format.opaque = true
        let bounds = CGRect(x: 0, y: 0, width: 128, height: 640)
        let image = UIGraphicsImageRenderer(bounds: bounds, format: format).image { output in
            let c = output.cgContext
            let dark = UIColor(red: 0.065, green: 0.07, blue: 0.08, alpha: 1)
            let halo = warm ? UIColor(red: 0.94, green: 0.75, blue: 0.51, alpha: 1)
                : UIColor(red: 0.41, green: 0.78, blue: 0.93, alpha: 1)
            let core = warm ? UIColor(red: 1, green: 0.98, blue: 0.88, alpha: 1)
                : UIColor(red: 0.88, green: 0.97, blue: 1, alpha: 1)
            let colors = [dark, halo, core, core, halo, dark]
            if let g = CGGradient(colorsSpace: CGColorSpaceCreateDeviceRGB(),
                                  colors: colors.map { $0.cgColor } as CFArray,
                                  locations: [0, 0.27, 0.38, 0.62, 0.73, 1]) {
                c.drawLinearGradient(g, start: .zero, end: CGPoint(x: 128, y: 0), options: [])
            }
            c.setFillColor(dark.cgColor)
            for y in [0, 64, 139, 497, 572, 636] {
                c.fill(CGRect(x: 0, y: y, width: 128, height: 5))
            }
            c.setFillColor(UIColor.black.withAlphaComponent(0.29).cgColor)
            for x in [10, 21, 105, 116] {
                c.fill(CGRect(x: x, y: 0, width: 2, height: 640))
            }
        }
        var material = UnlitMaterial(color: .white)
        if let cg = image.cgImage,
           let texture = try? TextureResource.generate(from: cg, options: .init(semantic: .color)) {
            material.color = .init(tint: .white, texture: .init(texture))
        }
        return material
    }

    // The far sections pick up a soft floor of scattered light. Their
    // brighter faces still vary with the angle to the key and window.
    private static func distantMetal(_ rgb: SIMD3<Float>, haze: Float) -> PhysicallyBasedMaterial {
        #if targetEnvironment(simulator)
        ArchiveAudit.mark("finish-init")
        #endif
        var m = PhysicallyBasedMaterial()
        #if targetEnvironment(simulator)
        ArchiveAudit.mark("finish-base")
        #endif
        m.baseColor = .init(tint: UIColor(red: CGFloat(rgb.x), green: CGFloat(rgb.y), blue: CGFloat(rgb.z), alpha: 1))
        #if targetEnvironment(simulator)
        ArchiveAudit.mark("finish-roughness")
        #endif
        m.roughness = .init(floatLiteral: 0.54)
        #if targetEnvironment(simulator)
        ArchiveAudit.mark("finish-metallic")
        #endif
        m.metallic = .init(floatLiteral: 0.43)
        #if targetEnvironment(simulator)
        ArchiveAudit.mark("finish-emissive")
        #endif
        m.emissiveColor = .init(color: UIColor(red: 0.29, green: 0.34, blue: 0.38, alpha: 1))
        #if targetEnvironment(simulator)
        ArchiveAudit.mark("finish-intensity")
        #endif
        m.emissiveIntensity = haze
        #if targetEnvironment(simulator)
        ArchiveAudit.mark("finish-return")
        #endif
        return m
    }

    private static func finish(_ surface: ArchiveLattice.Surface) -> RealityKit.Material {
        switch surface {
        case .readingLight: return diffuser(warm: true)
        case .guideLight: return diffuser(warm: false)
        case .distant: return distantMetal([0.29, 0.285, 0.26], haze: 0.105)
        case .recess: return distantMetal([0.12, 0.155, 0.18], haze: 0.15)
        case .patina: return distantMetal([0.66, 0.48, 0.28], haze: 0.08)
        case .twilight: return distantMetal([0.36, 0.47, 0.51], haze: 0.13)
        case .filament: return UnlitMaterial(color: UIColor(red: 0.94, green: 0.86, blue: 0.70, alpha: 1))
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
        return brushed(color, metal: surface == .steel || surface == .bronze)
    }
}

// The far gallery has eight tiers on either side of the open sight line.
// Bind a single star chart across their separate boards. No collision or text.
private extension ArchiveMesh {
    mutating func chartPanels(tiers: Int) {
        let heights: [Float] = [0.355, 0.386, 0.324, 0.372, 0.346, 0.381]
        for axis in [0, 2] {
            for direction: Float in [-1, 1] {
                for side: Float in [-1, 1] {
                    let z = ArchiveLattice.pitch * 2 + 0.37 * side * direction
                    var n = SIMD3<Float>.zero
                    n[axis] = -direction
                    let right = simd_cross(SIMD3<Float>(0, 1, 0), n)
                    let first = (8 - tiers) / 2
                    for row in first..<(first + tiers) {
                        for col in 0..<6 {
                            let seed = row * 7 + col * 5 + (side < 0 ? 1 : 0)
                            let height = heights[seed % heights.count]
                            let base = -1.78 + Float(row) * 0.445 + 0.022
                            var center = SIMD3<Float>(0, base + height / 2, 0)
                            center[axis] = direction * (z - 0.13 - 0.009 * Float(seed % 5))
                            center[2-axis] = side * 1.28
                            center += right * ((Float(col) - 2.5) * 0.196)
                            let lean: Float = seed.isMultiple(of: 2) ? 0.007 : -0.007
                            let u = right * 0.092 + n * lean
                            let v = SIMD3<Float>(0, height / 2, 0)
                            let i = UInt32(positions.count)
                            positions += [center-u-v, center+u-v, center+u+v, center-u+v]
                            normals += [n,n,n,n]
                            let column = (side < 0 ? 0 : 6) + col
                            let a = Float(column) / 12, b = Float(column+1) / 12
                            let c = Float(row) / 8, d = Float(row+1) / 8
                            coordinates += [[a,c],[b,c],[b,d],[a,d]]
                            triangles += [i,i+1,i+2,i,i+2,i+3]
                        }
                    }
                }
            }
        }
    }
}

private extension LibraryHall {
    static func chartFinish() -> UnlitMaterial {
        let format = UIGraphicsImageRendererFormat()
        format.opaque = true
        format.scale = 1
        let renderer = UIGraphicsImageRenderer(size: CGSize(width: 768, height: 1024), format: format)
        let image = renderer.image { ctx in
            let c = ctx.cgContext
            let gold = UIColor(red: 0.81, green: 0.62, blue: 0.34, alpha: 1)
            let blue = UIColor(red: 0.32, green: 0.69, blue: 0.77, alpha: 1)
            let hues: [CGFloat] = [0.54, 0.61, 0.51, 0.57, 0.62, 0.55, 0.58]
            for row in 0..<8 {
                for col in 0..<12 {
                    let cell = CGRect(x: CGFloat(col*64), y: CGFloat(row*128), width: 64, height: 128)
                    let seed = row * 13 + col * 7 + col * col
                    let color = UIColor(hue: hues[seed % hues.count], saturation: 0.57,
                                        brightness: 0.19 + CGFloat(seed % 5) * 0.031, alpha: 1)
                    c.setFillColor(color.cgColor)
                    c.fill(cell)
                    c.setStrokeColor(gold.withAlphaComponent(0.45).cgColor)
                    c.setLineWidth(2)
                    c.stroke(cell.insetBy(dx: 5, dy: 5))
                    c.setFillColor(UIColor.black.withAlphaComponent(0.26).cgColor)
                    c.fill(CGRect(x: cell.minX, y: cell.minY, width: 7, height: 128))
                }
            }
            for x: CGFloat in [192, 576] {
                c.saveGState()
                c.translateBy(x: x, y: x < 384 ? 410 : 595)
                c.rotate(by: x < 384 ? -0.38 : 0.47)
                for radius: CGFloat in [67, 120, 188, 271, 365, 485] {
                    c.setStrokeColor(blue.withAlphaComponent(0.72).cgColor)
                    c.setLineWidth(3)
                    c.strokeEllipse(in: CGRect(x: -radius, y: -radius, width: radius*2, height: radius*2))
                }
                c.setStrokeColor(gold.cgColor)
                c.setLineWidth(5)
                c.strokeEllipse(in: CGRect(x: -134, y: -315, width: 268, height: 630))
                c.setFillColor(gold.cgColor)
                c.fillEllipse(in: CGRect(x: -31, y: -31, width: 62, height: 62))
                c.restoreGState()
            }
            for i in 0..<190 {
                let x = (i * 107 + i*i * 3) % 768, y = (i * 173 + 31) % 1024
                let r = i.isMultiple(of: 11) ? 11 : 4
                c.setFillColor((i.isMultiple(of: 3) ? gold : blue).cgColor)
                c.fillEllipse(in: CGRect(x: CGFloat(x), y: CGFloat(y), width: CGFloat(r), height: CGFloat(r)))
            }
        }
        var material = UnlitMaterial(color: .darkGray)
        if let cg = image.cgImage,
           let texture = try? TextureResource.generate(from: cg, options: .init(semantic: .color)) {
            material.color = .init(tint: .white, texture: .init(texture))
        }
        return material
    }
}
