import Foundation

// One new pure E02 fixture. Actual curated source and transaction; no UI or
// imported-file provenance claim. The old source fails the first note assertion.
@main enum OriginalQuoteTests {
    static func main() {
        let edition = "reader.sample.mist"
        let pages = LibraryText.harbor.pages
        let secondParagraph = pages[0].components(separatedBy: "\n\n")[2]
        precondition(secondParagraph == "信封上是她自己的字。收信的地址却是一座早已停用的灯塔。")
        let body = ContinuousText(pages)
        let sourceRange = (body.text as NSString).range(of: secondParagraph, options: .literal)
        precondition(sourceRange.location != NSNotFound)
        var record = ReadingRecord()
        let target = body.annotationTarget(at: sourceRange.location + 2, edition: edition, into: &record)!
        precondition(target.page == 0 && target.quote.utf8.elementsEqual(secondParagraph.utf8))
        record.annotate(target.page, ReadingAnnotation(text: "实选原段", important: true, quote: target.quote, subject: "灯塔"))
        let beforeMap = record
        let source = ReadingSource(key: edition, title: "雾港来信", text: .harbor, record: record)
        let graph = KnowledgeMap([source])
        let note = graph.notes.first!
        precondition(note.address == PageAddress(book: edition, page: 0))
        precondition(note.lines.first == "雾从港口漫进来的时候，灯塔的光一圈一圈扫过水面。")
        precondition(!note.lines.contains(secondParagraph))
        precondition(note.original.utf8.elementsEqual(target.quote.utf8), "retain exact selected multi-sentence original, not unrelated first sentence")
        precondition(note.quote(for: "灯塔").utf8.elementsEqual(target.quote.utf8))
        precondition(note.annotation?.quote.utf8.elementsEqual(target.quote.utf8) == true)
        precondition(source.record == beforeMap && record == beforeMap && record.seen.isEmpty)
        let decoded = try! JSONDecoder().decode(ReadingRecord.self, from: JSONEncoder().encode(record))
        precondition(decoded == beforeMap)
        let restored = KnowledgeMap([ReadingSource(key: edition, title: source.title, text: .harbor, record: decoded)])
        precondition(restored.notes.first?.original.utf8.elementsEqual(secondParagraph.utf8) == true)

        // Wrong-page quote is not newly exposed as a literal original.
        var invalid = record
        let foreign = pages[1].components(separatedBy: "\n\n")[2]
        invalid.annotate(0, ReadingAnnotation(text: "旧记录", important: true, quote: foreign, subject: nil))
        let wrong = KnowledgeMap([ReadingSource(key: edition, title: source.title, text: .harbor, record: invalid)]).notes.first!
        precondition(wrong.original == note.lines.first! && wrong.original != foreign)

        // Canonically equivalent but byte-different or partial combining marks
        // do not become exact source quotes. First actual sentence remains fallback.
        let decomposed = "甲。Cafe\u{301}。尾句。"
        let composed = "Caf\u{e9}。"
        let synthetic = LibraryText(subjects: [], pages: [decomposed])
        func fallback(_ quote: String) -> String {
            var value = ReadingRecord()
            value.annotate(0, ReadingAnnotation(text: "检验", important: true, quote: quote, subject: nil))
            return KnowledgeMap([ReadingSource(key: "curated.synthetic", title: "测试", text: synthetic, record: value)]).notes.first!.original
        }
        precondition(fallback(composed) == "甲。")
        precondition(fallback("\u{301}。") == "甲。")
        precondition(fallback("Cafe\u{301}。").utf8.elementsEqual("Cafe\u{301}。".utf8))
        precondition(fallback("Cafe\u{301}。尾句。").utf8.elementsEqual("Cafe\u{301}。尾句。".utf8))

        // Imported graph rows remain snapshots; do not broaden existing quote policy.
        var imported = ReadingRecord()
        imported.paragraphCount = 5
        imported.annotate(2, ReadingAnnotation(text: "原段笔记", important: true, quote: "海面。灯塔。", subject: "灯塔"))
        let importedSource = ReadingSource.imported(key: "owned.synthetic", title: "导入", record: imported, vocabulary: ["灯塔"])!
        let importedNote = KnowledgeMap([importedSource]).notes.first!
        precondition(importedNote.address.page == 2 && importedNote.original == "海面。")
        precondition(importedNote.annotation?.quote == "海面。灯塔。")
        print("E02_CURATED_EXACT_ORIGINAL_QUOTE_HOST_OK")
    }
}
