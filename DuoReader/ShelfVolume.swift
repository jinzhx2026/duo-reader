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
        return volume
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

    static func reshelve(in rotor: Entity) {
        // Reset exactly even when a suspended app misses the last display tick.
        for slot in rotor.children where slot.name == "book-slot" {
            if let book = slot.children.first {
                book.position = .zero
                book.orientation = simd_quatf(angle: 0, axis: [0, 1, 0])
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
        let start = slot.position + SIMD3<Float>(0, 0, 0.43 * out)
        let end = camera.convert(position: [0, 0, -0.83], to: root)
        let lift = SIMD3<Float>(0, 0.10 * sin(turn * .pi), 0)
        volume.setPosition(start + (end - start) * turn + lift, relativeTo: root)
        let face = camera.orientation * simd_quatf(angle: -1.41, axis: [0, 1, 0])
        volume.orientation = simd_slerp(simd_quatf(angle: 0, axis: [0, 1, 0]), face, turn)
    }
}
