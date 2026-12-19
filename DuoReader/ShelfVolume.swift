import RealityKit
import UIKit

/// Local +Z points out of the shelf, +X is the front cover.
@MainActor
enum ShelfVolume {
    static func make(book: Book, size: SIMD3<Float>, back: MeshResource,
                     pages: RealityKit.Material) -> Entity {
        let volume = Entity()
        volume.name = book.storageKey
        volume.components.set(InputTargetComponent())
        volume.components.set(CollisionComponent(shapes: [.generateBox(size: size)]))
        let w = size.x, h = size.y, d = size.z
        var cloth = PhysicallyBasedMaterial()
        cloth.baseColor = .init(tint: UIColor(book.color))
        BoundEdition.linen(&cloth)
        func part(_ dims: SIMD3<Float>, _ center: SIMD3<Float>, _ material: RealityKit.Material) {
            let piece = ModelEntity(mesh: .generateBox(size: dims, cornerRadius: 0.003), materials: [material])
            piece.position = center
            volume.addChild(piece)
        }
        let joint = d / 2 - 0.18 * w
        let extent = joint + d / 2
        let center = joint - extent * 0.5
        part([w - 0.017, h - 0.014, extent - 0.009], [0, 0, center + 0.0045], pages)
        part([w - 0.001, h - 0.001, 0.008], [0, 0, joint - 0.004], cloth)
        let backPiece = ModelEntity(mesh: back, materials: [BoundEdition.spine(book)])
        backPiece.scale = [w,h,w]
        backPiece.position.z = joint
        volume.addChild(backPiece)
        let thread = SimpleMaterial(color: UIColor(red: 0.61, green: 0.43, blue: 0.22, alpha: 1),
                                    roughness: 0.83, isMetallic: false)
        for side: Float in [-1, 1] {
            part([0.007, h, extent], [side * (w/2 - 0.0035), 0, center], cloth)
            part([w - 0.017, 0.006, 0.01], [0, side * (h/2 - 0.0055), joint - 0.013], thread)
        }
        let material = BoundEdition.bind(BoundEdition.jacket(book), fallback: UIColor(book.color))
        let cover = ModelEntity(mesh: .generatePlane(width: extent - 0.003, height: h - 0.003),
                                materials: [material])
        cover.orientation = simd_quatf(angle: .pi/2, axis: [0, 1, 0])
        cover.position = [w/2 + 0.0005, 0, center]
        volume.addChild(cover)
        installRibbons(volume, size: size)
        return volume
    }

    // Bound into the head of the book. These marks follow the same body all
    // the way to the camera. No part of the note text is shown on the shelf.
    private static func installRibbons(_ volume: Entity, size: SIMD3<Float>) {
        let tabs = Entity()
        tabs.name = "ribbons"
        volume.addChild(tabs)
        // One continuous bookmark exits the page block, crosses the head
        // and exposes only a short brass tab over the head of the spine.
        let ribbon = Entity()
        ribbon.name = "reading-ribbon"
        let silk = SimpleMaterial(color: UIColor(red: 0.57, green: 0.068, blue: 0.061, alpha: 1),
                                  roughness: 0.48, isMetallic: false)
        let brass = SimpleMaterial(color: UIColor(red: 0.91, green: 0.63, blue: 0.28, alpha: 1),
                                   roughness: 0.31, isMetallic: true)
        let x: Float = 0, y = size.y / 2, z = size.z / 2
        let width = min(size.x * 0.24, 0.014)
        // Scale only the travel axis. Keep the ribbon inside the paper block
        // with a margin at both boards, even on the first and last pages.
        let travel = max(0.0001, (size.x - 0.017 - width) * 0.5 - 0.002)
        let track = Entity()
        track.name = "bookmark-track"
        track.scale.x = travel
        ribbon.scale.x = 1 / travel
        track.addChild(ribbon)
        func strip(_ dimensions: SIMD3<Float>, _ center: SIMD3<Float>, _ material: SimpleMaterial) {
            let piece = ModelEntity(mesh: .generateBox(size: dimensions, cornerRadius: 0.0006),
                                    materials: [material])
            piece.position = center
            ribbon.addChild(piece)
        }
        strip([width, 0.032, 0.002], [x, y - 0.010, z - 0.043], silk)
        strip([width, 0.002, 0.049], [x, y + 0.005, z - 0.019], silk)
        let drop = width * 0.60 + 0.004
        strip([width, drop, 0.002], [x, y + 0.005 - drop / 2, z + 0.004], silk)
        let tip = y + 0.005 - drop
        strip([width, width * 0.92, 0.0036], [x, tip, z + 0.005], brass)
        let jade = SimpleMaterial(color: UIColor(red: 0.04, green: 0.48, blue: 0.46, alpha: 1),
                                  roughness: 0.18, isMetallic: false)
        let stone = ModelEntity(mesh: .generateSphere(radius: width * 0.25), materials: [jade])
        stone.scale.z = 0.48
        stone.position = [x, tip, z + 0.0068]
        ribbon.addChild(stone)
        track.isEnabled = false
        tabs.addChild(track)
        let gold = UnlitMaterial(color: UIColor(red: 1, green: 0.76, blue: 0.31, alpha: 1))
        for index in 1...2 {
            let x = (Float(index) - 1) * size.x * 0.283
            let height: Float = 0.052
            let tab = ModelEntity(mesh: .generateBox(size: [size.x * 0.22, height, 0.004], cornerRadius: 0.002),
                                  materials: [gold])
            tab.position = [x, size.y / 2 + height / 2 - 0.002, size.z / 2 - 0.022]
            tab.isEnabled = false
            tabs.addChild(tab)
        }
    }

    /// A brass light well is recessed between the projecting boards. The
    /// emitter never follows the flying volume. A single short-range point
    /// models the indirect light spilling over the lip onto adjacent spines.
    static func installLightWell(in slot: Entity, size: SIMD3<Float>) {
        let channel = BookTransit.Extraction.channel
        let length = channel.upperBound - channel.lowerBound
        let center = channel.lowerBound + length / 2
        let bottom = -size.y / 2
        var bronze = PhysicallyBasedMaterial()
        bronze.baseColor = .init(tint: UIColor(red: 0.34, green: 0.21, blue: 0.076, alpha: 1))
        bronze.roughness = .init(floatLiteral: 0.42)
        bronze.metallic = .init(floatLiteral: 0.71)
        let porcelain = UnlitMaterial(color: UIColor(red: 1, green: 0.88, blue: 0.64, alpha: 1))
        // Separate slim channels. Keep the actual shelf visible between
        // them and the lenses below the 7 mm overhang of the page block.
        for side: Float in [-1, 1] {
            let rim = ModelEntity(mesh: .generateBox(size: [0.014, 0.002, length], cornerRadius: 0.0009),
                                  materials: [bronze])
            rim.position = [side * size.x * 0.27, bottom + 0.001, center]
            slot.addChild(rim)
            let lens = ModelEntity(mesh: .generateBox(size: [0.0045, 0.001, length - 0.012]),
                                   materials: [porcelain])
            lens.position = [0, 0.0015, 0]
            rim.addChild(lens)
        }
        #if targetEnvironment(simulator)
        // The control uses the same camera, light well and flight path.
        // Only the near-field contribution is absent.
        if ProcessInfo.processInfo.arguments.contains("-unlitWell") { return }
        #endif
        let bounce = PointLight()
        bounce.name = "ledge-bounce"
        bounce.light.color = UIColor(red: 1, green: 0.73, blue: 0.43, alpha: 1)
        bounce.light.attenuationRadius = 0.29
        bounce.light.intensity = 0
        bounce.position = [0, bottom + 0.063, size.z * 0.5 + 0.024]
        bounce.isEnabled = false
        slot.addChild(bounce)
    }

    private static func illuminate(_ slot: Entity, aperture: Float) {
        guard let bounce = slot.findEntity(named: "ledge-bounce") as? PointLight else { return }
        let power = 188 * aperture
        if bounce.light.intensity != power { bounce.light.intensity = power }
        if bounce.isEnabled != (power > 0) { bounce.isEnabled = power > 0 }
    }

    static func updateRibbons(_ book: Entity, mark: ReadingRecord.ShelfBookmark) {
        guard let tabs = book.findEntity(named: "ribbons") else { return }
        if let ribbon = tabs.children.first?.children.first, ribbon.position.x != mark.position {
            ribbon.position.x = mark.position
        }
        let count = mark.mark.rawValue
        for (i, tab) in tabs.children.enumerated() where tab.isEnabled != (i < count) {
            tab.isEnabled = i < count
        }
    }

    static func reshelve(in archive: Entity, marks: [String: ReadingRecord.ShelfBookmark]) {
        // Reset exactly even when a suspended app misses the last display tick.
        for gallery in archive.children where gallery.name == "gallery" {
            for slot in gallery.children where slot.name == "book-slot" {
                illuminate(slot, aperture: 0)
                if let book = slot.children.first {
                    updateRibbons(book, mark: marks[book.name] ?? .unopened)
                    if book.position != .zero { book.position = .zero }
                    if book.orientation.imag != .zero {
                        book.orientation = simd_quatf(angle: 0, axis: [0, 1, 0])
                    }
                }
            }
        }
    }

    /// Compute the path relative to the rig that owns the camera. The pickup
    /// slot remains in the fixed archive and the arc remains lens-relative.
    static func position(_ volume: Entity, in observer: Entity, camera: Entity, progress: Float, depth: Float) {
        guard let slot = volume.parent else { return }
        let pose = BookTransit.Extraction(progress)
        let start = slot.convert(position: [0, 0, pose.pull], to: observer)
        let end = camera.convert(position: [0, 0, -0.83], to: observer)
        let arc = camera.convert(direction: [pose.side, pose.lift, 0], to: observer)
        volume.setPosition(start + (end - start) * pose.turn + arc, relativeTo: observer)
        let face = camera.orientation * simd_quatf(angle: -1.41, axis: [0, 1, 0])
        let orientation = simd_slerp(slot.orientation(relativeTo: observer), face, pose.turn)
        volume.setOrientation(orientation, relativeTo: observer)
        illuminate(slot, aperture: pose.aperture(depth: depth))
    }
}
