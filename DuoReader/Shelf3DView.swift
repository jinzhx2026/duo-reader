import SwiftUI
import RealityKit

/// The camera floats at the centre. Every printed book and all six directions
/// of the archive rotate together. Lights stay in the observer's frame.
struct Shelf3DView: View {
    var onPick: (Book) -> Void
    var onInstalled: () -> Void
    var course: ArchiveCourse
    var selected: Book?
    var flight: Float
    var resting: Bool
    var marks: [String: ReadingRecord.ShelfMark]

    var body: some View {
        ZStack {
            RealityView { content in
                content.camera = .virtual
                let root = Entity()
                root.name = "root"
                content.add(root)
                let cam = PerspectiveCamera()
                cam.name = "cam"
                cam.camera.fieldOfViewInDegrees = 64
                root.addChild(cam)
                let light = DirectionalLight()
                light.light.intensity = 520
                light.light.color = UIColor(red: 1.0, green: 0.92, blue: 0.80, alpha: 1)
                light.orientation = simd_quatf(angle: -0.7, axis: [1, 0.3, 0])
                root.addChild(light)
                // Spotlight 锥光：中心样本书最亮，边缘自然衰减
                let spot = SpotLight()
                spot.light.color = UIColor(red: 1.0, green: 0.88, blue: 0.70, alpha: 1)
                spot.light.intensity = 10500
                spot.shadow = SpotLightComponent.Shadow()
                spot.light.innerAngleInDegrees = 17
                spot.light.outerAngleInDegrees = 42
                spot.light.attenuationRadius = 9
                spot.position = [-0.56, 1.44, 0.30]
                root.addChild(spot)
                spot.look(at: [0, -0.56, -4.4], from: spot.position, relativeTo: nil)
                // 青色侧光与背景科幻光带呼应，给书脊轮廓光
                let rim = PointLight()
                rim.light.color = UIColor(red: 0.35, green: 0.85, blue: 1.0, alpha: 1)
                rim.light.intensity = 690
                rim.light.attenuationRadius = 6
                rim.position = [-1.45, 0.8, -1.52]
                root.addChild(rim)
                let fill = PointLight()
                fill.light.intensity = 570
                fill.light.attenuationRadius = 7
                fill.position = [1.44, -0.7, -0.63]
                root.addChild(fill)
                let archive = Entity()
                archive.name = "archive"
                root.addChild(archive)
                let bindings = ArchiveBinding.materials()
                LibraryHall.install(in: archive, bindings: bindings)
                buildGalleries(root: archive, bindings: bindings)
                // Let RealityKit commit the camera and complete assembly before
                // starting the door clock. Slow simulator startup must not eat
                // the entire entrance or expose a tappable, empty library.
                Task { @MainActor in
                    await Task.yield()
                    onInstalled()
                    #if targetEnvironment(simulator)
                    let tmp = FileManager.default.temporaryDirectory
                    let ready = tmp.appendingPathComponent("archive-ready")
                    try? Data([1]).write(to: ready, options: .atomic)
                    #endif
                }
            } update: { content in
                guard let root = content.entities.first(where: { $0.name == "root" }),
                      let cam = root.findEntity(named: "cam") as? PerspectiveCamera,
                      let archive = root.findEntity(named: "archive") else { return }
                root.isEnabled = !resting
                guard !resting else { return }
                let tilt = simd_quatf(angle: course.pitch, axis: [1, 0, 0])
                let roll = simd_quatf(angle: course.roll, axis: [0, 0, 1])
                let spin = simd_quatf(angle: course.yaw, axis: [0, 1, 0])
                archive.orientation = roll * tilt * spin
                // Pinching changes focal length so the observer cannot enter
                // a column. Dolly into a bay only once it is facing the lens.
                let d = course.approach
                let fov: Float = 64 - 38 * course.zoom - 4 * d
                if abs(cam.camera.fieldOfViewInDegrees - fov) > 0.001 {
                    cam.camera.fieldOfViewInDegrees = fov
                }
                let x = 0.30 * sin(course.yaw * 2 + 0.4) * (1 - d)
                let y = -0.12 - 0.51 * d - 0.28 * course.zoom
                cam.position = [x, y, 0.22 - 2.24 * d]
                if let selected, let volume = archive.findEntity(named: selected.storageKey) {
                    ShelfVolume.position(volume, in: root, camera: cam, progress: flight)
                } else {
                    ShelfVolume.reshelve(in: archive, marks: marks)
                }
            }
            .simultaneousGesture(TapGesture().targetedToAnyEntity().onEnded { hit in
                guard let book = sampleBooks.first(where: { $0.storageKey == hit.entity.name }) else { return }
                onPick(book)
            })
        }
        .ignoresSafeArea()
    }

    func pbr(_ color: UIColor, roughness: Float, clearcoat: Float = 0) -> PhysicallyBasedMaterial {
        var m = PhysicallyBasedMaterial()
        m.baseColor = .init(tint: color)
        m.roughness = .init(floatLiteral: roughness)
        m.metallic = .init(floatLiteral: 0)
        if clearcoat > 0 {
            m.clearcoat = .init(floatLiteral: clearcoat)
            m.clearcoatRoughness = .init(floatLiteral: 0.35)
        }
        return m
    }

    private func featuredSpine(row: Int) -> RealityKit.Material {
        var cloth = PhysicallyBasedMaterial()
        if let tex = try? TextureResource.load(named: "spine\(row).png") {
            cloth.baseColor = .init(texture: .init(tex))
        } else {
            cloth.baseColor = .init(tint: UIColor(sampleBooks[row].color))
        }
        cloth.roughness = .init(floatLiteral: 0.54)
        return cloth
    }

    func buildGalleries(root: Entity, bindings: [ArchiveBinding.Style]) {
        // The lip and printed volumes sit directly on the lattice crosspieces.
        let radius = ArchiveLattice.pitch
        func position(_ x: Float, _ r: Float, _ y: Float) -> SIMD3<Float> {
            [x, y, -r]
        }
        let frame = SimpleMaterial(color: UIColor(red: 0.19, green: 0.22, blue: 0.26, alpha: 1), roughness: 0.37, isMetallic: true)
        let trim = UnlitMaterial(color: UIColor(red: 0.52, green: 0.79, blue: 0.89, alpha: 1))
        let pages = pbr(UIColor(red: 0.82, green: 0.76, blue: 0.63, alpha: 1), roughness: 0.9)

        // No cabinet, solid back or floor. Split rails let light from the
        // perpendicular book galleries pass through the foreground.
        let boardMesh = MeshResource.generateBox(size: [1, 1, 1], cornerRadius: 0.028)
        let spineMesh = MeshResource.generatePlane(width: 1, height: 1)
        let cube = MeshResource.generateBox(size: 1)
        let rail = MeshResource.generateBox(size: [4.4, 0.037, 0.36])
        let guide = MeshResource.generateBox(size: [4.4, 0.005, 0.012])
        for section in LibrarySection.allCases {
            let row = section.rawValue
            let indices = sampleBooks.indices.filter { sampleBooks[$0].address.section == section }
            let slots = Dictionary(uniqueKeysWithValues: indices.map { (sampleBooks[$0].address.slot, $0) })
            let gallery = Entity()
            gallery.name = "gallery"
            gallery.orientation = simd_quatf(angle: -ArchiveCourse.bearing(row), axis: [0, 1, 0])
            root.addChild(gallery)
            let y = ArchiveLattice.ledge
            let plankTop = y + 0.0185
            let plank = ModelEntity(mesh: rail, materials: [frame])
            plank.position = position(0, radius, y)
            gallery.addChild(plank)
            let strip = ModelEntity(mesh: guide, materials: [trim])
            strip.position = position(0, radius - 0.18, y + 0.012)
            gallery.addChild(strip)
            let sign = ArchiveBinding.plaque(for: section)
            sign.position = position(0, radius - 0.19, y - 0.132)
            gallery.addChild(sign)
            for i in 0..<51 {
                if slots[i - 1] != nil || slots[i + 1] != nil { continue }
                let x = Float(i - 25) * 0.083
                let seed = row * 51 + i
                let isSample = slots[i] != nil
                let peripheral = abs(i - 25) > 3
                if !isSample && peripheral && seed % 17 == 8 { continue }
                let h = isSample ? Float(0.44) : 0.32 + Float((seed * 13) % 7) * 0.016
                let w = isSample ? Float(0.143) : 0.062 + Float((seed * 7) % 4) * 0.006
                let depth: Float = isSample ? 0.28 : 0.24 + Float((seed * 5) % 3) * 0.012
                var jitter = Float((seed * 11) % 5 - 2) * 0.004
                if isSample { jitter -= 0.045 }
                if !isSample && seed % 9 == 4 { jitter -= 0.038 } // 抽出半截
                let leaning = !isSample && peripheral && seed % 11 == 5
                let lean: Float = leaning ? (seed % 22 == 5 ? 0.07 : -0.07) : 0
                let pos = position(x, radius + jitter, plankTop + h / 2 * cos(lean))
                if let index = slots[i] {
                    let slot = Entity()
                    slot.name = "book-slot"
                    slot.position = pos
                    let spine = featuredSpine(row: index)
                    slot.addChild(ShelfVolume.make(book: sampleBooks[index], size: [w, h, depth],
                                                   spine: spine, pages: pages))
                    ShelfVolume.installTracks(in: slot)
                    gallery.addChild(slot)
                    continue
                }
                // Use an aperiodic layout to avoid identical colour stripes from row to row.
                let dye = section.binding(seed * 43 + seed * seed / 17 + row * 7)
                let style = bindings[dye]
                let book = Entity()
                book.position = pos
                book.orientation = simd_quatf(angle: lean, axis: [0, 0, 1])
                gallery.addChild(book)
                let volume = ModelEntity(mesh: boardMesh, materials: [style.board])
                volume.scale = [w, h, depth]
                book.addChild(volume)
                let print = ModelEntity(mesh: spineMesh, materials: [style.print])
                print.scale = [w * 0.97, h * 0.987, 1]
                print.position.z = depth / 2 + 0.0008
                book.addChild(print)
                // The head of the inset page block sits between two projecting boards.
                let head = ModelEntity(mesh: cube, materials: [pages])
                head.scale = [w * 0.77, 0.006, depth * 0.88]
                head.position = [0, h / 2, -0.007]
                book.addChild(head)
            }
        }
    }
}
