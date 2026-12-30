import Foundation

/// Pure single-session contract. This is NOT an audio session, queue, or
/// native owner. Caller facts such as cessation are abstract observations.
@MainActor final class AudioSessionOwnershipModel {
    struct Lease: Equatable {
        fileprivate let instance: UUID
        let voice: UUID
        let generation: UUID
    }
    enum RequestKind: Equatable { case speech, studio, sentencePause }
    struct Request: Equatable {
        fileprivate let instance: UUID
        let lease: Lease
        let nonce: UUID
        let kind: RequestKind
    }
    enum Phase: Equatable { case idle, awaitingActivation, active, ending, hold }
    private let instance = UUID()
    private(set) var phase: Phase = .idle
    private(set) var current: Lease?
    private(set) var request: Request?

    /// No implicit handoff: an active or uncertain old lease cannot be replaced.
    func explicitPlay(voice: UUID) -> Lease? {
        guard phase == .idle, current == nil else { return nil }
        let lease = Lease(instance: instance, voice: voice, generation: UUID())
        current = lease
        phase = .awaitingActivation
        return lease
    }
    private func matches(_ lease: Lease) -> Bool {
        lease.instance == instance && current == lease
    }
    /// Abstract result of activation, never a command or proof of native state.
    func activationResult(_ lease: Lease, accepted: Bool) -> Bool {
        guard matches(lease), phase == .awaitingActivation else { return false }
        phase = accepted ? .active : .hold
        return accepted
    }
    /// Nomination is synchronous in this model, not a deferred callback.
    /// Existing request must have ended before a successor can be nominated.
    func nominate(_ lease: Lease, kind: RequestKind) -> Request? {
        guard matches(lease), phase == .active, request == nil else { return nil }
        let next = Request(instance: instance, lease: lease, nonce: UUID(), kind: kind)
        request = next
        return next
    }
    func accepts(_ token: Request) -> Bool {
        phase == .active && token.instance == instance &&
        matches(token.lease) && request == token
    }
    /// Intermediate completion clears only the matching request. Lease survives
    /// gaps, sentence pause and successors; no global release is implied.
    func requestEnded(_ token: Request, final: Bool) -> Bool {
        guard accepts(token) else { return false }
        request = nil
        if final { phase = .ending }
        return true
    }
    /// Stop/route/interruption for a specifically identified current lease.
    /// Invalidates callbacks, but does not authorize a later lease yet.
    func beginEnd(_ lease: Lease) -> Bool {
        guard matches(lease), phase == .active || phase == .awaitingActivation else { return false }
        request = nil
        phase = .ending
        return true
    }
    /// Abstract owner confirms release of the exact ending lease.
    /// False/unknown is terminal HOLD: no automatic retry or replacement.
    func releaseResult(_ lease: Lease, confirmed: Bool) -> Bool {
        guard matches(lease), phase == .ending else { return false }
        guard confirmed else { phase = .hold; return false }
        current = nil
        request = nil
        phase = .idle
        return true
    }
}
