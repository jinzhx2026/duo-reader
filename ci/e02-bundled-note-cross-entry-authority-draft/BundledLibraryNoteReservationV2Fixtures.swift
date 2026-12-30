import Foundation

// Standalone dormant fixture; no store, source-owner lookup, product or UI.
@main
struct BundledLibraryNoteReservationV2Fixtures {
    typealias R = BundledLibraryNoteReservation

    static func opened(_ result: Result<R.Opening, R.AdmissionRejection>) -> R.Opening {
        guard case .success(let opening) = result else { preconditionFailure("expected admitted note") }
        return opening
    }

    static func refused(_ result: Result<R.Opening, R.AdmissionRejection>,
                        _ expected: R.AdmissionRejection) {
        guard case .failure(let failure) = result, failure == expected
        else { preconditionFailure("wrong admission outcome") }
    }

    @MainActor
    static func main() throws {
        let id = UUID()
        let raw = Data(#"{"page":0,"bookmarks":[1],"annotations":{"0":{"text":"甲","important":false,"quote":"灯塔 e\u0301","evidenceTerms":["灯塔","e\u0301"]},"1":{"text":"乙","important":true,"quote":"邻页","subject":""}}}"#.utf8)
        let mutated = Data((" " + String(decoding: raw, as: UTF8.self)).utf8)
        func ctx(_ generation: UUID, owner: UUID? = nil,
                 key: String = "reader.sample.e\u{0301}", edition: String = "edition e\u{0301}",
                 source: Data = Data([1,2,3]), count: Int = 2, target: Int = 0) -> R.Context {
            R.Context(libraryOwnerID: owner ?? id, generation: generation,
                      key: key, editionIdentity: edition, sourceIdentity: source,
                      pageCount: count, target: target)
        }
        func designate(_ library: R) -> R.Presentation {
            guard let p = library.designatePresentation() else { preconditionFailure("expected designation") }
            return p
        }
        func fresh(_ library: R) -> (R.Presentation, R.Context, R.Opening) {
            let p = designate(library)
            let c = ctx(p.generation)
            return (p, c, opened(library.begin(p, context: c, openingData: raw)))
        }

        let library = R(libraryOwnerID: id)
        let (first, c, a) = fresh(library)
        precondition(a.initial.text == "甲" && a.initial.quote.utf8.elementsEqual("灯塔 e\u{0301}".utf8))
        precondition(a.initial.subject == nil &&
                     a.initial.evidenceTerms?.map { Array($0.utf8) } == [Array("灯塔".utf8), Array("e\u{0301}".utf8)])
        let submitted = library.submit(a.ticket, currentContext: c, currentData: raw,
                                       intent: .save(text: "改", important: true))
        guard case .transition(.proposedReplacement(let bytes)) = submitted
        else { preconditionFailure("proposed bytes required") }
        let decoded = try StrictReadingRecordJSON.readingRecord(from: bytes)
        precondition(decoded.notes[0]?.text == "改" && decoded.notes[0]?.important == true)
        precondition(decoded.notes[0]?.quote.utf8.elementsEqual(a.initial.quote.utf8) == true)
        precondition(decoded.notes[1]?.text == "乙" && decoded.notes[1]?.subject?.isEmpty == true)
        precondition(decoded.bookmarks == [1])
        precondition(library.submit(a.ticket, currentContext: c, currentData: raw,
                                    intent: .delete) == .rejected(.notCurrent))
        refused(library.begin(first, context: c, openingData: raw), .reusedGeneration)

        // A delayed first begin after newer actual begin is rejected BEFORE
        // mutation; the newer ticket remains usable. The stale generation
        // was issued but never attempted, the precise prior defect.
        let delayed = designate(library)
        let (newer, nc, current) = fresh(library)
        refused(library.begin(delayed, context: ctx(delayed.generation), openingData: raw), .notDesignated)
        library.revokePresentation(delayed)
        refused(library.begin(first, context: c, openingData: raw), .notDesignated)
        library.revoke(a.ticket)
        precondition(library.submit(a.ticket, currentContext: nc, currentData: raw,
                                    intent: .delete) == .rejected(.notCurrent))
        precondition(library.submit(current.ticket, currentContext: nc, currentData: raw,
                                    intent: .save(text: " 甲 ", important: false)) == .transition(.unchanged))
        refused(library.begin(newer, context: nc, openingData: raw), .reusedGeneration)

        // Delayed first begin cannot retire a newer *unattempted* designation
        // either. Revoke before begin is permanent for that presentation.
        let pendingOld = designate(library)
        let pendingNew = designate(library)
        refused(library.begin(pendingOld, context: ctx(pendingOld.generation), openingData: raw), .notDesignated)
        library.revokePresentation(pendingOld)
        let pCurrent = opened(library.begin(pendingNew, context: ctx(pendingNew.generation), openingData: raw))
        library.revokePresentation(pendingNew)
        precondition(library.submit(pCurrent.ticket, currentContext: ctx(pendingNew.generation),
                                    currentData: raw, intent: .delete) == .rejected(.notCurrent))
        let closedBeforeBegin = designate(library)
        library.revokePresentation(closedBeforeBegin)
        refused(library.begin(closedBeforeBegin, context: ctx(closedBeforeBegin.generation), openingData: raw), .notDesignated)

        // A valid current designation cannot be paired with a caller-invented
        // UUID. The attempted designation remains consumed after failure.
        let forged = designate(library)
        refused(library.begin(forged, context: ctx(UUID()), openingData: raw), .invalidContext)
        refused(library.begin(forged, context: ctx(forged.generation), openingData: raw), .reusedGeneration)

        let equivalentKey = "reader.sample.\u{00E9}"
        precondition(c.key == equivalentKey && !c.key.utf8.elementsEqual(equivalentKey.utf8))
        let mismatches: [(UUID) -> R.Context] = [
            { ctx($0, key: "reader.sample.other") },
            { ctx($0, key: equivalentKey) },
            { ctx($0, edition: "edition \u{00E9}") },
            { ctx($0, source: Data([1,2,4])) },
            { ctx($0, count: 3) },
            { ctx($0, target: 1) },
            { ctx($0, owner: UUID()) },
            { _ in ctx(UUID()) }
        ]
        for mismatch in mismatches {
            let (_, currentContext, opening) = fresh(library)
            precondition(library.submit(opening.ticket, currentContext: mismatch(currentContext.generation),
                                        currentData: raw, intent: .delete) == .rejected(.contextMismatch))
            precondition(library.submit(opening.ticket, currentContext: currentContext,
                                        currentData: raw, intent: .delete) == .rejected(.notCurrent))
        }

        // Same libraryOwnerID is not sufficient to cross reference instances.
        let (ownP, ownC, mine) = fresh(library)
        let separate = R(libraryOwnerID: id)
        let (foreignP, _, foreign) = fresh(separate)
        refused(library.begin(foreignP, context: ownC, openingData: raw), .notDesignated)
        library.revokePresentation(foreignP)
        library.revoke(foreign.ticket)
        precondition(library.submit(foreign.ticket, currentContext: ownC, currentData: raw,
                                    intent: .delete) == .rejected(.notCurrent))
        refused(library.begin(ownP, context: ctx(ownP.generation, owner: UUID()), openingData: raw), .wrongOwner)
        precondition(library.submit(mine.ticket, currentContext: ownC, currentData: mutated,
                                    intent: .delete) == .transition(.rejected(.staleRecord)))
        precondition(library.submit(mine.ticket, currentContext: ownC, currentData: raw,
                                    intent: .delete) == .rejected(.notCurrent))

        // Valid new designation retires prior ticket before fresh admission;
        // failed admission cannot retry that generation.
        let (_, priorC, prior) = fresh(library)
        let bad = designate(library)
        precondition(library.submit(prior.ticket, currentContext: priorC, currentData: raw,
                                    intent: .delete) == .rejected(.notCurrent))
        refused(library.begin(bad, context: ctx(bad.generation, target: 2), openingData: raw), .invalidBounds)
        refused(library.begin(bad, context: ctx(bad.generation), openingData: raw), .reusedGeneration)

        func rejectFresh(_ expected: R.AdmissionRejection, data: Data? = nil,
                         make: (UUID) -> R.Context) {
            let p = designate(library)
            refused(library.begin(p, context: make(p.generation), openingData: data ?? raw), expected)
        }
        rejectFresh(.invalidContext) { ctx($0, key: "owned.book") }
        rejectFresh(.invalidContext) { ctx($0, key: "reader.sample.") }
        rejectFresh(.invalidContext) { ctx($0, edition: "") }
        rejectFresh(.invalidContext) { ctx($0, source: Data()) }
        let imported = Data(#"{"page":0,"bookmarks":[],"paragraphCount":2,"annotations":{"0":{"text":"甲","important":false,"quote":"原文"}}}"#.utf8)
        rejectFresh(.incompatibleRecord, data: imported) { ctx($0) }
        rejectFresh(.missingNote, data: Data(#"{"page":0,"bookmarks":[]}"#.utf8)) { ctx($0) }
        rejectFresh(.inadmissibleRecord, data: Data(#"{"page":0,"page":0,"bookmarks":[]}"#.utf8)) { ctx($0) }

        let (_, invalidC, invalid) = fresh(library)
        precondition(library.submit(invalid.ticket, currentContext: invalidC, currentData: raw,
                                    intent: .save(text: " ", important: false)) == .transition(.rejected(.invalidIntent)))
        precondition(library.submit(invalid.ticket, currentContext: invalidC, currentData: raw,
                                    intent: .delete) == .rejected(.notCurrent))

        let (lastP, lastC, last) = fresh(library)
        library.retireLibrary()
        precondition(library.submit(last.ticket, currentContext: lastC, currentData: raw,
                                    intent: .delete) == .rejected(.notCurrent))
        refused(library.begin(lastP, context: lastC, openingData: raw), .libraryRetired)
        precondition(library.designatePresentation() == nil)
        print("E02_BUNDLED_LIBRARY_RESERVATION_V2_SOURCE_FIXTURE_OK")
    }
}
