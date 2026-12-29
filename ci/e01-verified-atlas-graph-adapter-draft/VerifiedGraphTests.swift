import Foundation

// Dormant future Apple-host fixture; NOT executed. Compile alongside the
// existing Foundation-only KnowledgeMap inputs and run testVerifiedAtlasGraph.
func testVerifiedAtlasGraph() {
    let key = "owned." + String(repeating: "a", count: 64)
    let revision = "import-1:" + String(repeating: "a", count: 64)
    let full = "灯塔照着远处。河道绕过村庄。"
    let address = PageAddress(book: key, page: 7)
    let note = KnowledgeMap.VerifiedRow.Note(text: "个人笔记 番茄", important: true, rankingSubject: "灯塔")
    let row = KnowledgeMap.VerifiedRow(address: address, title: "两主题原文", revision: revision,
                                      fullRow: full, bookmarked: false, note: note)
    let map = KnowledgeMap(samples: [], verifiedRows: [row])
    precondition(map.passages.count == 1)
    let hit = map.passages[0]
    precondition(hit.original.utf8.elementsEqual(full.utf8) && hit.annotation == nil)
    precondition(Set(hit.subjects) == ["灯塔", "河道"])
    precondition(hit.quote(for: "灯塔") == "灯塔照着远处。" && hit.quote(for: "河道") == "河道绕过村庄。")
    precondition(hit.priority(for: "灯塔") == 3 && hit.priority(for: "河道") == 0)
    precondition(hit.quote(for: "番茄").isEmpty && !hit.subjects.contains("番茄"))
    precondition(map.notes.count == 1 && map.notes[0].note == note.text)
    precondition(KnowledgeMap(samples: [], verifiedRows: [row,row]).passages.isEmpty)
    precondition(KnowledgeMap(samples: [], verifiedRows: [], includeUnseen: true).passages.isEmpty)

    let badRank = KnowledgeMap.VerifiedRow(address: address, title: row.title, revision: revision,
        fullRow: full, bookmarked: false, note: .init(text: "私人", important: true, rankingSubject: "番茄"))
    let rejectedRank = KnowledgeMap(samples: [], verifiedRows: [badRank]).passages[0]
    precondition(rejectedRank.verifiedRow?.note?.rankingSubject == nil)
    precondition(rejectedRank.priority(for: "灯塔") == 0 && rejectedRank.original == full)
    let badRevision = KnowledgeMap.VerifiedRow(address: address, title: row.title, revision: "obsolete",
        fullRow: full, bookmarked: false, note: nil)
    precondition(KnowledgeMap(samples: [], verifiedRows: [badRevision]).passages.isEmpty)

    let glossary = KnowledgeMap.VerifiedRow(address: address, title: row.title, revision: revision,
        fullRow: "番茄又称西红柿。", bookmarked: false, note: nil)
    let g = KnowledgeMap(samples: [], verifiedRows: [glossary]).passages[0]
    precondition(Set(g.subjects) == ["番茄","西红柿"] && g.lines == ["番茄又称西红柿。"])
    let nonGlossary = KnowledgeMap.VerifiedRow(address: address, title: row.title, revision: revision,
        fullRow: "番茄摆在桌上。", bookmarked: false, note: nil)
    precondition(KnowledgeMap(samples: [], verifiedRows: [nonGlossary]).passages[0].subjects.isEmpty)
    let literalButUnadmitted = KnowledgeMap.VerifiedRow(address: address, title: row.title, revision: revision,
        fullRow: "河道边有苹果。", bookmarked: false, note: nil)
    let denied = KnowledgeMap(samples: [], verifiedRows: [literalButUnadmitted]).passages[0]
    precondition(denied.original.contains("苹果") && denied.subjects == ["河道"])
    precondition(denied.quote(for: "苹果").isEmpty && denied.lines == ["河道边有苹果。"])

    var imported = ReadingRecord()
    imported.paragraphCount = 8
    imported.remember(7, text: "旧摘录", terms: ["伪词"])
    let legacy = ReadingSource.imported(key: key, title: "旧记录", record: imported, vocabulary: [])!
    precondition(KnowledgeMap([legacy]).passages.count == 1) // compatibility path unchanged
    precondition(KnowledgeMap(samples: [legacy], verifiedRows: [row]).passages.count == 1)
    precondition(KnowledgeMap(samples: [legacy], verifiedRows: []).passages.isEmpty)

    var record = ReadingRecord()
    record.visit(ReadingWindow(count: LibraryText.harbor.pages.count, spread: false, anchor: 1))
    let sample = ReadingSource(key: "sample", title: "固定本", text: .harbor, record: record)
    let old = KnowledgeMap([sample], includeUnseen: false)
    let new = KnowledgeMap(samples: [sample], verifiedRows: [], includeUnseen: false)
    precondition(old.passages.map(\.id) == new.passages.map(\.id))
    precondition(old.topics.map(\.name) == new.topics.map(\.name))
    precondition(old.takeaways.map(\.quote) == new.takeaways.map(\.quote))
}
