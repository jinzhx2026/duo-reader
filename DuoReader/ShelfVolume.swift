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
        let ice = UnlitMaterial(color: UIColor(red: 0.34, green: 0.83, blue: 0.93, alpha: 1))
        let gold = UnlitMaterial(color: UIColor(red: 1, green: 0.76, blue: 0.31, alpha: 1))
        for index in 0...2 {
            let x = (Float(index) - 1) * size.x * 0.283
            let height: Float = index == 0 ? 0.016 : 0.052
            let tab = ModelEntity(mesh: .generateBox(size: [size.x * 0.22, height, 0.004], cornerRadius: 0.002),
                                  materials: [index == 0 ? ice : gold])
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
        let bronze = SimpleMaterial(color: UIColor(red: 0.59, green: 0.39, blue: 0.18, alpha: 1),
                                    roughness: 0.37, isMetallic: true)
        let porcelain = UnlitMaterial(color: UIColor(red: 1, green: 0.83, blue: 0.52, alpha: 1))
        let rim = ModelEntity(mesh: .generateBox(size: [size.x * 0.72, 0.002, length], cornerRadius: 0.0008),
                              materials: [bronze])
        rim.position = [0, bottom + 0.001, center]
        slot.addChild(rim)
        // Inside the overhang of the boards. The paper block sits 7 mm up.
        for side: Float in [-1, 1] {
            let lens = ModelEntity(mesh: .generateBox(size: [0.009, 0.001, length - 0.012]), materials: [porcelain])
            lens.position = [side * size.x * 0.21, bottom + 0.0025, center]
            slot.addChild(lens)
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
        bounce.position = [0, bottom + 0.046, size.z * 0.5]
        bounce.isEnabled = false
        slot.addChild(bounce)
    }

    private static func illuminate(_ slot: Entity, aperture: Float) {
        guard let bounce = slot.findEntity(named: "ledge-bounce") as? PointLight else { return }
        let power = 68 * aperture
        if bounce.light.intensity != power { bounce.light.intensity = power }
        if bounce.isEnabled != (power > 0) { bounce.isEnabled = power > 0 }
    }

    static func reshelve(in archive: Entity, marks: [String: ReadingRecord.ShelfMark]) {
        // Reset exactly even when a suspended app misses the last display tick.
        for gallery in archive.children where gallery.name == "gallery" {
            for slot in gallery.children where slot.name == "book-slot" {
                illuminate(slot, aperture: 0)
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

    static func position(_ volume: Entity, in root: Entity, camera: Entity, progress: Float, depth: Float) {
        guard let slot = volume.parent else { return }
        let pose = BookTransit.Extraction(progress)
        let start = slot.convert(position: [0, 0, pose.pull], to: root)
        let end = camera.convert(position: [0, 0, -0.83], to: root)
        let arc = camera.convert(direction: [pose.side, pose.lift, 0], to: root)
        volume.setPosition(start + (end - start) * pose.turn + arc, relativeTo: root)
        let face = camera.orientation * simd_quatf(angle: -1.41, axis: [0, 1, 0])
        let orientation = simd_slerp(slot.orientation(relativeTo: root), face, pose.turn)
        volume.setOrientation(orientation, relativeTo: root)
        illuminate(slot, aperture: pose.aperture(depth: depth))
    }
}
