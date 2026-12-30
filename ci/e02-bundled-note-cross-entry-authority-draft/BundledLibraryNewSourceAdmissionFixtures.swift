import Foundation

// Source projection only: actual pinned LibraryText constants, synthetic
// caller projections and raw record bytes. No owner ticket, store or writer.
@main
struct BundledLibraryNewSourceAdmissionFixtures {
    typealias A = BundledLibrarySourceAdmission

    static func admitted(_ result: Result<A.NewAdmitted, A.NewRejection>) -> A.NewAdmitted {
        guard case .success(let value) = result else { preconditionFailure("expected new-source projection") }
        return value
    }
    static func refused(_ result: Result<A.NewAdmitted, A.NewRejection>, _ expected: A.NewRejection) {
        guard case .failure(let reason) = result, reason == expected else { preconditionFailure("wrong new-source refusal") }
    }

    @MainActor
    static func main() throws {
        let id = UUID(), key = "reader.sample.mist"
        let quote = "信封上是她自己的字。"
        let empty = Data(#"{"page":0,"bookmarks":[],"visited":[0]}"#.utf8)
        let sibling = Data(#"{"page":0,"bookmarks":[],"annotations":{"1":{"text":"sibling","important":true,"quote":"回信地址"}}}"#.utf8)
        let occupied = Data(#"{"page":0,"bookmarks":[],"annotations":{"0":{"text":"existing","important":true,"quote":"信封上是她自己的字。"}}}"#.utf8)
        let record = try StrictReadingRecordJSON.readingRecord(from: empty)
        let occupiedRecord = try StrictReadingRecordJSON.readingRecord(from: occupied)
        let siblingRecord = try StrictReadingRecordJSON.readingRecord(from: sibling)
        let existing = occupiedRecord.notes[0]!

        func edition(_ text: LibraryText = .harbor, identity: UUID? = nil,
                     title: String = "雾港来信", author: String = "林晚舟",
                     owned: Bool = false, prepared: Bool = false) -> A.Edition {
            A.Edition(key: key, editionID: identity ?? id, title: title, author: author,
                      text: text, isOwned: owned, isPreparedImport: prepared)
        }
        func mounted(_ text: LibraryText = .harbor, title: String = "雾港来信",
                     latest: ReadingRecord? = nil, imported: Bool = false) -> A.Mounted {
            A.Mounted(key: key, title: title, text: text, record: latest ?? record, isImported: imported)
        }
        func check(_ q: String? = nil, subject: A.NewSubjectIntent = .subjectless,
                   editions: [A.Edition]? = nil, views: [A.Mounted]? = nil,
                   display: ReadingAnnotation? = nil, data: Data? = nil,
                   target: Int = 0, requestedKey: String? = nil) -> Result<A.NewAdmitted, A.NewRejection> {
            A.admitNew(editions: editions ?? [edition()], mounted: views ?? [mounted()],
                requestedKey: requestedKey ?? key, requestedTarget: target, displayedNote: display,
                renderedQuote: q ?? quote, subjectIntent: subject, currentData: data ?? empty)
        }
        let actual = admitted(check(subject: .topic("信封")))
        precondition(actual.key == key && actual.editionIdentity == id.uuidString &&
                     actual.pageCount == LibraryText.harbor.pages.count && actual.target == 0)
        precondition(actual.exactQuote.utf8.elementsEqual(quote.utf8) &&
                     actual.exactSubject == "信封" && actual.openingData == empty)
        let subjectless = admitted(check())
        precondition(subjectless.exactSubject == nil && subjectless.sourceIdentity == actual.sourceIdentity)
        let kept = admitted(check(views: [mounted(latest: siblingRecord)], data: sibling))
        precondition(kept.openingData == sibling && kept.sourceIdentity == actual.sourceIdentity)
        let different = admitted(check(editions: [edition(identity: UUID())]))
        precondition(different.sourceIdentity != actual.sourceIdentity)
        refused(check("灯塔"), .unavailableLiteral) // two exact occurrences on page 0
        refused(check(""), .unavailableLiteral)
        refused(check("信封上是她自己的字."), .unavailableLiteral)
        refused(check("雾港的最后一班渡船刚走"), .unavailableLiteral) // page 1
        refused(check(quote, target: 1), .unavailableLiteral)
        refused(check(subject: .topic("灯塔")), .unavailableSubject)
        refused(check(subject: .topic("封")), .unavailableSubject) // not canonical subject
        refused(check(subject: .topic("")), .unavailableSubject)
        refused(check(editions: []), .ambiguousEdition)
        refused(check(editions: [edition(), edition()]), .ambiguousEdition)
        refused(check(views: []), .ambiguousMounted)
        refused(check(views: [mounted(), mounted()]), .ambiguousMounted)
        refused(check(requestedKey: "reader.sample.river"), .ambiguousEdition)
        refused(check(editions: [edition(owned: true)]), .ineligibleEdition)
        refused(check(editions: [edition(prepared: true)]), .ineligibleEdition)
        refused(check(views: [mounted(imported: true)]), .sourceMismatch)
        refused(check(editions: [edition(author: "假作者")]), .ineligibleEdition)
        refused(check(editions: [edition(title: "假标题")], views: [mounted(title: "假标题")]), .ineligibleEdition)
        var pages = LibraryText.harbor.pages
        pages[1] += "异"
        let changedPage = LibraryText(subjects: LibraryText.harbor.subjects, pages: pages)
        refused(check(editions: [edition(changedPage)], views: [mounted(changedPage)]), .ineligibleEdition)
        refused(check(views: [mounted(changedPage)]), .sourceMismatch)
        let changedSubjects = LibraryText(subjects: Array(LibraryText.harbor.subjects.reversed()),
                                          pages: LibraryText.harbor.pages)
        refused(check(editions: [edition(changedSubjects)], views: [mounted(changedSubjects)]), .ineligibleEdition)
        refused(check(display: existing), .existingNote)
        refused(check(views: [mounted(latest: occupiedRecord)]), .existingNote)
        refused(check(data: occupied), .existingNote)
        refused(check(data: Data()), .inadmissibleRecord)
        refused(check(data: Data(#"{"page":0,"bookmarks":[],"annotations":null}"#.utf8)), .inadmissibleRecord)
        refused(check(data: Data(#"{"page":0,"bookmarks":[],"page":0}"#.utf8)), .inadmissibleRecord)
        refused(check(data: Data(#"{"page":0,"bookmarks":[],"paragraphCount":3}"#.utf8)), .sourceMismatch)
        refused(check(data: Data(#"{"page":0,"bookmarks":[12]}"#.utf8)), .invalidBounds)
        refused(check(target: -1), .invalidBounds)
        refused(check(target: LibraryText.harbor.pages.count), .invalidBounds)
        precondition(record.notes.isEmpty && siblingRecord.notes[1] != nil &&
                     occupiedRecord.notes[0] != nil && actual.openingData == empty)
        print("E02_BUNDLED_LIBRARY_NEW_SOURCE_ADMISSION_SOURCE_FIXTURE_OK")
    }
}
