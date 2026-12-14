import Foundation

func testArchive() {
    for i in 0...120 {
        let t = Double(i) * BookTransit.duration / 120
        let outward = BookTransit.demonstration(t).progress
        let back = BookTransit.demonstration(2 * BookTransit.duration + BookTransit.handoff - t).progress
        precondition(abs(outward - back) < 0.00001)
    }
    print("Transit: 121 matching outbound and return positions")
    let hall = ArchiveLattice()
    let books = hall.solids.filter { $0.isBook }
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
