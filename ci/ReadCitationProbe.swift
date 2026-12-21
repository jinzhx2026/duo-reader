// CI-only source adapter for an app-target test. Not in the standalone #394 target.
// Caller supplies a local, digest-verified immutable snapshot. The revision
// must have been saved on each item when the evidence was captured.
import Foundation

enum ReadCitationProbe {
    struct Snapshot {
        let key: String
        let revision: String
        let title: String
        let paragraphs: [String]
    }

    static func eligible(_ record: ReadingRecord, storedKey: String,
                         current: Snapshot) -> CitationReview.Book? {
        guard current.key == storedKey, current.key.hasPrefix("owned."),
              !current.title.isEmpty,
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
        for e in record.extracts ?? [] where e.capturedRevision == current.revision { accept(e.index, e.text) }
        for (i, note) in record.notes where note.capturedRevision == current.revision { accept(i, note.quote) }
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
        r.remember(1, text: alias, terms: ["番茄"], verifiedRevision: left.revision)
        var noteOnly = ReadingRecord()
        noteOnly.paragraphCount = 2
        noteOnly.annotate(1, ReadingAnnotation(text: inverse, important: true, quote: "非原文", subject: inverse), verifiedRevision: right.revision)
        try expect(eligible(noteOnly, storedKey: right.key, current: right) == nil)
        var n = ReadingRecord()
        n.paragraphCount = 2
        n.annotate(1, ReadingAnnotation(text: "苹果是一家科技公司。", important: true,
                                       quote: inverse, subject: nil), verifiedRevision: right.revision)
        func extract(_ record: ReadingRecord, _ s: Snapshot) -> CitationReview.Book? {
            eligible(record, storedKey: s.key, current: s)
        }
        guard let l = extract(r, left), let other = extract(n, right) else {
            throw NSError(domain: "Missing citation", code: 1)
        }
        let pairs = CitationReview.proposals([left.key: l, right.key: other])
        try expect(pairs.count == 1 && pairs.first?.relation == .alias)
        try expect(pairs.first?.left.paragraph == 1 && pairs.first?.right.paragraph == 1)
        try expect(l.paragraphs[0].isEmpty && other.paragraphs[0].isEmpty)
        let legacyBytes = Data(#"{"page":1,"bookmarks":[0],"paragraphCount":2,"extracts":[{"index":1,"text":"番茄又称西红柿。","terms":["番茄"]}],"annotations":{"1":{"text":"旧笔记","important":true,"quote":"番茄又称西红柿。"}}}"#.utf8)
        let decoder = JSONDecoder()
        let legacy = try decoder.decode(ReadingRecord.self, from: legacyBytes)
        try expect(legacy.page == 1 && legacy.bookmarks == [0] && legacy.notes[1]?.text == "旧笔记")
        try expect(extract(legacy, left) == nil)
        var mixed = legacy
        mixed.remember(0, text: left.paragraphs[0], terms: [], verifiedRevision: left.revision)
        mixed.remember(1, text: alias, terms: [], verifiedRevision: "import-0:" + a)
        let reloaded = try decoder.decode(ReadingRecord.self, from: JSONEncoder().encode(mixed))
        try expect(extract(reloaded, left)?.paragraphs == [left.paragraphs[0], ""])
        var edited = n
        edited.annotate(1, ReadingAnnotation(text: "修改笔记", important: true, quote: inverse, subject: nil))
        try expect(extract(edited, right)?.paragraphs[1] == inverse)
        edited.annotate(1, ReadingAnnotation(text: "修改出处", important: true, quote: right.paragraphs[0], subject: nil))
        edited.annotate(1, ReadingAnnotation(text: "改回仍不补记", important: true, quote: inverse, subject: nil))
        try expect(extract(edited, right) == nil)
        try expect(eligible(r, storedKey: right.key, current: left) == nil)
        try expect(extract(r, snapshot(a, [alias, "其他段落。"])) == nil)
        try expect(extract(n, snapshot(b, ["其他段落。", "非原文。"])) == nil)
        try expect(extract(r, snapshot(a, ["其他段落。", alias + "此说有误。"])) == nil)
        for line in ["番茄并非西红柿。", "番茄又称西红柿？", "苹果。", "有人声称“番茄又称西红柿。”"] {
            r.remember(1, text: line, terms: [], verifiedRevision: left.revision)
            guard let evidence = extract(r, snapshot(a, ["未读。", line])) else {
                throw NSError(domain: "Missing negative evidence", code: 2)
            }
            try expect(CitationReview.proposals([left.key: evidence, right.key: other]).isEmpty)
        }
        let long = String(repeating: "甲", count: 241)
        r.remember(1, text: long, terms: [], verifiedRevision: left.revision)
        try expect(extract(r, snapshot(a, ["未读。", long])) == nil)
    }
}
