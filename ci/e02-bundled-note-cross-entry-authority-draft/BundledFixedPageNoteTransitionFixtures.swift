import Foundation

// Standalone review-only fixture. No persistence, app, source-owner or I/O.
@main
struct BundledFixedPageNoteTransitionFixtures {
    typealias T = BundledFixedPageNoteTransition
    static let seed = #"{"page":1,"bookmarks":[0,2],"visited":[0,1],"continuous":true,"flowPoints":24,"flowPosition":"AQI=","savedPassages":[{"edition":"e","chapter":"continuous","revision":"1","offset":0,"quote":"e\u0301","before":"","after":"甲"}],"extracts":[{"index":1,"text":"旁文 e\u0301","terms":["旁文","e\u0301","旁文"],"capturedRevision":"old"}],"annotations":{"0":{"text":"e\u0301","important":false,"quote":"灯塔 e\u0301","evidenceTerms":["灯塔","e\u0301","灯塔"],"capturedRevision":"legacy"},"2":{"text":"乙","important":true,"quote":"河流 é","subject":"","evidenceTerms":[]}}}"#
    static func data(_ s: String) -> Data { Data(s.utf8) }
    static func read(_ d: Data) throws -> ReadingRecord {
        try StrictReadingRecordJSON.readingRecord(from: d)
    }
    static func replacement(_ outcome: T.Outcome) -> Data {
        guard case .proposedReplacement(let bytes) = outcome
        else { preconditionFailure("replacement required, got \(outcome)") }
        return bytes
    }
    static func checkPreserved(_ before: ReadingRecord, _ after: ReadingRecord) {
        precondition(before.page == after.page && before.bookmarks == after.bookmarks && before.seen == after.seen)
        precondition(before.continuous == after.continuous && before.flowPoints == after.flowPoints &&
                     before.flowPosition == after.flowPosition)
        precondition(after.paragraphCount == nil)
        precondition(after.extracts?.count == 1)
        let a = before.extracts![0], b = after.extracts![0]
        precondition(a.index == b.index && a.text.utf8.elementsEqual(b.text.utf8))
        precondition(a.terms.map { Array($0.utf8) } == b.terms.map { Array($0.utf8) })
        precondition(a.capturedRevision == b.capturedRevision && a.dwellRevision == b.dwellRevision)
        precondition(after.passageBookmarks.count == 1)
        let p = before.passageBookmarks[0], q = after.passageBookmarks[0]
        precondition(p == q && p.quote.utf8.elementsEqual(q.quote.utf8))
        let sibling = after.notes[2]!
        precondition(sibling.text == "乙" && sibling.important && sibling.quote.utf8.elementsEqual("河流 é".utf8))
        precondition(sibling.subject?.isEmpty == true && sibling.evidenceTerms?.isEmpty == true && sibling.capturedRevision == nil)
    }

    static func main() throws {
        let raw = data(seed)
        let before = try read(raw)
        let old = before.notes[0]!
        func propose(_ intent: T.Intent, opened: Data? = nil, current: Data? = nil,
                     count: Int = 3, target: Int = 0, snapshot: ReadingAnnotation? = nil) -> T.Outcome {
            T.propose(openingData: opened ?? raw, currentData: current ?? raw,
                      count: count, target: target, openingNote: snapshot ?? old, intent: intent)
        }

        // 1. Exact normalized no-op produces no replacement; distinct canonically
        // equivalent Swift Strings must not take this path.
        precondition(propose(.save(text: "\n e\u{0301}\t", important: false)) == .unchanged)
        let canonical = try read(replacement(propose(.save(text: " \u{00E9} ", important: false))))
        precondition(canonical.notes[0]?.text.utf8.elementsEqual("\u{00E9}".utf8) == true)
        precondition(canonical.notes[0]?.quote.utf8.elementsEqual(old.quote.utf8) == true)
        checkPreserved(before, canonical)

        // 2. Star-only and text-only edits preserve exact note provenance,
        // including ordered duplicate terms and nil subject.
        let star = try read(replacement(propose(.save(text: old.text, important: true))))
        let note = star.notes[0]!
        precondition(note.important && note.text.utf8.elementsEqual(old.text.utf8))
        precondition(note.quote.utf8.elementsEqual(old.quote.utf8) && note.subject == nil)
        precondition(note.evidenceTerms?.map { Array($0.utf8) } == old.evidenceTerms?.map { Array($0.utf8) })
        precondition(note.capturedRevision == old.capturedRevision)
        checkPreserved(before, star)

        // 3. Swift Character bound, not scalar/UTF-8 bytes; normalization only
        // trims outer whitespace and never truncates or implicitly deletes.
        let eightHundred = String(repeating: "e\u{0301}", count: 800)
        precondition(eightHundred.count == 800 && eightHundred.utf8.count == 2400)
        let bound = try read(replacement(propose(.save(text: " " + eightHundred + "\n", important: true))))
        precondition(bound.notes[0]?.text.utf8.elementsEqual(eightHundred.utf8) == true)
        precondition(propose(.save(text: eightHundred + "甲", important: true)) == .rejected(.invalidIntent))
        precondition(propose(.save(text: " \n", important: false)) == .rejected(.invalidIntent))
        let starEmpty = try read(replacement(propose(.save(text: "\n ", important: true))))
        precondition(starEmpty.notes[0]?.text == "" && starEmpty.notes[0]?.important == true)

        // 4. Explicit delete does not recapture an excerpt or touch siblings.
        let removed = try read(replacement(propose(.delete)))
        precondition(removed.notes[0] == nil && removed.notes.count == 1)
        checkPreserved(before, removed)
        let sole = data(#"{"page":0,"bookmarks":[],"annotations":{"0":{"text":"甲","important":false,"quote":"原文"}}}"#)
        let single = try read(sole)
        let none = try read(replacement(T.propose(openingData: sole, currentData: sole, count: 1,
                            target: 0, openingNote: single.notes[0]!, intent: .delete)))
        precondition(none.notes.isEmpty && none.page == 0 && none.bookmarks.isEmpty)

        // 5. Stale raw snapshot, even semantically equivalent whitespace or a
        // different sibling; no proposal for save or delete.
        let rawWhitespace = data(" " + seed)
        let staleSibling = data(seed.replacingOccurrences(of: "\"text\":\"乙\"", with: "\"text\":\"新\""))
        for current in [rawWhitespace, staleSibling] {
            precondition(propose(.save(text: "改", important: false), current: current) == .rejected(.staleRecord))
            precondition(propose(.delete, current: current) == .rejected(.staleRecord))
        }
        // 6. Exact opening note check: distinct canonical text bytes, nil vs
        // empty subject, ordered terms, quote and revision.
        var altered = old
        altered.text = "\u{00E9}"
        precondition(propose(.delete, snapshot: altered) == .rejected(.staleNote))
        altered = old
        altered.evidenceTerms = ["e\u{0301}", "灯塔", "灯塔"]
        precondition(propose(.save(text: "改", important: false), snapshot: altered) == .rejected(.staleNote))
        let blankSubject = try read(data(seed.replacingOccurrences(of: "\"text\":\"e\\u0301\"", with: "\"text\":\"e\\u0301\",\"subject\":\"\"")))
        precondition(propose(.delete, snapshot: blankSubject.notes[0]!) == .rejected(.staleNote))
        let otherQuote = try read(data(seed.replacingOccurrences(of: "\"quote\":\"灯塔 e\\u0301\"", with: "\"quote\":\"灯塔 é\"")))
        precondition(propose(.delete, snapshot: otherQuote.notes[0]!) == .rejected(.staleNote))
        let otherRevision = try read(data(seed.replacingOccurrences(of: "\"capturedRevision\":\"legacy\"", with: "\"capturedRevision\":\"other\"")))
        precondition(propose(.delete, snapshot: otherRevision.notes[0]!) == .rejected(.staleNote))

        // 7. Reject incompatible or inadmissible records and missing/out-of-range
        // target or sibling; never fall back to lenient decode/clamp/new note.
        precondition(propose(.delete, count: 0) == .rejected(.invalidBounds))
        precondition(propose(.delete, target: -1) == .rejected(.invalidBounds))
        precondition(propose(.delete, target: 3) == .rejected(.invalidBounds))
        precondition(propose(.delete, target: 1) == .rejected(.missingNote))
        let wrongPage = data(seed.replacingOccurrences(of: "\"2\":{", with: "\"3\":{"))
        precondition(propose(.delete, opened: wrongPage, current: wrongPage) == .rejected(.invalidBounds))
        let imported = data(seed.replacingOccurrences(of: "\"page\":1", with: "\"page\":1,\"paragraphCount\":3"))
        precondition(propose(.delete, opened: imported, current: imported) == .rejected(.incompatibleRecord))
        let lossy = data(seed.replacingOccurrences(of: "\"page\":1", with: "\"page\":1,\"unknown\":true"))
        let duplicate = data(seed.replacingOccurrences(of: "\"page\":1", with: "\"page\":1,\"page\":1"))
        let explicitNull = data(seed.replacingOccurrences(of: "\"page\":1", with: "\"page\":1,\"paragraphCount\":null"))
        for bad in [lossy, duplicate, explicitNull] {
            precondition(propose(.delete, opened: bad, current: bad) == .rejected(.inadmissibleRecord))
        }
        precondition(raw == data(seed))
        print("E02_BUNDLED_FIXED_PAGE_TRANSITION_SOURCE_FIXTURE_OK")
    }
}
