import Foundation
#if canImport(simd)
import simd

/// Independent reference using the original forward rotations. Compare
/// camera-space positions, lamp-to-spine vectors and the pickup destination.
private func testObserver(_ view: ArchiveCourse.Camera) {
    let q = view.observerOrientation
    let spin = simd_quatf(angle: view.yaw, axis: [0, 1, 0])
    let tilt = simd_quatf(angle: view.pitch, axis: [1, 0, 0])
    let roll = simd_quatf(angle: view.roll, axis: [0, 0, 1])
    let lamp: SIMD3<Float> = [-1.75, 0.96, -1.52]
    let camera = q.act(view.position)
    for point: SIMD3<Float> in [[0, 0, -4.4], [4.4, -0.3, 0.13], [0.2, 3.7, 12], [-3.3, -1.2, 0]] {
        let old = roll.act(tilt.act(spin.act(point)))
        let current = q.inverse.act(point - camera)
        precondition(simd_length(current - (old - view.position)) < 0.00005)
        let lampVector = q.inverse.act(q.act(lamp) - point)
        precondition(simd_length(lampVector - (lamp - old)) < 0.00005)
        let ray = simd_normalize(point - camera)
        precondition(simd_length(q.inverse.act(ray) - simd_normalize(old - view.position)) < 0.00005)
    }
    let target = q.act(view.position + SIMD3<Float>(0, 0, -0.83))
    precondition(simd_length(q.inverse.act(target - camera) - SIMD3<Float>(0, 0, -0.83)) < 0.00005)
}
#endif

func testArchive() {
    var priorX: Float = -1
    for i in 0...100 {
        let p = SpineProfile(Float(i) / 100)
        precondition(p.x > priorX && abs(p.x) <= 0.50001)
        precondition(p.nz > 0 && abs(p.nx*p.nx + p.nz*p.nz - 1) < 0.00001)
        precondition(p.z >= 0 && p.z <= 0.18001)
        if i == 0 || i == 100 { precondition(p.z == 0) }
        if i == 50 { precondition(abs(p.z - 0.18) < 0.00001) }
        priorX = p.x
    }
    for left in 0...3 {
        for right in 0...3 {
            let contact = GalleryPacking.Contact(left: left, right: right)
            let reverse = GalleryPacking.Contact(left: right, right: left)
            for u in stride(from: Float(0), through: 1, by: 0.025) {
                let amount = contact.exposure(u: u, height: 0.5)
                precondition(amount > 0 && amount <= 1)
                precondition(abs(amount - reverse.exposure(u: 1 - u, height: 0.5)) < 0.0001)
                precondition(contact.exposure(u: u, height: 0) < amount)
                precondition(contact.exposure(u: u, height: 1) >= amount)
            }
        }
    }
    let edge = GalleryPacking.Contact(left: 3, right: 0)
    precondition(edge.exposure(u: 0.05, height: 0.5) < edge.exposure(u: 0.95, height: 0.5))
    let booksByKey: [(String, LibraryText)] = [("z", .harbor), ("b", .maps), ("f", .river),
                                               ("w", .night), ("c", .harbor), ("x", .harbor)]
    let library = LibraryCatalog(booksByKey)
    precondition(library.addresses == LibraryCatalog(booksByKey.reversed()).addresses)
    precondition(library.addresses["z"]?.section == .literature)
    precondition(library.addresses["b"]?.section == .cartography)
    precondition(library.addresses["f"]?.section == .geography)
    precondition(library.addresses["w"]?.section == .astronomy)
    precondition(Set(["c", "x", "z"].compactMap { library.addresses[$0]?.slot }) == [25, 28, 22])
    let unseen = LibraryText(subjects: ["地图"], pages: ["北极星的星光穿过大气。"])
    precondition(LibrarySection.classify(unseen) == .astronomy)
    let ambiguous = LibraryText(subjects: [], pages: ["星轨与银河，图例和比例尺"])
    precondition(LibrarySection.classify(ambiguous) == nil)
    let many = LibraryCatalog((0..<18).map { (String($0), .river) })
    precondition(many.pending.count == 1 && Set(many.addresses.values.map(\.slot)).count == 17)
    for section in LibrarySection.allCases {
        precondition(LibrarySection.find(section.name + "馆") == section)
        let a = ArchiveCourse.bearing(section.rawValue)
        precondition(LibrarySection.nearest(x: sin(a), z: -cos(a)) == section)
        precondition(Set(section.neighbors).count == 24)
        for reserved in [[25], [4,19,22,25,28,46], Array(stride(from: 1, through: 49, by: 3))] {
            let row = GalleryPacking(section, slots: reserved)
            precondition(row.books.count == 51)
            for slot in reserved {
                precondition(row.contact(at: slot - 1).right == 0)
                precondition(row.contact(at: slot + 1).left == 0)
            }
            if reserved == [25] {
                typealias Mask = GalleryPacking.Ledge
                let field = Mask(row: row).visibility
                let middle = Mask.height / 2 * Mask.width
                precondition(field.count == Mask.height * Mask.width)
                // No baked shadow is left in the extraction slot.
                precondition(field[middle + Mask.width / 2] == 255)
                for i in [24, 26] {
                    let b = row.books[i]
                    let x = b.x + b.height * sin(b.tilt) / 2
                    let sample = Int((x / ArchiveLattice.pitch + 0.5) * Float(Mask.width))
                    precondition(field[middle + sample] < 35)
                }
                for offset in 1...12 {
                    precondition(field[middle + Mask.width / 2 + offset] <= field[middle + Mask.width / 2 + offset - 1])
                }
            }
            var end: Float = -2.2
            for book in row.books {
                let span = book.width * cos(book.tilt) + book.height * abs(sin(book.tilt))
                precondition(book.x - span / 2 >= end - 0.0001 && book.width > 0.01)
                if reserved.contains(book.slot) { precondition(book.tilt == 0 && book.width == 0.104) }
                end = book.x + span / 2
            }
            precondition(end <= 2.2)
        }
        // Check every facet before mesh construction. The instrument
        // remains behind the extraction path, never in the camera bay.
        let rods = GalleryLandmark(section).rods
        precondition(!rods.isEmpty && rods.count < 2000)
        var heights = [Float](), depths = [Float]()
        for rod in rods {
            let delta = rod.b - rod.a
            precondition(rod.width > 0 && abs(delta.x) + abs(delta.y) + abs(delta.z) > 0.0001)
            for point in [rod.a, rod.b] {
                precondition(point.x.isFinite && point.y.isFinite && point.z.isFinite)
                precondition(LibrarySection.nearest(x: point.x, z: point.z) == section)
                let depth = max(abs(point.x), abs(point.z))
                precondition(depth - rod.width > ArchiveLattice.pitch + 1.25)
                depths.append(depth)
                if abs(point.y) < 1.4 { heights.append(point.y) }
            }
        }
        precondition(depths.max()! - depths.min()! > 0.37 && heights.max()! - heights.min()! > 0.48)
        print("Gallery", section.code, section.title, rods.count, "facets clear of shelf")
        for i in 0..<51 {
            precondition(section.neighbors.contains(LibrarySection.bindings[section.binding(i)]))
        }
    }
    print("Catalog: four text-based sectors, mixed headings, ties, shuffled input and shared slots")
    // Keep a clear slot for the entire turn, including taller neighbouring
    // bindings. The camera and the shelf are aligned throughout extraction.
    var lastExposure: Float = 0
    for i in 0...1000 {
        let f = Float(i) / 1000
        let pose = BookTransit.Extraction(f)
        let exposure = pose.aperture(depth: GalleryPacking.editionDepth)
        precondition(exposure >= lastExposure && exposure <= 1)
        if i == 0 { precondition(exposure == 0) }
        if pose.side > 0 { precondition(exposure == 1) }
        lastExposure = exposure
        let angle = 1.41 * pose.turn
        let halfDepth = 0.1465 * cos(angle) + 0.052 * sin(angle)
        let halfWidth = 0.052 * cos(angle) + 0.1465 * sin(angle)
        let distance = (4.4 - 0.052 - 2.83 - pose.pull) * (1 - pose.turn) + 0.83 * pose.turn
        if pose.side > 0 || pose.turn > 0 {
            // Even the back corner stays ahead of the forward-most fore-edge.
            precondition(4.4 - 2.83 - distance - halfDepth > 0.22)
        }
        if (410...490).contains(i) { precondition(pose.side - halfWidth > 0.058) }
        let halfFrame = (distance - halfDepth) * tan(Float.pi / 6) * (466.0 / 678.0)
        precondition(pose.side + halfWidth < halfFrame)
    }
    print("Transit: 1001 poses clear the shelf, expose the slot and stay inside the Duo cover")
    for i in 0...120 {
        let t = Double(i) * BookTransit.duration / 120
        let outward = BookTransit.demonstration(t)
        let back = BookTransit.demonstration(2 * BookTransit.duration + BookTransit.handoff - t)
        precondition(abs(outward.focus - back.focus) < 0.00001)
        precondition(abs(outward.progress - back.progress) < 0.00001)
        precondition(outward.progress == 0 || outward.focus == 1)
        let lit = BookTransit.Extraction(outward.progress).aperture(depth: GalleryPacking.editionDepth)
        let dim = BookTransit.Extraction(back.progress).aperture(depth: GalleryPacking.editionDepth)
        precondition(abs(lit - dim) < 0.0001)
        let source = ArchiveCourse().rotating(for: t * 97)
        for index in 0..<4 {
            let zone = LibrarySection.allCases[index]
            let reached = source.browsing(zone, fraction: 1)
            precondition(abs(reached.yaw - source.yaw) <= .pi + 0.0001)
            precondition(cos(reached.yaw - ArchiveCourse.bearing(index)) > 0.99999)
            precondition(reached.zoom == 0.34 && reached.inspection == 1 && reached.approach == 0)
            let lens = reached.camera
            let depth = 4.20 * cos(0.192 as Float) + lens.position.z
            let projected = 0.44 / (2 * depth * tan(lens.fov * .pi / 360))
            precondition(projected > 0.345 && projected < 0.38)
            let side = reached.browsing(LibrarySection.allCases[(index + 1) % 4], fraction: 0.45)
            precondition(side.inspection == 0 && side.approach == 0)
            let taken = reached.aimed(at: index, fraction: outward.focus)
            precondition(abs(taken.camera.position.z - lens.position.z) < 0.00001)
            precondition(source.browsing(zone, fraction: 0) == source)
            let pose = source.aimed(at: index, fraction: outward.focus)
            #if canImport(simd)
            testObserver(source.camera)
            testObserver(lens)
            testObserver(side.camera)
            testObserver(pose.camera)
            #endif
            precondition(abs(pose.yaw - source.yaw) <= .pi + 0.0001)
            if outward.progress > 0 {
                precondition(cos(pose.yaw - ArchiveCourse.bearing(index)) > 0.99999)
                precondition(pose.pitch == 0 && pose.roll == 0 && pose.approach == 1)
            }
        }
    }
    #if canImport(simd)
    print("Observer: 1936 poses retain camera, key light, viewing ray and handoff")
    #endif
    print("Transit: 121 matching outbound and return positions")
    precondition(ArchiveCourse.entrance(3.1) == ArchiveCourse())
    precondition(ArchiveCourse().rotating(for: 0) == ArchiveCourse())
    precondition(ArchiveCourse.demonstration(4).yaw == 2 * .pi)
    precondition(ArchiveCourse.demonstration(4.5).pitch > 1.4)
    precondition(ArchiveCourse.demonstration(5.5).pitch < -1.4)
    print("Archive: four bearings, shortest turn, full circuit and vertical views")
    let hall = ArchiveLattice()
    let books = hall.solids.filter { $0.isBook }
    for section in LibrarySection.allCases {
        let cases = books.filter { book in
            let c = book.center
            return LibrarySection.nearest(x: c.x, z: c.z) == section &&
                max(abs(c.x),abs(c.z)) > 8.3 && max(abs(c.x),abs(c.z)) < 9.3 &&
                min(abs(c.x),abs(c.z)) < 1.9 && abs(c.y) < 1.8
        }
        precondition(cases.count >= 2 * 8 * 14)
    }
    let finishes = Set(hall.solids.map { $0.surface.rawValue })
    precondition(books.count > 1000)
    precondition(finishes.count == ArchiveLattice.Surface.allCases.count)
    for solid in hall.solids {
        for i in 0..<3 {
            precondition(solid.size[i] > 0 && solid.center[i].isFinite)
        }
    }
    for axis in 0..<3 {
        precondition(hall.solids.contains { $0.size[axis] > 20 })
    }
    // Clear the observer's seat and look for real volumes in every direction.
    // A frontal backdrop would fail the positive-Z and overhead checks.
    precondition(!hall.solids.contains { solid in
        (0..<3).allSatisfy { abs(solid.center[$0]) - solid.size[$0] / 2 < 1.14 }
    })
    for axis in 0..<3 {
        for sign: Float in [-1, 1] {
            let stations = Set(hall.solids.compactMap { solid -> Int? in
                let distance = solid.center[axis] * sign / ArchiveLattice.pitch
                guard distance > 3, solid.size[axis] == 0.55 else { return nil }
                return Int(floor(distance))
            })
            precondition(stations == Set(3...12))
            let outward = books.filter { sign * $0.center[axis] > ArchiveLattice.pitch }
            precondition(outward.count > 300)
        }
    }
    for x in [-1, 1] {
        for y in [-1, 1] {
            for z in [-1, 1] {
                precondition(books.contains { $0.center.x * Float(x) > 1 &&
                    $0.center.y * Float(y) > 1 && $0.center.z * Float(z) > 1 })
            }
        }
    }
    print("Archive: \(books.count) distant volumes, \(hall.solids.count) total solids, three open axes")
}
