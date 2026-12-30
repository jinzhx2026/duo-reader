import Foundation

/// Synthetic one-operation decision model only: no actual file, owner, digest
/// computation, directory access, catalog mutation or parser invocation.
@MainActor final class StrictNewAdmissionModel {
    enum Format: Equatable { case epub, docx }
    struct Input: Equatable {
        let request: UUID
        let stage: UUID
        let observedIdentity: UUID
        let digest: String
        let byteCount: Int
        let format: Format
        let catalogGeneration: UUID
    }
    enum Membership: Equatable { case absent, present, unknown }
    enum Result: Equatable { case valid, invalid, unavailable }
    struct Job: Equatable {
        fileprivate let instance: UUID
        fileprivate let nonce: UUID
        let input: Input
    }
    enum Phase: Equatable {
        case idle, pending, existingOrUnknown, rejectedObservedRetained, candidateOnly, hold
    }
    private let instance = UUID()
    private(set) var phase: Phase = .idle
    private(set) var job: Job?
    private var retained: Input?

    private func valid(_ input: Input) -> Bool {
        let digest = Array(input.digest.utf8)
        return input.byteCount > 0 && digest.count == 64 &&
            digest.allSatisfy { (48...57).contains($0) || (97...102).contains($0) }
    }

    /// Caller-projected metadata is not real source/admission authority.
    /// Membership must be established outside this model. Non-absent never
    /// authorizes strict processing and does not route any existing book.
    func begin(_ input: Input, membership: Membership) -> Job? {
        guard phase == .idle else { return nil }
        guard valid(input) else { phase = .hold; return nil }
        guard membership == .absent else {
            phase = .existingOrUnknown
            return nil
        }
        let next = Job(instance: instance, nonce: UUID(), input: input)
        job = next
        phase = .pending
        return next
    }

    /// Exact metadata witness is required at the decision boundary. A stale
    /// token is not allowed to retire or alter the pending current request.
    /// Valid means candidate only, never published/committed.
    @discardableResult
    func finish(_ token: Job, observed: Input?, membership: Membership,
                result: Result) -> Bool {
        guard phase == .pending, token == job, token.instance == instance else { return false }
        job = nil
        guard let observed, observed == token.input, membership == .absent else {
            phase = .hold
            return false
        }
        switch result {
        case .valid:
            phase = .candidateOnly
        case .invalid:
            retained = observed
            phase = .rejectedObservedRetained
        case .unavailable:
            phase = .hold
        }
        return true
    }

    /// A later UI message could only claim a retained *observation* while the
    /// same independently validated witness still matches. It is not proof
    /// the file exists, survives restart or is user-accessible.
    func retainedObservation(_ current: Input?) -> Bool {
        guard phase == .rejectedObservedRetained else { return false }
        guard let current, current == retained else {
            retained = nil
            phase = .hold
            return false
        }
        return true
    }
}
