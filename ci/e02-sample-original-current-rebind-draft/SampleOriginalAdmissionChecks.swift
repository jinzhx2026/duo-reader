import Foundation

/// Source-only host fixture for future independently authorized compile.
/// Uses actual bundled pages and explicit synthetic stored annotations,
/// never claims an actual Canvas selection or persisted user note.
@main enum SampleOriginalAdmissionChecks {
    static func record(_ quote: String, page: Int = 0) -> ReadingRecord {
        var value = ReadingRecord()
        value.annotate(page, ReadingAnnotation(text: "旧笔记", important: true, quote: quote, subject: "灯塔"))
        return value
    }
    static func first(_ source: ReadingSource) -> KnowledgeMap.Passage {
        let before = source.record
        let note = KnowledgeMap([source]).notes.first!
        precondition(source.record == before)
        return note
    }
    static func main() {
        let key = "reader.sample.mist"
        let page = LibraryText.harbor.pages[0]
        let quote = page.components(separatedBy: "\n\n")[2]
        precondition(quote == "信封上是她自己的字。收信的地址却是一座早已停用的灯塔。")
        let saved = record(quote)
        let source = ReadingSource(key: key, title: "雾港来信", text: .harbor, record: saved)
        let selected = first(source)
        guard case .exact(let admitted)? = selected.sampleNoteSource else { preconditionFailure("actual sample source") }
        precondition(admitted.utf8.elementsEqual(quote.utf8))
        precondition(selected.original.utf8.elementsEqual(quote.utf8))
        precondition(selected.quote(for: "灯塔").utf8.elementsEqual(quote.utf8))
        precondition(!selected.lines.contains(quote))
        precondition(selected.annotation?.quote.utf8.elementsEqual(quote.utf8) == true)
        precondition(KnowledgeMap.sampleNoteEditAllowed(selected, in: [source]))
        precondition(!KnowledgeMap.sampleNoteEditAllowed(selected, in: []))
        precondition(!KnowledgeMap.sampleNoteEditAllowed(selected, in: [source, source]))
        let changedText = ReadingSource(key: key, title: source.title, text: .harbor, record: {
            var current = saved
            current.annotate(0, ReadingAnnotation(text: "更新后内容", important: true, quote: quote, subject: "灯塔"))
            return current
        }())
        precondition(!KnowledgeMap.sampleNoteEditAllowed(selected, in: [changedText]))
        let invalidCurrent = ReadingSource(key: key, title: source.title, text: .harbor,
                                           record: record("脱离原文的旧引文。"))
        precondition(!KnowledgeMap.sampleNoteEditAllowed(selected, in: [invalidCurrent]))
        precondition(!KnowledgeMap.sampleNoteEditAllowed(first(invalidCurrent), in: [source]))
        let freshSource = ReadingSource(key: key, title: source.title, text: .harbor, record: ReadingRecord())
        let freshHit = KnowledgeMap([freshSource], includeUnseen: true).passages.first {
            $0.address.page == 0
        }!
        precondition(KnowledgeMap.sampleNoteEditAllowed(freshHit, in: [freshSource]))
        precondition(!KnowledgeMap.sampleNoteEditAllowed(freshHit, in: [source]))
        precondition(!KnowledgeMap.sampleNoteEditAllowed(selected, in: [freshSource]))
        precondition(!selected.sampleNoteSourceUnavailable && saved.seen.isEmpty)
        let restored = try! JSONDecoder().decode(ReadingRecord.self, from: JSONEncoder().encode(saved))
        precondition(restored == saved)
        precondition(first(ReadingSource(key: key, title: source.title, text: .harbor, record: restored))
            .original.utf8.elementsEqual(quote.utf8))

        let samples: [(String, String, LibraryText)] = [
            (key, "雾港来信", .harbor), ("reader.sample.river", "长河落日", .river),
            ("reader.sample.night", "夜行手记", .night), ("reader.sample.hills", "纸上山河", .maps)
        ]
        for (key, title, text) in samples {
            let canonicalPage = text.pages[0]
            let whole = first(ReadingSource(key: key, title: title, text: text, record: record(canonicalPage)))
            guard case .exact(let value)? = whole.sampleNoteSource else { preconditionFailure("four bundled identities") }
            precondition(value.utf8.elementsEqual(canonicalPage.utf8))
        }

        func unavailable(_ source: ReadingSource) {
            let note = first(source)
            precondition(note.sampleNoteSourceUnavailable && note.note == "旧笔记")
            precondition(note.original.utf8.elementsEqual((note.lines.first ?? note.heading).utf8))
        }
        unavailable(ReadingSource(key: key, title: source.title, text: .harbor, record: record("")))
        unavailable(ReadingSource(key: key, title: source.title, text: .harbor,
                                  record: record("不是这本样书的一句。")))
        unavailable(ReadingSource(key: key, title: source.title, text: .harbor,
                                  record: record(LibraryText.harbor.pages[1])))
        unavailable(ReadingSource(key: key, title: "错误版本", text: .harbor, record: saved))
        let foreignPage = LibraryText(subjects: [], pages: [page + "另附文字。"])
        unavailable(ReadingSource(key: key, title: source.title, text: foreignPage, record: saved))
        var forgedSnapshot = source
        // Shape-preserving spoof: an imported paragraph namespace cannot
        // authenticate a bundled sample even when every index is aligned.
        forgedSnapshot.paragraphIDs = Array(forgedSnapshot.text.pages.indices)
        unavailable(forgedSnapshot)
        let custom = first(ReadingSource(key: "curated.synthetic", title: "测试", text: foreignPage, record: saved))
        if case .some = custom.sampleNoteSource { preconditionFailure("no arbitrary curated-source promotion") }

        var importedRecord = ReadingRecord()
        importedRecord.paragraphCount = 5
        importedRecord.annotate(2, ReadingAnnotation(text: "旧笔记", important: true,
                                                     quote: "海面。灯塔。", subject: "灯塔"))
        let legacy = ReadingSource.imported(key: "owned.synthetic", title: "导入",
                                             record: importedRecord, vocabulary: ["灯塔"])!
        let legacyNote = first(legacy)
        if case .some = legacyNote.sampleNoteSource { preconditionFailure("no legacy imported promotion") }
        precondition(legacyNote.original == "海面。")
        precondition(KnowledgeMap(samples: [legacy], verifiedRows: []).notes.isEmpty)

        let digest = String(repeating: "a", count: 64)
        let verified = KnowledgeMap.VerifiedRow(address: PageAddress(book: "owned." + digest, page: 2),
                                                title: "严格原文", revision: "import-1:" + digest,
                                                fullRow: "海面。灯塔。", bookmarked: false,
                                                note: .init(text: "核对笔记", important: true, rankingSubject: "灯塔"))
        let strictNote = KnowledgeMap(samples: [], verifiedRows: [verified]).notes.first!
        if case .some = strictNote.sampleNoteSource { preconditionFailure("verified row is not a sample") }
        precondition(strictNote.annotation == nil)
        precondition(strictNote.verifiedRow != nil && strictNote.original.utf8.elementsEqual(verified.fullRow.utf8))
        print("E02_BUNDLED_NOTE_SOURCE_CHECK_OK")
    }
}
