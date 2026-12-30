import Foundation

@main struct StrictNewAdmissionModelFixtures {
    @MainActor static func main() {
        typealias M = StrictNewAdmissionModel
        let digest = String(repeating: "a", count: 64)
        let input = M.Input(request: UUID(), stage: UUID(), observedIdentity: UUID(),
            digest: digest, byteCount: 10, format: .epub, catalogGeneration: UUID())
        func changed(digest: String? = nil, count: Int? = nil, generation: UUID? = nil,
                     stage: UUID? = nil, identity: UUID? = nil, request: UUID? = nil,
                     format: M.Format? = nil) -> M.Input {
            M.Input(request: request ?? input.request, stage: stage ?? input.stage,
                observedIdentity: identity ?? input.observedIdentity, digest: digest ?? input.digest,
                byteCount: count ?? input.byteCount, format: format ?? input.format,
                catalogGeneration: generation ?? input.catalogGeneration)
        }
        let rejected = M(), other = M()
        let ticket = rejected.begin(input, membership: .absent)!
        let foreign = other.begin(input, membership: .absent)!
        precondition(!rejected.finish(foreign, observed: input, membership: .absent, result: .invalid))
        precondition(rejected.job == ticket && rejected.phase == .pending)
        precondition(rejected.begin(input, membership: .absent) == nil)
        precondition(rejected.finish(ticket, observed: input, membership: .absent, result: .invalid))
        precondition(rejected.phase == .rejectedObservedRetained)
        precondition(rejected.retainedObservation(input))
        precondition(!rejected.finish(ticket, observed: input, membership: .absent, result: .valid))
        precondition(rejected.phase == .rejectedObservedRetained)
        precondition(!rejected.retainedObservation(changed(identity: UUID())) && rejected.phase == .hold)
        precondition(!rejected.retainedObservation(input))
        for membership in [M.Membership.present, .unknown] {
            let model = M()
            precondition(model.begin(input, membership: membership) == nil)
            precondition(model.phase == .existingOrUnknown)
        }
        for witness in [changed(digest: String(repeating: "b", count: 64)),
                        changed(count: 11), changed(generation: UUID()), changed(stage: UUID()),
                        changed(identity: UUID()), changed(request: UUID()), changed(format: .docx)] {
            let model = M(), t = M()
            let job = model.begin(input, membership: .absent)!
            precondition(t.begin(witness, membership: .absent) != nil)
            precondition(!model.finish(job, observed: witness, membership: .absent, result: .invalid))
            precondition(model.phase == .hold && model.job == nil)
        }
        for membership in [M.Membership.present, .unknown] {
            let model = M()
            let job = model.begin(input, membership: .absent)!
            precondition(!model.finish(job, observed: input, membership: membership, result: .valid))
            precondition(model.phase == .hold)
        }
        let missing = M()
        let m = missing.begin(input, membership: .absent)!
        precondition(!missing.finish(m, observed: nil, membership: .absent, result: .invalid))
        precondition(missing.phase == .hold)
        let bad = M()
        precondition(bad.begin(changed(digest: "not hex"), membership: .absent) == nil)
        precondition(bad.phase == .hold)
        let candidate = M()
        let c = candidate.begin(input, membership: .absent)!
        precondition(candidate.finish(c, observed: input, membership: .absent, result: .valid))
        precondition(candidate.phase == .candidateOnly && !candidate.retainedObservation(input))
        let unavailable = M()
        let u = unavailable.begin(input, membership: .absent)!
        precondition(unavailable.finish(u, observed: input, membership: .absent, result: .unavailable))
        precondition(unavailable.phase == .hold)
        print("DUO_STRICT_NEW_ADMISSION_ABSTRACT_MODEL_FIXTURE_OK")
    }
}
