
// Concatenate after ArchiveLattice.swift so the test can check private RNG state.
extension ArchiveLattice {
    static func verifyHall(tiers: Int) {
        let full = ArchiveLattice(tiers: tiers)
        let expected = full.solids.filter { !$0.isBook }
        let hall = ArchiveLattice(tiers: tiers, includePlaceholderBooks: false)
        precondition(full.random == hall.random)
        precondition(!expected.isEmpty && full.solids.count > expected.count)
        precondition(hall.solids.count == expected.count)
        for (a, b) in zip(expected, hall.solids) {
            precondition(!b.isBook && a.surface == b.surface)
            for axis in 0..<3 {
                precondition(a.center[axis].bitPattern == b.center[axis].bitPattern)
                precondition(a.size[axis].bitPattern == b.size[axis].bitPattern)
            }
        }
        print("Hall equivalent", tiers, "retained", expected.count, "skipped", full.solids.count - expected.count)
    }
}
for tiers in 1...8 { ArchiveLattice.verifyHall(tiers: tiers) }
