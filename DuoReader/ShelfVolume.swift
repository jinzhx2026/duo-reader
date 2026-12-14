import RealityKit
import UIKit

/// Local +Z points out of the shelf, +X is the front cover.
@MainActor
enum ShelfVolume {
    static func make(book: Book, size: SIMD3<Float>, spine: RealityKit.Material,
                     pages: RealityKit.Material) -> Entity {
        let volume = Entity()
        volume.name = book.storageKey
        volume.components.set(InputTargetComponent())
        volume.components.set(CollisionComponent(shapes: [.generateBox(size: size)]))
        let w = size.x, h = size.y, d = size.z
        let cloth = SimpleMaterial(color: UIColor(book.color), roughness: 0.56, isMetallic: false)
        func part(_ dims: SIMD3<Float>, _ center: SIMD3<Float>, _ material: RealityKit.Material) {
            let piece = ModelEntity(mesh: .generateBox(size: dims, cornerRadius: 0.003), materials: [material])
            piece.position = center
            volume.addChild(piece)
        }
        part([w - 0.016, h - 0.016, d - 0.024], [0, 0, 0], pages)
        part([w, h, 0.018], [0, 0, d/2 - 0.009], spine)
        for side: Float in [-1, 1] {
            part([0.008, h, d - 0.012], [side * (w/2 - 0.004), 0, -0.006], cloth)
        }
        if let texture = coverTexture(book) {
            var material = PhysicallyBasedMaterial()
            material.baseColor = .init(texture: .init(texture))
            material.roughness = .init(floatLiteral: 0.52)
            let cover = ModelEntity(mesh: .generatePlane(width: d - 0.014, height: h - 0.004),
                                    materials: [material])
            cover.orientation = simd_quatf(angle: .pi/2, axis: [0, 1, 0])
            cover.position = [w/2 + 0.0006, 0, -0.006]
            volume.addChild(cover)
        }
        installRibbons(volume, size: size)
        return volume
    }

    // Bound into the head of the book. These marks follow the same body all
    // the way to the camera. No part of the note text is shown on the shelf.
    private static func installRibbons(_ volume: Entity, size: SIMD3<Float>) {
        let tabs = Entity()
        tabs.name = "ribbons"
        volume.addChild(tabs)
        let ice = UnlitMaterial(color: UIColor(red: 0.34, green: 0.83, blue: 0.93, alpha: 1))
        let gold = UnlitMaterial(color: UIColor(red: 1, green: 0.76, blue: 0.31, alpha: 1))
        for index in 0...2 {
            let x = -size.x * 0.32 + Float(index) * 0.044
            let height: Float = index == 0 ? 0.016 : 0.052
            let tab = ModelEntity(mesh: .generateBox(size: [0.031, height, 0.005], cornerRadius: 0.002),
                                  materials: [index == 0 ? ice : gold])
            tab.position = [x, size.y / 2 + height / 2 - 0.002, size.z / 2 - 0.022]
            tab.isEnabled = false
            tabs.addChild(tab)
        }
    }

    private static func coverTexture(_ book: Book) -> TextureResource? {
        guard let cg = coverArt(book).cgImage else { return nil }
        return try? TextureResource.generate(from: cg, options: .init(semantic: .color))
    }

    static func coverArt(_ book: Book) -> UIImage {
        let bounds = CGRect(x: 0, y: 0, width: 512, height: 820)
        let format = UIGraphicsImageRendererFormat()
        format.scale = 1
        format.opaque = true
        return UIGraphicsImageRenderer(bounds: bounds, format: format).image { output in
            let ctx = output.cgContext
            ctx.setFillColor(UIColor(book.color).cgColor)
            ctx.fill(bounds)
            let foil = UIColor(red: 0.96, green: 0.83, blue: 0.58, alpha: 1)
            ctx.setStrokeColor(foil.cgColor)
            ctx.setLineWidth(2)
            ctx.stroke(bounds.insetBy(dx: 25, dy: 25))
            ctx.setLineWidth(1)
            for i in 0..<11 {
                let inset = CGFloat(i) * 9
                ctx.strokeEllipse(in: CGRect(x: 106 + inset, y: 110, width: 300 - 2 * inset, height: 300))
            }
            let centered = NSMutableParagraphStyle()
            centered.alignment = .center
            for (line, y, size) in [(book.title, 482, 76), (book.author, 646, 34)] {
                let attributes: [NSAttributedString.Key: Any] = [
                    .font: UIFont.systemFont(ofSize: CGFloat(size), weight: .medium),
                    .foregroundColor: foil, .paragraphStyle: centered
                ]
                (line as NSString).draw(in: CGRect(x: 0, y: CGFloat(y), width: 512, height: 102),
                                        withAttributes: attributes)
            }
        }
    }

    static func installTracks(in slot: Entity) {
        let tracks = Entity()
        tracks.name = "page-tracks"
        tracks.isEnabled = false
        let beam = MeshResource.generateBox(size: 1)
        let ivory = UnlitMaterial(color: UIColor(red: 1, green: 0.9, blue: 0.71, alpha: 1))
        let ice = UnlitMaterial(color: UIColor(red: 0.5, green: 0.83, blue: 0.94, alpha: 1))
        let bronze = SimpleMaterial(color: UIColor(red: 0.57, green: 0.38, blue: 0.18, alpha: 1),
                                    roughness: 0.31, isMetallic: true)
        for i in 0..<14 {
            let finish: RealityKit.Material
            switch i % 7 {
            case 0, 5: finish = ivory
            case 2: finish = ice
            default: finish = bronze
            }
            tracks.addChild(ModelEntity(mesh: beam, materials: [finish]))
        }
        slot.addChild(tracks)
    }

    // Endpoints use the moving board's own transform. The gap remains tied
    // to the book's slot when the user changes zoom or orbits the archive.
    private static func alignTracks(from slot: Entity, to volume: Entity, progress: Float) {
        guard let tracks = slot.findEntity(named: "page-tracks") else { return }
        let intensity = max(0, sin(progress * Float.pi))
        tracks.isEnabled = intensity > 0.045
        guard tracks.isEnabled else { return }
        for (i, ray) in tracks.children.enumerated() {
            let side: Float = i < 7 ? -1 : 1
            let ordinal = Float(i % 7) - 3
            let u = ordinal * 0.018
            let from: SIMD3<Float> = [u, side * 0.218, 0.138]
            let point: SIMD3<Float> = [u, side * 0.216, -0.114]
            let to = volume.convert(position: point, to: slot)
            let route = to - from
            let length = simd_length(route)
            guard length > 0.0001 else { ray.isEnabled = false; continue }
            ray.isEnabled = true
            let stretch = min(1, intensity * 2.4)
            let width: Float = i.isMultiple(of: 3) ? 0.0052 : 0.0028
            ray.scale = [width * intensity, width * intensity, length * stretch]
            ray.orientation = simd_quatf(from: SIMD3<Float>(0, 0, 1), to: route / length)
            ray.position = from + route * (stretch * 0.5)
        }
    }

    static func reshelve(in archive: Entity, marks: [String: ReadingRecord.ShelfMark]) {
        // Reset exactly even when a suspended app misses the last display tick.
        for gallery in archive.children where gallery.name == "gallery" {
            for slot in gallery.children where slot.name == "book-slot" {
                slot.findEntity(named: "page-tracks")?.isEnabled = false
                if let book = slot.children.first {
                    let level = (marks[book.name] ?? .unopened).rawValue
                    if let tabs = book.findEntity(named: "ribbons") {
                        for (i, tab) in tabs.children.enumerated() where tab.isEnabled != (i < level) {
                            tab.isEnabled = i < level
                        }
                    }
                    book.position = .zero
                    book.orientation = simd_quatf(angle: 0, axis: [0, 1, 0])
                }
            }
        }
    }

    static func position(_ volume: Entity, in root: Entity, camera: Entity, progress: Float) {
        guard let slot = volume.parent else { return }
        func smooth(_ x: Float) -> Float {
            let u = min(1, max(0, x))
            return u * u * (3 - 2 * u)
        }
        // Clear the shelf lip before turning, then face the camera at its current orbit.
        let out = smooth(progress / 0.32)
        let turn = smooth((progress - 0.32) / 0.68)
        let start = slot.convert(position: [0, 0, 0.43 * out], to: root)
        let end = camera.convert(position: [0, 0, -0.83], to: root)
        let lift = SIMD3<Float>(0, 0.10 * sin(turn * .pi), 0)
        volume.setPosition(start + (end - start) * turn + lift, relativeTo: root)
        let face = camera.orientation * simd_quatf(angle: -1.41, axis: [0, 1, 0])
        let orientation = simd_slerp(slot.orientation(relativeTo: root), face, turn)
        volume.setOrientation(orientation, relativeTo: root)
        alignTracks(from: slot, to: volume, progress: progress)
    }
}
