import Foundation

// Dormant standalone fixture. Uses pinned actual LibraryText and synthetic
// projection controls; no real sampleBooks / Library owner or user store.
@main
struct BundledLibrarySourceAdmissionFixtures {
    typealias A = BundledLibrarySourceAdmission
    typealias R = BundledLibraryNoteReservation

    struct Seed: Encodable {
        let page: Int
        let bookmarks: [Int]
        let annotations: [Int: ReadingAnnotation]
    }

    static func raw(_ quote: String, text: String = "甲", terms: [String]? = nil) throws -> Data {
        var note = ReadingAnnotation(text: text, important: true, quote: quote, subject: nil)
        note.evidenceTerms = terms
        return try JSONEncoder().encode(Seed(page: 0, bookmarks: [], annotations: [0: note]))
    }

    static func admitted(_ result: Result<A.Admitted, A.Rejection>) -> A.Admitted {
        guard case .success(let value) = result else { preconditionFailure("expected source admission") }
        return value
    }

    static func refused(_ result: Result<A.Admitted, A.Rejection>, _ failure: A.Rejection) {
        guard case .failure(let reason) = result, reason == failure else { preconditionFailure("wrong admission result") }
    }

    @MainActor
    static func main() throws {
        let owner = UUID(), editionID = UUID()
        let library = R(libraryOwnerID: owner)
        guard let presentation = library.designatePresentation() else { preconditionFailure("designation") }

        let bookKey = "reader.sample.mist"
        let actualQuote = "信封上是她自己的字。"
        let navQuote = "收信的地址却是一座早已停用的灯塔。"
        let bytes = try raw(actualQuote, terms: ["信封"])
        let record = try StrictReadingRecordJSON.readingRecord(from: bytes)
        let note = record.notes[0]!

        func edition(_ text: LibraryText = .harbor, key: String? = nil,
                     id: UUID? = nil, title: String = "雾港来信",
                     author: String = "林晚舟", owned: Bool = false, prepared: Bool = false) -> A.Edition {
            A.Edition(key: key ?? bookKey, editionID: id ?? editionID, title: title, author: author,
                      text: text, isOwned: owned, isPreparedImport: prepared)
        }
        func mounted(_ text: LibraryText = .harbor, key: String? = nil,
                     title: String = "雾港来信", noteRecord: ReadingRecord? = nil,
                     imported: Bool = false) -> A.Mounted {
            A.Mounted(key: key ?? bookKey, title: title, text: text, record: noteRecord ?? record, isImported: imported)
        }
        func check(_ editions: [A.Edition]? = nil, views: [A.Mounted]? = nil,
                   key: String? = nil, target: Int = 0, displayed: ReadingAnnotation? = nil,
                   current: Data? = nil) -> Result<A.Admitted, A.Rejection> {
            A.admit(editions: editions ?? [edition()], mounted: views ?? [mounted()],
                    requestedKey: key ?? bookKey, requestedTarget: target, displayedNote: displayed ?? note,
                    currentData: current ?? bytes, libraryOwnerID: owner, presentation: presentation)
        }
        let actual = admitted(check())
        precondition(actual.context.key == bookKey &&
                     actual.context.editionIdentity == editionID.uuidString &&
                     actual.context.pageCount == LibraryText.harbor.pages.count && actual.context.target == 0)
        precondition(actual.exactNoteQuote.utf8.elementsEqual(actualQuote.utf8) &&
                     !actual.exactNoteQuote.utf8.elementsEqual(navQuote.utf8) && actual.openingData == bytes)
        let fakeTopicNote = ReadingAnnotation(text: note.text, important: note.important, quote: navQuote, subject: nil)
        refused(check(displayed: fakeTopicNote), .staleNote)
        precondition(actual.context.sourceIdentity == admitted(check()).context.sourceIdentity)

        // Same key alone or target page alone is insufficient. Validate the
        // full mounted edition, ordered subjects and all pages exactly.
        refused(check([edition(), edition()]), .missingOrAmbiguousEdition)
        refused(check([], views: [mounted()]), .missingOrAmbiguousEdition)
        refused(check(views: [mounted(), mounted()]), .missingOrAmbiguousMounted)
        refused(check(views: [mounted(title: "假标题")]), .sourceMismatch)
        refused(check(views: [mounted(imported: true)]), .sourceMismatch)
        refused(check([edition(owned: true)]), .ineligibleEdition)
        refused(check([edition(prepared: true)]), .ineligibleEdition)
        var pages = LibraryText.harbor.pages
        pages[1] += "异"
        let changedOtherPage = LibraryText(subjects: LibraryText.harbor.subjects, pages: pages)
        refused(check(views: [mounted(changedOtherPage)]), .sourceMismatch)
        let changedWords = LibraryText(subjects: Array(LibraryText.harbor.subjects.reversed()), pages: LibraryText.harbor.pages)
        refused(check(views: [mounted(changedWords)]), .sourceMismatch)
        refused(check(target: -1), .invalidBounds)
        refused(check(target: LibraryText.harbor.pages.count), .invalidBounds)
        refused(check(target: 1), .missingNote)
        var editedWitness = note
        editedWitness.evidenceTerms = []
        refused(check(displayed: editedWitness), .staleNote)
        var mountedRecord = record
        precondition(mountedRecord.editReaderNotePersonalFields(0, text: "新", important: true))
        refused(check(views: [mounted(noteRecord: mountedRecord)]), .staleNote)
        let badRaw = Data(#"{"page":0,"page":0,"bookmarks":[]}"#.utf8)
        refused(check(current: badRaw), .inadmissibleRecord)

        // Scope of identity is the full edition projection, not a caller hash.
        let otherID = admitted(check([edition(id: UUID())]))
        precondition(otherID.context.sourceIdentity != actual.context.sourceIdentity &&
                     otherID.context.editionIdentity != actual.context.editionIdentity)
        let otherAuthor = admitted(check([edition(author: "另一位")]))
        precondition(otherAuthor.context.sourceIdentity != actual.context.sourceIdentity)
        let otherPage = admitted(check([edition(changedOtherPage)], views: [mounted(changedOtherPage)]))
        precondition(otherPage.context.sourceIdentity != actual.context.sourceIdentity)

        // Conservative uniqueness/grapheme controls with synthetic owner/list.
        func synthetic(_ text: LibraryText, quote: String, key: String = "reader.sample.synthetic",
                       alias: Bool = false) throws -> Result<A.Admitted, A.Rejection> {
            let data = try raw(quote)
            let snapshot = try StrictReadingRecordJSON.readingRecord(from: data)
            let e = edition(text, key: key), v = mounted(text, key: key, noteRecord: snapshot)
            let all = alias ? [e, edition(text, key: "reader.sample.\u{00E9}")] : [e]
            return A.admit(editions: all, mounted: [v], requestedKey: key, requestedTarget: 0,
                           displayedNote: snapshot.notes[0]!, currentData: data,
                           libraryOwnerID: owner, presentation: presentation)
        }
        let two = LibraryText(subjects: [], pages: ["甲乙甲乙"])
        refused(try synthetic(two, quote: "甲乙"), .unavailableLiteral)
        let combined = LibraryText(subjects: [], pages: ["甲 e\u{0301} 乙"])
        refused(try synthetic(combined, quote: "e"), .unavailableLiteral)
        refused(try synthetic(combined, quote: "\u{00E9}"), .unavailableLiteral)
        refused(try synthetic(combined, quote: ""), .unavailableLiteral)
        let valid = admitted(try synthetic(combined, quote: "e\u{0301}"))
        precondition(valid.exactNoteQuote.utf8.elementsEqual("e\u{0301}".utf8))
        refused(try synthetic(combined, quote: "e\u{0301}", key: "reader.sample.e\u{0301}", alias: true),
                .missingOrAmbiguousEdition)
        let left = admitted(try synthetic(LibraryText(subjects: [], pages: ["甲", "ab", "c"]), quote: "甲"))
        let right = admitted(try synthetic(LibraryText(subjects: [], pages: ["甲", "a", "bc"]), quote: "甲"))
        precondition(left.context.sourceIdentity != right.context.sourceIdentity)

        // Actual pure V2 reservation validates the owner-issued presentation
        // and exact context; this is not LibraryView binding or persistence.
        let ticket: R.Ticket
        switch library.begin(presentation, context: actual.context, openingData: actual.openingData) {
        case .success(let opening): ticket = opening.ticket
        case .failure: preconditionFailure("expected pure reservation")
        }
        precondition(library.submit(ticket, currentContext: actual.context, currentData: bytes,
                                    intent: .save(text: " 甲 ", important: true)) == .transition(.unchanged))
        print("E02_BUNDLED_LIBRARY_SOURCE_ADMISSION_SOURCE_FIXTURE_OK")
    }
}
