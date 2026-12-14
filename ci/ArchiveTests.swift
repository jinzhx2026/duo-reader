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
    // A clear shaft through the axis is required for deep sight lines.
    precondition(!hall.solids.contains {
        abs($0.center.x) - $0.size.x / 2 < 1.0 && abs($0.center.y) - $0.size.y / 2 < 1.0
    })
    print("Archive: \(books.count) distant volumes, \(hall.solids.count) total solids, three open axes")
}
