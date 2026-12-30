import Foundation

// Dormant source-only creation lexical insertion fixture. No actual owner, store or write.
@main
struct BundledLibraryNewInsertionFixtures {
    typealias R = BundledLibraryNoteReservation
    typealias A = BundledLibrarySourceAdmission
    @MainActor
    static func main() throws {
        let id = UUID(), owner = UUID(), key = "reader.sample.mist"
        let quote = "信封上是她自己的字。"
        let raw = Data(#"{"page":0,"bookmarks":[],"visited":[0]}"#.utf8)
        let changed = Data(#"{"page":0,"bookmarks":[],"visited":[0,1]}"#.utf8)
        let occupied = Data(#"{"page":0,"bookmarks":[],"annotations":{"0":{"text":"old","important":true,"quote":"信封上是她自己的字。"}}}"#.utf8)
        let record = try StrictReadingRecordJSON.readingRecord(from: raw)
        let occupiedRecord = try StrictReadingRecordJSON.readingRecord(from: occupied)
        func edition(_ identity: UUID? = nil) -> A.Edition {
            A.Edition(key: key, editionID: identity ?? id, title: "雾港来信", author: "林晚舟",
                      text: .harbor, isOwned: false, isPreparedImport: false)
        }
        func mount(_ r: ReadingRecord? = nil) -> A.Mounted {
            A.Mounted(key: key, title: "雾港来信", text: .harbor, record: r ?? record, isImported: false)
        }
        func begin(_ r: R, _ p: R.Presentation, data: Data? = nil,
                   subject: A.NewSubjectIntent = .topic("信封")) -> Result<R.NewOpening,R.NewAdmissionRejection> {
            r.beginNew(p, ownerID: owner, editions: [edition()], mounted: [mount()],
                       key: key, target: 0, displayedNote: nil, quote: quote, subject: subject,
                       openingData: data ?? raw)
        }
        func open(_ result: Result<R.NewOpening,R.NewAdmissionRejection>) -> R.NewOpening {
            guard case .success(let o) = result else { preconditionFailure() }
            return o
        }
        func refused(_ result: Result<R.NewOpening,R.NewAdmissionRejection>, _ reason: R.NewAdmissionRejection) {
            guard case .failure(let actual) = result, actual == reason else { preconditionFailure() }
        }
        func submit(_ r: R, _ t: R.NewTicket, data: Data? = nil,
                    subject: A.NewSubjectIntent = .topic("信封"), text: String = "  new  ",
                    important: Bool = false, identity: UUID? = nil, view: ReadingRecord? = nil,
                    caller: UUID? = nil) -> R.NewSubmission {
            r.submitNew(t, ownerID: caller ?? owner, editions: [edition(identity)],
                mounted: [mount(view)], key: key, target: 0, displayedNote: nil,
                quote: quote, subject: subject, currentData: data ?? raw, text: text, important: important)
        }
        let r = R(libraryOwnerID: owner), other = R(libraryOwnerID: owner)
        let stale = r.designatePresentation()!, fresh = r.designatePresentation()!
        refused(begin(r, stale), .notDesignated)
        let first = open(begin(r, fresh))
        refused(begin(r, fresh), .reusedGeneration)
        r.revokePresentation(stale)
        precondition(submit(other, first.ticket) == .rejected(.notCurrent))
        let noteToken = #"{"important":false,"quote":"信封上是她自己的字。","subject":"信封","text":"new"}"#
        guard case .proposedReplacement(let initialReplacement) = submit(r, first.ticket)
        else { preconditionFailure() }
        let expectedInitial = Data((#"{"page":0,"bookmarks":[],"visited":[0],"annotations":{"0":"# + noteToken + "}}").utf8)
        precondition(initialReplacement == expectedInitial)
        let created = try StrictReadingRecordJSON.readingRecord(from: initialReplacement)
        precondition(created.notes[0]?.text == "new" && created.notes[0]?.quote.utf8.elementsEqual(quote.utf8) == true &&
                     created.notes[0]?.subject == "信封" && created.notes[0]?.important == false &&
                     created.notes[0]?.evidenceTerms == nil && created.notes[0]?.capturedRevision == nil)
        precondition(submit(r, first.ticket) == .rejected(.notCurrent))

        // Already present empty map including its original whitespace; a
        // nonempty escaped root key preserves exact old sibling and raw order.
        let emptyPrefix = #" { "page":0,"bookmarks":[],"annotations":{ "#
        let emptySuffix = #" }, "visited":[0] } "#
        let emptyMap = Data((emptyPrefix + emptySuffix).utf8)
        let expectedEmpty = Data((emptyPrefix + " \"0\":" + noteToken + String(emptySuffix.dropFirst())).utf8)
        let emptyTicket = open(begin(r, r.designatePresentation()!, data: emptyMap))
        precondition(submit(r, emptyTicket.ticket, data: emptyMap) == .proposedReplacement(expectedEmpty))
        let siblingPrefix = #" { "page":0,"bookmarks":[1],"anno\u0074ations":{ "\u0031" : {"text":"old \"annotations\":{}","important":true,"quote":"e\u0301","evidenceTerms":[]}  "#
        let siblingSuffix = #" }, "visited":[1,0] } "#
        let siblingRaw = Data((siblingPrefix + siblingSuffix).utf8)
        let expectedSibling = Data((siblingPrefix + " ,\"0\":" + noteToken + String(siblingSuffix.dropFirst())).utf8)
        let siblingRecord = try StrictReadingRecordJSON.readingRecord(from: siblingRaw)
        let siblingTicket = open(begin(r, r.designatePresentation()!, data: siblingRaw))
        guard case .proposedReplacement(let siblingResult) = submit(r, siblingTicket.ticket, data: siblingRaw, view: siblingRecord)
        else { preconditionFailure() }
        precondition(siblingResult == expectedSibling)
        let siblingAfter = try StrictReadingRecordJSON.readingRecord(from: siblingResult)
        precondition(siblingAfter.notes[1] == siblingRecord.notes[1] && siblingAfter.notes[1]?.quote.utf8.elementsEqual("e\u{0301}".utf8) == true)
        precondition(siblingAfter.bookmarks == [1] && siblingAfter.seen == [0,1])
        refused(begin(r, r.designatePresentation()!, data: Data()), .source(.inadmissibleRecord))
        refused(begin(r, r.designatePresentation()!, data: Data(#"{"page":0,"bookmarks":[],"annotations":null}"#.utf8)), .source(.inadmissibleRecord))
        refused(begin(r, r.designatePresentation()!, data: Data(#"{"page":0,"bookmarks":[],"annotations":{},"anno\u0074ations":{}}"#.utf8)), .source(.inadmissibleRecord))
        precondition(submit(r, first.ticket) == .rejected(.notCurrent))
        let failed = r.designatePresentation()!
        refused(begin(r, failed, data: occupied), .source(.existingNote))
        refused(begin(r, failed), .reusedGeneration)
        let new = open(begin(r, r.designatePresentation()!))
        r.revokeNew(first.ticket)
        precondition(submit(r, new.ticket, data: changed) == .rejected(.staleSourceOrRecord))
        precondition(submit(r, new.ticket) == .rejected(.notCurrent))
        let conflicting = open(begin(r, r.designatePresentation()!))
        precondition(submit(r, conflicting.ticket, data: occupied, view: occupiedRecord) == .rejected(.source(.existingNote)))
        let wrong = open(begin(r, r.designatePresentation()!))
        precondition(submit(r, wrong.ticket, identity: UUID()) == .rejected(.staleSourceOrRecord))
        let subject = open(begin(r, r.designatePresentation()!))
        precondition(submit(r, subject.ticket, subject: .subjectless) == .rejected(.staleSourceOrRecord))
        let blank = open(begin(r, r.designatePresentation()!))
        precondition(submit(r, blank.ticket, text: "") == .rejected(.invalidIntent))
        let wrongOwner = open(begin(r, r.designatePresentation()!))
        precondition(submit(r, wrongOwner.ticket, caller: UUID()) == .rejected(.wrongOwner))
        let p = r.designatePresentation()!
        let context = R.Context(libraryOwnerID: owner, generation: p.generation, key: key,
            editionIdentity: id.uuidString, sourceIdentity: Data([1]), pageCount: LibraryText.harbor.pages.count, target: 0)
        let edit = r.begin(p, context: context, openingData: occupied)
        guard case .success(let old) = edit else { preconditionFailure() }
        refused(begin(r, p), .reusedGeneration)
        let next = r.designatePresentation()!
        let creation = open(begin(r, next, subject: .subjectless))
        guard case .rejected(.notCurrent) = r.submit(old.ticket, currentContext: context, currentData: occupied,
                                                         intent: .save(text: "old", important: true)) else { preconditionFailure() }
        let nextContext = R.Context(libraryOwnerID: owner, generation: next.generation, key: key,
            editionIdentity: id.uuidString, sourceIdentity: Data([1]), pageCount: LibraryText.harbor.pages.count, target: 0)
        guard case .failure(.reusedGeneration) = r.begin(next, context: nextContext, openingData: occupied)
        else { preconditionFailure() }
        guard case .proposedReplacement(let starred) = submit(r, creation.ticket, subject: .subjectless, text: "", important: true)
        else { preconditionFailure() }
        let starRecord = try StrictReadingRecordJSON.readingRecord(from: starred)
        precondition(starRecord.notes[0]?.subject == nil && starRecord.notes[0]?.text.isEmpty == true &&
                     starRecord.notes[0]?.important == true && starRecord.notes[0]?.evidenceTerms == nil)
        let editAgain = r.designatePresentation()!
        let editAgainContext = R.Context(libraryOwnerID: owner, generation: editAgain.generation, key: key,
            editionIdentity: id.uuidString, sourceIdentity: Data([1]), pageCount: LibraryText.harbor.pages.count, target: 0)
        guard case .success(let editAgainOpening) = r.begin(editAgain, context: editAgainContext, openingData: occupied)
        else { preconditionFailure() }
        precondition(r.submit(editAgainOpening.ticket, currentContext: editAgainContext, currentData: occupied,
                              intent: .save(text: "old", important: true)) == .transition(.unchanged))
        let retired = open(begin(r, r.designatePresentation()!))
        r.retireLibrary()
        precondition(submit(r, retired.ticket) == .rejected(.notCurrent) && r.designatePresentation() == nil)
        print("E02_BUNDLED_LIBRARY_NEW_INSERTION_SOURCE_FIXTURE_OK")
    }
}
