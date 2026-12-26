import Foundation

/// Actual extracted product gate, no AVPlayer or UI simulation.
@main struct CanopyPlaybackGateChecks {
    static func main() {
        var gate = CanopyPlaybackGate()
        let first = gate.begin()
        // End or either failure channel consumes exactly one active start.
        precondition(gate.consume(first))
        precondition(!gate.consume(first))

        let second = gate.begin()
        precondition(first != second)
        precondition(!gate.consume(first)) // queued old end/failure
        precondition(gate.consume(second))
        precondition(!gate.consume(second)) // duplicate observer channel

        let cancelled = gate.begin()
        gate.cancel()
        precondition(!gate.consume(cancelled))
        let replacement = gate.begin()
        precondition(cancelled != replacement)
        precondition(!gate.consume(cancelled))
        precondition(!gate.consume(UUID()))
        precondition(gate.consume(replacement))

        let abandoned = gate.begin()
        let newer = gate.begin() // defensive same-view replacement
        precondition(abandoned != newer)
        precondition(!gate.consume(abandoned))
        precondition(gate.consume(newer))
        gate.cancel()
        gate.cancel()
        precondition(!gate.consume(newer))
        print("B02_CANOPY_PLAYBACK_GATE_HOST_OK")
    }
}
