// CI-only source adapter for an app-target test. Not in the standalone #394 target.
// Caller supplies a local, digest-verified immutable snapshot and the revision
// recorded with this reading evidence. A legacy record alone cannot prove it.
import Foundation

enum ReadCitationProbe {
    struct Snapshot {
        let key: String
        let revision: String
        let title: String
        let paragraphs: [String]
    }

    static func eligible(_ record: ReadingRecord, storedKey: String, capturedRevision: String?,
                         current: Snapshot) -> CitationReview.Book? {
        guard current.key == storedKey, current.key.hasPrefix("owned."),
              !current.title.isEmpty, capturedRevision == current.revision,
              current.revision == "import-1:" + String(storedKey.dropFirst(6)),
              storedKey.dropFirst(6).utf8.count == 64,
              storedKey.dropFirst(6).utf8.allSatisfy({ (48...57).contains($0) || (97...102).contains($0) }),
              record.paragraphCount == current.paragraphs.count else { return nil }
        // Keep the original indices. Never substitute notes, terms, unseen
        // paragraphs or a matching substring for the complete source line.
        var masked = Array(repeating: "", count: current.paragraphs.count)
        func accept(_ i: Int, _ quote: String) {
            guard masked.indices.contains(i), !quote.isEmpty,
                  current.paragraphs[i].utf8.elementsEqual(quote.utf8) else { return }
            masked[i] = current.paragraphs[i]
        }
        for e in record.extracts ?? [] { accept(e.index, e.text) }
        for (i, note) in record.notes { accept(i, note.quote) }
        guard masked.contains(where: { !$0.isEmpty }) else { return nil }
        return CitationReview.Book(title: current.title, revision: current.revision, paragraphs: masked)
    }

    // Synthetic keys are stand-ins, not a file digest test. No user defaults.
    static func check() throws {
        let a = String(repeating: "a", count: 64)
        let b = String(repeating: "b", count: 64)
        let alias = "番茄又称西红柿。"
        let inverse = "西红柿又称番茄。"
        func snapshot(_ id: String, _ lines: [String]) -> Snapshot {
            Snapshot(key: "owned." + id, revision: "import-1:" + id,
                     title: id == a ? "田园笔记" : "蔬果词条", paragraphs: lines)
        }
        func expect(_ ok: Bool, _ line: Int = #line) throws {
            if !ok { throw NSError(domain: "ReadCitationProbe", code: line) }
        }
        let left = snapshot(a, ["苹果是一种水果。", alias])
        let right = snapshot(b, ["苹果是一家科技公司。", inverse])
        var r = ReadingRecord()
        r.paragraphCount = 2
        r.remember(1, text: alias, terms: ["番茄"])
        var noteOnly = ReadingRecord()
        noteOnly.paragraphCount = 2
        noteOnly.annotate(1, ReadingAnnotation(text: inverse, important: true, quote: "非原文", subject: inverse))
        try expect(eligible(noteOnly, storedKey: right.key, capturedRevision: right.revision, current: right) == nil)
        var n = ReadingRecord()
        n.paragraphCount = 2
        n.annotate(1, ReadingAnnotation(text: "苹果是一家科技公司。", important: true,
                                       quote: inverse, subject: nil))
        func extract(_ record: ReadingRecord, _ s: Snapshot) -> CitationReview.Book? {
            eligible(record, storedKey: s.key, capturedRevision: s.revision, current: s)
        }
        guard let l = extract(r, left), let other = extract(n, right) else {
            throw NSError(domain: "Missing citation", code: 1)
        }
        let pairs = CitationReview.proposals([left.key: l, right.key: other])
        try expect(pairs.count == 1 && pairs.first?.relation == .alias)
        try expect(pairs.first?.left.paragraph == 1 && pairs.first?.right.paragraph == 1)
        try expect(l.paragraphs[0].isEmpty && other.paragraphs[0].isEmpty)
        try expect(eligible(r, storedKey: left.key, capturedRevision: nil, current: left) == nil)
        try expect(eligible(r, storedKey: left.key, capturedRevision: "import-0:" + a, current: left) == nil)
        try expect(eligible(r, storedKey: right.key, capturedRevision: right.revision, current: left) == nil)
        try expect(extract(r, snapshot(a, [alias, "其他段落。"])) == nil)
        try expect(extract(n, snapshot(b, ["其他段落。", "非原文。"])) == nil)
        try expect(extract(r, snapshot(a, ["其他段落。", alias + "此说有误。"])) == nil)
        for line in ["番茄并非西红柿。", "番茄又称西红柿？", "苹果。", "有人声称“番茄又称西红柿。”"] {
            r.remember(1, text: line, terms: [])
            guard let evidence = extract(r, snapshot(a, ["未读。", line])) else {
                throw NSError(domain: "Missing negative evidence", code: 2)
            }
            try expect(CitationReview.proposals([left.key: evidence, right.key: other]).isEmpty)
        }
        let long = String(repeating: "甲", count: 241)
        r.remember(1, text: long, terms: [])
        try expect(extract(r, snapshot(a, ["未读。", long])) == nil)
    }
}
