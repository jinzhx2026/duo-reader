import Foundation

// Test-only memory journal around the exact owner controller guard. No I/O,
// callback closure, ACK, receipt, environment admission or host identity claim.
@MainActor
final class D09ControllerOutcomeJournal {
    enum Phase: Equatable { case bind, delegate }
    enum NotInvoked: Equatable { case priorFailure, wrongSession, missingPresentation }
    enum GuardOutcome: Equatable {
        case notInvoked(NotInvoked)
        case bindAccepted
        case bindRejected
        case callbackBlocked
        case callbackObserved(D09ControllerBinding.Row)
    }
    struct Attempt: Equatable {
        let ordinal: Int
        let phase: Phase
        let session: UUID?
        let presentation: UUID?
        let kind: D09ControllerBinding.Kind?
        let count: Int?
        let matched: Bool?
        let completionAvailable: Bool?
        let payloadValid: Bool?
        let guardOutcome: GuardOutcome
    }

    private let binding: D09ControllerBinding
    let expectedSession: UUID
    private(set) var attempts = [Attempt]()
    private(set) var failed = false
    private(set) var overflow = false

    // The separately admitted test-only owner must create a fresh guard and
    // supply the externally admitted expected session explicitly.
    init(binding: D09ControllerBinding, expectedSession: UUID) {
        self.binding = binding
        self.expectedSession = expectedSession
    }
    private func reserve() -> Bool {
        if attempts.count >= 12 {
            overflow = true
            failed = true
            return false
        }
        return true
    }
    private func refusal(session: UUID?, presentation: UUID?) -> NotInvoked? {
        if failed { return .priorFailure }
        if session != expectedSession { return .wrongSession }
        if presentation == nil { return .missingPresentation }
        return nil
    }

    func bind(controller: AnyObject, session: UUID?, presentation: UUID?) {
        guard reserve() else { return }
        let outcome: GuardOutcome
        if let reason = refusal(session: session, presentation: presentation) {
            outcome = .notInvoked(reason)
        } else if let presentation {
            outcome = binding.bind(controller: controller, presentation: presentation)
                ? .bindAccepted : .bindRejected
        } else {
            outcome = .notInvoked(.missingPresentation)
        }
        attempts.append(Attempt(ordinal: attempts.count + 1, phase: .bind,
            session: session, presentation: presentation, kind: nil,
            count: nil, matched: nil, completionAvailable: nil, payloadValid: nil,
            guardOutcome: outcome))
        if outcome != .bindAccepted { failed = true }
    }

    func observe(controller: AnyObject, session: UUID?, presentation: UUID?,
                 kind: D09ControllerBinding.Kind, count: Int, matched: Bool,
                 completionAvailable: Bool) {
        guard reserve() else { return }
        let payloadValid = kind == .selected ? count == 1 && matched : count == 0 && !matched
        let outcome: GuardOutcome
        if let reason = refusal(session: session, presentation: presentation) {
            outcome = .notInvoked(reason)
        } else if let presentation {
            // The *same* real delegate's controller is forwarded once to the
            // unchanged owner guard. Its result is not inferred or synthesized.
            switch binding.observe(controller: controller, presentation: presentation,
                                   kind: kind, completionAvailable: completionAvailable) {
            case .blocked: outcome = .callbackBlocked
            case .observed(let row): outcome = .callbackObserved(row)
            }
        } else {
            outcome = .notInvoked(.missingPresentation)
        }
        attempts.append(Attempt(ordinal: attempts.count + 1, phase: .delegate,
            session: session, presentation: presentation, kind: kind,
            count: count, matched: matched, completionAvailable: completionAvailable,
            payloadValid: payloadValid, guardOutcome: outcome))
        // Owner acceptance and payload admission are separate facts.
        if case .callbackObserved = outcome {
            if !payloadValid { failed = true }
        } else {
            failed = true
        }
    }

    // Inert structural result only. Requires all six exact raw attempts, not
    // merely the owner's three accepted delegate rows. Not a native receipt.
    var structuralJournalComplete: Bool {
        guard !failed, !overflow, binding.structuralPrefixComplete, attempts.count == 6 else { return false }
        let kinds: [D09ControllerBinding.Kind] = [.selected, .cancelled, .cancelled]
        var presentations = Set<UUID>()
        for i in 0..<3 {
            let bound = attempts[2*i], raw = attempts[2*i+1]
            guard let presentation = bound.presentation, presentations.insert(presentation).inserted,
                  bound.ordinal == 2*i+1, raw.ordinal == 2*i+2,
                  bound.phase == .bind, raw.phase == .delegate,
                  bound.session == expectedSession, raw.session == expectedSession,
                  raw.presentation == presentation, bound.guardOutcome == .bindAccepted,
                  bound.kind == nil, bound.count == nil, bound.matched == nil,
                  bound.completionAvailable == nil, bound.payloadValid == nil,
                  raw.kind == kinds[i], raw.completionAvailable == true, raw.payloadValid == true,
                  raw.count == (i == 0 ? 1 : 0), raw.matched == (i == 0),
                  raw.guardOutcome == .callbackObserved(.init(presentation: presentation, ordinal: i+1, kind: kinds[i]))
            else { return false }
        }
        return true
    }
}
