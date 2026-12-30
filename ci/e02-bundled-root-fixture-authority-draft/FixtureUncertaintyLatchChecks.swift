import Foundation

// Source-only fixture: concatenate exact private FixtureUncertaintyLatch.
// No user data, UserDefaults, write, fault injection or readback claim.
@main
struct FixtureUncertaintyLatchChecks {
    static func main() {
        var latch = FixtureUncertaintyLatch()
        let mist = "reader.sample.mist", river = "reader.sample.river"
        precondition(!latch.contains(mist) && !latch.contains(river))
        latch.mark(mist)
        precondition(latch.contains(mist) && !latch.contains(river))
        latch.mark(mist)
        precondition(latch.contains(mist))
        latch.mark(river)
        precondition(latch.contains(mist) && latch.contains(river))
        print("E02_BUNDLED_FIXTURE_UNCERTAINTY_LATCH_ONLY_OK")
    }
}
