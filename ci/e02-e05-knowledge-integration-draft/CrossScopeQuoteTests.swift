import Foundation

// Future separate integration fixture; the independent E02/E05 native
// host and UI evidence remains separate. This does not create visits.
@main struct CrossScopeQuoteTests {
    static func main() {
        let edition = "reader.sample.mist"
        let text = LibraryText.harbor
        let paragraph = text.pages[0].components(separatedBy: "\n\n")[2]
        let continuous = ContinuousText(text.pages)
        let range = (continuous.text as NSString).range(of: paragraph, options: .literal)
        precondition(range.location != NSNotFound)
        var noteOnly = ReadingRecord()
        let target = continuous.annotationTarget(at: range.location + 2, edition: edition, into: &noteOnly)!
        precondition(target.page == 0 && target.quote.utf8.elementsEqual(paragraph.utf8))
        noteOnly.annotate(target.page, ReadingAnnotation(text: "原段批注", important: true, quote: target.quote, subject: "灯塔"))
        let before = noteOnly
        let source = ReadingSource(key: edition, title: "雾港来信", text: text, record: noteOnly)
        let graph = KnowledgeMap([source])
        precondition(graph.passages.map(\.address.page) == [0] && graph.notes.count == 1)
        precondition(graph.notes[0].original.utf8.elementsEqual(paragraph.utf8))
        precondition(graph.notes[0].quote(for: "灯塔").utf8.elementsEqual(paragraph.utf8))
        precondition(graph.scopeCaption([source], whole: false) == "阅读线索 1 条")
        precondition(KnowledgeMap.offersWholeBook([source]))
        precondition(noteOnly == before && source.record == before && noteOnly.seen.isEmpty)

        // Explicit full fixed-book scope does not fabricate visits or lose
        // the saved actual paragraph selection when graph scope changes.
        let full = KnowledgeMap([source], includeUnseen: true)
        precondition(full.scopeCaption([source], whole: true) == "全书 \(text.pages.count) 页")
        precondition(full.notes.first?.original.utf8.elementsEqual(paragraph.utf8) == true)
        precondition(source.record == before && source.record.seen.isEmpty)

        var visited = noteOnly
        visited.visit(ReadingWindow(count: text.pages.count, spread: false, anchor: 0))
        let afterVisit = ReadingSource(key: edition, title: source.title, text: text, record: visited)
        let actualVisitGraph = KnowledgeMap([afterVisit])
        precondition(afterVisit.record.seen == [0])
        precondition(actualVisitGraph.scopeCaption([afterVisit], whole: false) == "已翻阅 1 页")
        precondition(actualVisitGraph.notes.first?.original.utf8.elementsEqual(paragraph.utf8) == true)
        precondition(actualVisitGraph.notes.first?.annotation == graph.notes.first?.annotation)
        precondition(visited.page == before.page && visited.flowPosition == before.flowPosition)

        // Invalid quote keeps legacy fallback and still does not mark a read.
        var invalid = noteOnly
        invalid.annotate(0, ReadingAnnotation(text: "旧记录", important: true, quote: text.pages[1], subject: nil))
        let wrongSource = ReadingSource(key: edition, title: source.title, text: text, record: invalid)
        let wrongGraph = KnowledgeMap([wrongSource])
        precondition(wrongGraph.notes.first?.original == graph.notes[0].lines.first)
        precondition(wrongGraph.scopeCaption([wrongSource], whole: false) == "阅读线索 1 条")
        precondition(invalid.seen.isEmpty)

        // Imported candidates never masquerade as a full book or a visited
        // page, and the curated exact-original fix never broadens their source.
        var imported = ReadingRecord()
        imported.paragraphCount = 20
        imported.annotate(9, ReadingAnnotation(text: "导入批注", important: true, quote: "海面。灯塔。", subject: "灯塔"))
        let owned = ReadingSource.imported(key: "owned.synthetic", title: "导入", record: imported, vocabulary: ["灯塔"])!
        let ownedGraph = KnowledgeMap([owned])
        precondition(ownedGraph.notes.first?.address.page == 9 && ownedGraph.notes.first?.original == "海面。")
        precondition(ownedGraph.scopeCaption([owned], whole: false) == "阅读线索 1 条")
        precondition(ownedGraph.scopeCaption([owned], whole: true) == "阅读线索 1 条")
        precondition(!KnowledgeMap.offersWholeBook([owned]) && owned.record == imported && imported.seen.isEmpty)
        let mixed = KnowledgeMap([afterVisit, owned])
        precondition(mixed.scopeCaption([afterVisit, owned], whole: false) == "阅读线索 2 条")
        precondition(!KnowledgeMap.offersWholeBook([afterVisit, owned]))
        precondition(mixed.notes.first(where: { $0.address.book == edition })?.original.utf8.elementsEqual(paragraph.utf8) == true)
        print("E02_E05_CURATED_QUOTE_SCOPE_CROSS_HOST_OK")
    }
}
