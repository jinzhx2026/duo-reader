import SwiftUI
import RealityKit
import ImageIO

#if targetEnvironment(simulator)
/// Sample clocks live on SwiftUI's side of the bridge. Additionally require
/// the scene to advance twice after applying the matching camera and book
/// transforms. This is a timing fence only. CI still inspects the pixels.
@MainActor
private final class ArchiveCheckpoint {
    var subscription: EventSubscription?
    private var requested: TimeInterval?
    private var remaining = 0
    private var firstUpdate = true

    func applied(_ time: TimeInterval) {
        guard requested != time else { return }
        requested = time
        remaining = 2
    }

    func sceneAdvanced() {
        if firstUpdate {
            firstUpdate = false
            ArchiveAudit.record("first-update")
            if ArchiveAudit.enabled && requested == nil {
                subscription?.cancel()
                subscription = nil
            }
        }
        guard let requested, remaining > 0 else { return }
        remaining -= 1
        guard remaining == 0 else { return }
        let marker = FileManager.default.temporaryDirectory.appendingPathComponent("scene-ready")
        try? String(requested).write(to: marker, atomically: true, encoding: .utf8)
    }
}
#endif

/// One moving observer carries the lens, key, fill and studio. The grid,
/// galleries and image-based light receiver never need to be reoriented.
struct Shelf3DView: View {
    @EnvironmentObject private var store: CollectionStore
    @State private var transition = HallTransition()
    @State private var readiness: EventSubscription?
    var managing: Bool
    var reduced: Bool
    var onPick: (Book) -> Void
    var onInstalled: () -> Void
    var course: ArchiveCourse
    var selected: Book?
    var flight: Float
    var resting: Bool
    var marks: [String: ReadingRecord.ShelfBookmark]
    var checkpoint: TimeInterval?
    #if targetEnvironment(simulator)
    @State private var recorder = ArchiveCheckpoint()
    #endif

    var body: some View {
        ZStack {
            RealityView { content in
                ArchiveAudit.record("assembling")
                content.camera = .virtual
                let root = Entity()
                root.name = "root"
                content.add(root)
                let observer = Entity()
                observer.name = "observer"
                root.addChild(observer)
                let cam = PerspectiveCamera()
                cam.name = "cam"
                cam.camera.fieldOfViewInDegrees = 64
                observer.addChild(cam)
                let light = DirectionalLight()
                light.light.intensity = 580
                light.light.color = UIColor(red: 1.0, green: 0.92, blue: 0.80, alpha: 1)
                light.orientation = simd_quatf(angle: -0.7, axis: [1, 0.3, 0])
                observer.addChild(light)
                // Spotlight 锥光：中心样本书最亮，边缘自然衰减
                let spot = SpotLight()
                spot.light.color = UIColor(red: 1.0, green: 0.92, blue: 0.80, alpha: 1)
                spot.light.intensity = 13900
                var shadow = SpotLightComponent.Shadow()
                // Reserve soft penumbrae for the key light on supported devices.
                if #available(iOS 27.0, *) {
                    shadow.quality = .medium
                    shadow.lightSize = 0.19
                }
                spot.shadow = shadow
                spot.light.innerAngleInDegrees = 13
                spot.light.outerAngleInDegrees = 42
                spot.light.attenuationRadius = 9
                spot.position = [-1.75, 0.96, -1.52]
                observer.addChild(spot)
                spot.look(at: [0.32, -0.54, -4.15], from: spot.position, relativeTo: nil)
                // 青色侧光与背景科幻光带呼应，给书脊轮廓光
                let rim = PointLight()
                rim.light.color = UIColor(red: 0.67, green: 0.83, blue: 1.0, alpha: 1)
                rim.light.intensity = 840
                rim.light.attenuationRadius = 6
                rim.position = [1.72, 0.62, -4.86]
                observer.addChild(rim)
                let fill = PointLight()
                fill.light.intensity = 460
                fill.light.attenuationRadius = 7
                fill.position = [1.44, -0.7, -0.63]
                observer.addChild(fill)
                let archive = Entity()
                archive.name = "archive"
                root.addChild(archive)
                // Begin environment conversion before building geometry. The renderer
                // can prepare the light while scene mutations stay on the main actor.
                let lighting = Task { @MainActor in
                    ArchiveAudit.record("studio-start")
                    await lightArchive(archive, in: observer)
                    ArchiveAudit.record("studio-end")
                }
                defer { lighting.cancel() }
                await Task.yield()
                guard !Task.isCancelled else { return }
                ArchiveAudit.record("hall-start")
                autoreleasepool { LibraryHall.install(in: archive, bindings: [], tiers: tierCount) }
                ArchiveAudit.record("hall-end")
                await Task.yield()
                guard !Task.isCancelled else { return }
                ArchiveAudit.record("racks-start")
                autoreleasepool { buildGalleries(root: archive) }
                ArchiveAudit.record("racks-end")
                await lighting.value
                guard !Task.isCancelled else { return }
                #if targetEnvironment(simulator)
                ArchiveAudit.record("assembled")
                if ArchiveAudit.enabled || (checkpoint != nil && ProcessInfo.processInfo.arguments.contains("-sampleClock")) {
                    let probe = recorder
                    probe.subscription = content.subscribe(to: SceneEvents.Update.self, on: nil) { [weak probe] _ in
                        Task { @MainActor in probe?.sceneAdvanced() }
                    }
                }
                #endif
                // Wait for the scene to advance after assembly, rather than a main queue tick.
                #if targetEnvironment(simulator)
                ArchiveAudit.mark("subscribe")
                #endif
                readiness = content.subscribe(to: SceneEvents.Update.self, on: nil) { _ in
                    #if targetEnvironment(simulator)
                    let received = ProcessInfo.processInfo.systemUptime
                    #endif
                    Task { @MainActor in
                        guard let readiness else { return }
                        #if targetEnvironment(simulator)
                        ArchiveAudit.mark("scene-main-received=\(received)")
                        #endif
                        readiness.cancel()
                        self.readiness = nil
                        ArchiveAudit.record("scene-ready")
                        onInstalled()
                        #if targetEnvironment(simulator)
                        let tmp = FileManager.default.temporaryDirectory
                        let ready = tmp.appendingPathComponent("archive-ready")
                        try? Data([1]).write(to: ready, options: .atomic)
                        #endif
                    }
                }
            } update: { content in
                guard let root = content.entities.first(where: { $0.name == "root" }),
                      let observer = root.children.first(where: { $0.name == "observer" }),
                      let cam = observer.children.first(where: { $0.name == "cam" }) as? PerspectiveCamera,
                      let archive = root.children.first(where: { $0.name == "archive" }) else { return }
                if root.isEnabled == resting { root.isEnabled = !resting }
                guard !resting else { return }
                let revision = store.revision
                if selected != nil || reduced {
                    if transition.active { transition.finish() }
                }
                if !managing, archive.children.first(where: { $0.name == "racks-\(revision)" }) == nil,
                   selected == nil || flight < 0.01 {
                    transition.replace(in: archive, animated: !reduced && selected == nil) {
                        buildGalleries(root: archive)
                    }
                }
                let view = course.camera
                let rotation = view.observerOrientation
                if observer.orientation.vector != rotation.vector { observer.orientation = rotation }
                if abs(cam.camera.fieldOfViewInDegrees - view.fov) > 0.001 {
                    cam.camera.fieldOfViewInDegrees = view.fov
                }
                if cam.position != view.position { cam.position = view.position }
                if let selected, let volume = archive.findEntity(named: selected.storageKey) {
                    ShelfVolume.updateRibbons(volume, mark: marks[selected.storageKey] ?? .unopened)
                    ShelfVolume.position(volume, in: observer, camera: cam, progress: flight,
                                         depth: GalleryPacking.editionDepth)
                } else {
                    ShelfVolume.reshelve(in: archive, marks: marks)
                }
                #if targetEnvironment(simulator)
                if selected != nil || course.inspection >= 0.9999 {
                    ShelfVolume.auditSeat(archive, camera: cam, inFlight: selected != nil, marks: marks)
                }
                if let checkpoint { recorder.applied(checkpoint) }
                #endif
            }
            .simultaneousGesture(TapGesture().targetedToAnyEntity().onEnded { hit in
                guard !transition.active, let book = store.display.first(where: { $0.storageKey == hit.entity.name }) else { return }
                onPick(book)
            })
        }
        .onDisappear { readiness?.cancel(); readiness = nil; transition.finish() }
        .ignoresSafeArea()
    }

    /// A lens-relative, off-camera source for specular reflections and diffuse bounce.
    /// No environment image is drawn into the camera background.
    private func lightArchive(_ archive: Entity, in observer: Entity) async {
        let options = [kCGImageSourceShouldAllowFloat: true] as CFDictionary
        guard let url = Bundle.main.url(forResource: "Studio", withExtension: "exr"),
              let input = CGImageSourceCreateWithURL(url as CFURL, nil),
              let pixels = CGImageSourceCreateImageAtIndex(input, 0, options),
              let light = try? await EnvironmentResource(equirectangular: pixels, withName: "Archive studio") else {
            #if targetEnvironment(simulator)
            recordLighting("direct lights only")
            #endif
            return
        }
        guard !Task.isCancelled else { return }
        let emitter = Entity()
        observer.addChild(emitter)
        var studio = ImageBasedLightComponent(source: .single(light), intensityExponent: 0.55)
        // Rotate the studio with the other observer lights, not the shelves.
        studio.inheritsRotation = true
        emitter.components.set(studio)
        archive.components.set(ImageBasedLightReceiverComponent(imageBasedLight: emitter))
        ArchiveAudit.record("studio-installed")
        #if targetEnvironment(simulator)
        recordLighting("studio \(pixels.width)x\(pixels.height) bpc=\(pixels.bitsPerComponent)")
        #endif
    }

    #if targetEnvironment(simulator)
    private func recordLighting(_ message: String) {
        let state = FileManager.default.temporaryDirectory.appendingPathComponent("archive-light")
        let maps = ArchiveBinding.contactMapCount
        let report = message + " " + BoundEdition.materialReport + " contactMaps=\(maps)"
        try? report.write(to: state, atomically: true, encoding: .utf8)
    }
    #endif

    // Attach to the stationary slot, outside the spine and its hit target.
    private func markSlot(_ slot: Entity, size: SIMD3<Float>) {
        let frame = Entity()
        frame.name = "location-frame"
        frame.position.z = size.z * 0.5 + 0.018
        let ice = UnlitMaterial(color: UIColor(red: 0.29, green: 0.92, blue: 1, alpha: 1))
        let gold = UnlitMaterial(color: UIColor(red: 1, green: 0.75, blue: 0.32, alpha: 1))
        let bar = MeshResource.generateBox(size: [0.008, 0.056, 0.006], cornerRadius: 0.002)
        let cap = MeshResource.generateBox(size: [size.x * 0.33, 0.008, 0.006], cornerRadius: 0.002)
        for x: Float in [-1, 1] {
            for y: Float in [-1, 1] {
                let side = ModelEntity(mesh: bar, materials: [ice])
                side.position = [x * (size.x / 2 + 0.009), y * (size.y / 2 - 0.028), 0]
                frame.addChild(side)
                let tip = ModelEntity(mesh: cap, materials: [gold])
                tip.position = [x * (size.x * 0.335 + 0.009), y * (size.y / 2 - 0.004), 0]
                frame.addChild(tip)
            }
        }
        slot.addChild(frame)
        let still = reduced
        if !still { frame.scale = [1.55, 1.18, 1] }
        Task { @MainActor [weak frame] in
            defer { frame?.removeFromParent() }
            if !still {
                try? await Task.sleep(for: .milliseconds(850))
                guard let target = frame, let parent = target.parent else { return }
                var pose = target.transform
                pose.scale = [1, 1, 1]
                target.move(to: pose, relativeTo: parent, duration: 0.55, timingFunction: .easeOut)
            }
            try? await Task.sleep(for: .seconds(4))
        }
    }

    private var tierCount: Int { min(8, max(1, (store.racks.count + 3) / 4)) }

    func buildGalleries(root: Entity) {
        if let hall = root.children.first(where: { $0.name == "atrium" }),
           hall.findEntity(named: "tiers-\(tierCount)") == nil {
            hall.removeFromParent()
            LibraryHall.install(in: root, bindings: [], tiers: tierCount)
        }
        let books = store.display
        let stamp = Entity()
        stamp.name = "racks-\(store.revision)"
        root.addChild(stamp)
        // The lip and printed volumes sit directly on the lattice crosspieces.
        let radius = ArchiveLattice.pitch
        func position(_ x: Float, _ r: Float, _ y: Float) -> SIMD3<Float> {
            [x, y, -r]
        }
        let trim = SimpleMaterial(color: UIColor(red: 0.58, green: 0.48, blue: 0.34, alpha: 1), roughness: 0.32, isMetallic: true)
        let pages = BoundEdition.leaves()

        // No cabinet, solid back or floor. Split rails let light from the
        // perpendicular book galleries pass through the foreground.
        let spineMesh = BoundEdition.roundBack()
        let rail = LibraryHall.Ledge()
        let guide = MeshResource.generateBox(size: [4.4, 0.005, 0.012])
        for section in LibrarySection.allCases {
            let row = section.rawValue
            let indices = books.indices.filter { books[$0].address.section == section }
            let slots = Dictionary(uniqueKeysWithValues: indices.map { (books[$0].address.slot, $0) })
            let gallery = Entity()
            gallery.name = "gallery"
            gallery.orientation = simd_quatf(angle: -ArchiveCourse.bearing(row), axis: [0, 1, 0])
            root.addChild(gallery)
            let y = ArchiveLattice.ledge
            let plankTop = y + 0.0185
            let rowLayout = GalleryPacking(section, slots: Array(slots.keys))
            let plank = rail.make(row: rowLayout, occupiedOnly: true)
            plank.position = position(0, radius, y - 0.002)
            gallery.addChild(plank)
            let strip = ModelEntity(mesh: guide, materials: [trim])
            strip.position = position(0, radius - 0.18, y + 0.012)
            gallery.addChild(strip)
            let rackIndex = store.floor * 4 + row
            let motif = store.racks.indices.contains(rackIndex) ? store.racks[rackIndex].groupID : ""
            let sign = ArchiveBinding.plaque(for: section, label: store.label(section), motif: motif)
            sign.name = "plate|\(row)|" + store.label(section)
            sign.scale = [0.396, 0.396, 1]
            sign.position = position(0, radius - 0.19, y - 0.069)
            gallery.addChild(sign)
            // Share the exact catalogue address with the incoming edition. Leave
            // unused directions on partially built levels open to the atrium.
            if store.racks.indices.contains(store.floor * 4 + row) {
                for slot in ShelfAddress.emptySlots(section, firstFloor: store.floor == 0, occupied: Set(slots.keys)) {
                    gallery.addChild(StarJacket.make(row: row, slot: slot, base: plankTop, radius: radius))
                }
            }
            for binding in rowLayout.books {
                let i = binding.slot
                let w = binding.width, h = binding.height, depth = binding.depth, lean = binding.tilt
                let foot = (h * cos(lean) + w * abs(sin(lean))) / 2
                let pos = position(binding.x, radius + binding.setback, plankTop + foot)
                if let index = slots[i] {
                    let slot = Entity()
                    slot.name = "book-slot"
                    slot.position = pos
                    slot.addChild(ShelfVolume.make(book: books[index], size: [w, h, depth],
                                                   back: spineMesh, pages: pages))
                    ShelfVolume.installLightWell(in: slot, size: [w, h, depth])
                    let editionLabel = Entity()
                    editionLabel.name = "edition-title|" + books[index].title
                    slot.addChild(editionLabel)
                    if books[index].storageKey == store.beaconKey {
                        markSlot(slot, size: [w, h, depth])
                        ArchiveAudit.record("located-" + String(store.floor + 1) + "-" + books[index].address.number)
                    }
                    gallery.addChild(slot)
                    continue
                }
            }
        }
    }
}
