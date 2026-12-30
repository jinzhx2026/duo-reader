import Foundation

/// Dormant process-global ownership mechanism; no integration into LampVoice.
@MainActor protocol LampMediaSessionBackend: AnyObject {
    func configurePlaybackSpokenAudio() throws
    func activate() throws
    func deactivateNotifyingOthers() throws
}

@MainActor final class LampMediaSessionGate {
    struct Lease: Equatable {
        fileprivate let gate: UUID
        let owner: UUID
        let generation: UUID
    }

    enum Phase: Equatable { case idle, acquiring, active, releasing, hold }
    enum AcquireResult: Equatable { case acquired(Lease), refused, held }
    enum ReleaseResult: Equatable { case released, stale, held }

    private let identity = UUID()
    private let backend: any LampMediaSessionBackend
    private(set) var phase: Phase = .idle
    private(set) var current: Lease?

    init(backend: any LampMediaSessionBackend) { self.backend = backend }

    /// Only an authenticated explicit playback intent may call this method.
    /// A second owner, even the same voice, cannot steal or refresh a lease.
    func beginExplicit(owner: UUID) -> AcquireResult {
        guard phase == .idle, current == nil else { return .refused }
        let lease = Lease(gate: identity, owner: owner, generation: UUID())
        current = lease
        phase = .acquiring
        do {
            try backend.configurePlaybackSpokenAudio()
            try backend.activate()
            precondition(phase == .acquiring && current == lease)
            phase = .active
            return .acquired(lease)
        } catch {
            // Activation may have partially succeeded: no retry or cleanup guess.
            phase = .hold
            return .held
        }
    }

    /// Continuations may inspect a captured token; they cannot acquire a new one.
    func isCurrent(_ lease: Lease) -> Bool {
        phase == .active && lease.gate == identity && current == lease
    }

    /// Call only after this exact owner's pending requests have been stopped.
    /// A stale/foreign/duplicate token causes zero backend operations.
    func close(_ lease: Lease) -> ReleaseResult {
        guard isCurrent(lease) else { return .stale }
        phase = .releasing
        do {
            try backend.deactivateNotifyingOthers()
            precondition(phase == .releasing && current == lease)
            current = nil
            phase = .idle
            return .released
        } catch {
            // Do not clear ownership on an uncertain native deactivation.
            phase = .hold
            return .held
        }
    }
}
