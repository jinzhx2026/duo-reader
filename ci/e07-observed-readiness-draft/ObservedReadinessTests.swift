import Foundation

@main
enum ObservedReadinessTests {
    static func main() {
        let consent = UUID()
        let pair = LocalInsightPair(topic: "原文",
            first: .init(key: "first", paragraph: 0, title: "甲", quote: "甲文真实原句。"),
            second: .init(key: "second", paragraph: 1, title: "乙", quote: "乙文真实原句。"))
        func context(_ available: Bool) -> LocalInsightRequestState.Context {
            .init(consent: consent, pair: pair, available: available, active: true, cancelled: false)
        }
        var state = LocalInsightRequestState()
        func observed(_ value: Bool, state: inout LocalInsightRequestState) {
            let ticket = state.availabilityTicket
            state.observeAvailability(value, for: ticket)
        }
        state.begin(context(true))
        let initial = state.pending!
        state.complete(initial, in: context(true), evidence: true, text: "synthetic answer")
        precondition(state.visible(in: context(true)) == "synthetic answer")
        // Merely projecting context unavailable is insufficient: this is the
        // preimage behavior, which can show the same answer on recovery.
        precondition(state.visible(in: context(false)) == nil)
        precondition(state.visible(in: context(true)) == "synthetic answer")
        observed(false, state: &state)
        observed(true, state: &state)
        precondition(state.pending == nil && state.visible(in: context(true)) == nil,
                     "observed readiness recovery is not a fresh grant/request")
        state.begin(context(true))
        let waiting = state.pending!
        observed(false, state: &state)
        observed(true, state: &state)
        precondition(!state.permits(waiting, in: context(true)) && state.pending == nil)
        state.complete(waiting, in: context(true), evidence: true, text: "stale")
        precondition(state.visible(in: context(true)) == nil)
        state.begin(context(true))
        let fresh = state.pending!
        state.complete(waiting, in: context(true), evidence: true, text: "late stale")
        state.abandon(waiting)
        state.observeAvailability(false, for: waiting)
        state.observeAvailability(false, for: nil)
        observed(true, state: &state)
        precondition(state.pending == fresh, "positive readiness cannot clear or replace fresh explicit work")
        state.complete(fresh, in: context(true), evidence: true, text: "fresh")
        precondition(state.visible(in: context(true)) == "fresh")
        observed(true, state: &state)
        precondition(state.visible(in: context(true)) == "fresh")
        observed(false, state: &state)
        observed(false, state: &state)
        precondition(state.visible(in: context(true)) == nil)
        print("E07_OBSERVED_READINESS_ONLY_OK")
    }
}
