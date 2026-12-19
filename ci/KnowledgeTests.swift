import Foundation

func testKnowledgeMap() {
    var imported = ReadingRecord()
    imported.paragraphCount = 120_000
    imported.remember(110_000, text: "灯塔照亮了海面。", terms: ["灯塔"])
    imported.annotate(110_000, ReadingAnnotation(text: "", important: true, quote: "灯塔照亮了海面。", subject: nil))
    precondition(imported.importantNotes == [110_000])
    let first = ReadingSource.imported(key: "owned.x", title: "航行", record: imported, vocabulary: [])!
    imported.remember(99, text: "岸上的灯塔。", terms: ["灯塔"])
    let other = ReadingSource.imported(key: "owned.y", title: "港口", record: imported, vocabulary: [])!
    let tree = KnowledgeMap([first, other])
    precondition(tree.topics.first?.crossesBooks == true && tree.passages.count == 3)
    precondition(first.text.pages.count == 1 && tree.passages.first?.address.page == 110_000)
    precondition(KnowledgeMap([first]).topics.first?.crossesBooks == false)
    let shared = tree.index[0]
    for i in shared.sources.indices {
        precondition(shared.sources[shared.comparison(to: i)].address.book != shared.sources[i].address.book)
    }
    for index in 0..<40 { imported.remember(index, text: "河流", terms: ["河流"]) }
    precondition(imported.extracts?.count == 32 && imported.extracts?.first?.index == 8)
    let editions: [LibraryText] = [.harbor, .river, .night, .maps]
    precondition(Set(editions.flatMap(\.pages)).count == 48)
    let old = try! JSONDecoder().decode(ReadingRecord.self, from: Data(#"{"page":4,"bookmarks":[4]}"#.utf8))
    precondition(old.page == 4 && old.notes.isEmpty && old.seen.isEmpty && old.bookmarks == [4])
    var sources = [ReadingSource]()
    for (index, edition) in editions.enumerated() {
        var source = ReadingSource(key: String(index), title: String(index), text: edition, record: ReadingRecord())
        precondition(KnowledgeMap([source]).topics.isEmpty)
        source.record.visit(ReadingWindow(count: 12, spread: true, anchor: 0))
        source.record.visit(ReadingWindow(count: 12, spread: false, anchor: 11))
        let partial = KnowledgeMap([source])
        precondition(partial.passages.map(\.address.page) == [0, 1, 11])
        let full = KnowledgeMap([source], includeUnseen: true)
        precondition(full.passages.count == 12 && source.record.seen.count == 3)
        precondition(full.topics.count == 7 && !full.links.isEmpty)
        var focused = full
        let target = full.index.last!
        focused.focus(on: target.name)
        precondition(focused.topics.first?.name == target.name && focused.topics.count <= 7)
        for related in focused.topics.dropFirst() {
            precondition(target.sources.contains { $0.subjects.contains(related.name) })
        }
        focused.focus(on: nil)
        precondition(focused.topics.map(\.name) == full.topics.map(\.name))
        precondition(full.takeaways.count == 5 && Set(full.takeaways.map(\.quote)).count == 5)
        for link in full.links {
            precondition(!link.sources.isEmpty)
            for hit in link.sources {
                let body = edition.pages[hit.address.page]
                precondition(body.contains(full.topics[link.a].name) && body.contains(full.topics[link.b].name))
            }
        }
        for item in full.takeaways {
            precondition(edition.pages[item.source.address.page].contains(item.quote))
        }
        for topic in full.topics {
            for hit in topic.sources {
                precondition(hit.quote(for: topic.name).contains(topic.name))
            }
        }
        for i in edition.pages.indices {
            source.record.visit(ReadingWindow(count: 12, spread: false, anchor: i))
        }
        sources.append(source)
    }
    let whole = KnowledgeMap(sources)
    precondition(whole.passages.count == 48 && Set(whole.passages.map(\.id)).count == 48)
    precondition(whole.topics.contains { $0.name == "灯塔" && $0.crossesBooks })
    precondition(whole.topics.first?.crossesBooks == true)
    let suite = "test.knowledge.\(UUID().uuidString)"
    let store = UserDefaults(suiteName: suite)!
    defer { store.removePersistentDomain(forName: suite) }
    // Only the annotated quote keeps its vocabulary after the 32-entry window.
    var longBook = ReadingRecord()
    longBook.paragraphCount = 200
    longBook.remember(4, text: "月光下的海港。灯塔照亮了海面。", terms: ["海港", "灯塔", "海面"])
    longBook.annotate(4, ReadingAnnotation(text: "", important: true, quote: "灯塔照亮了海面。", subject: "海面"))
    for i in 5...50 { longBook.remember(i, text: "河流", terms: ["河流"]) }
    longBook.save(key: "long", store: store)
    var restored = ReadingRecord.load(key: "long", count: 200, store: store)
    precondition(restored.extracts?.count == 32 && restored.notes[4]?.evidenceTerms == ["灯塔", "海面"])
    func archivedMap() -> KnowledgeMap {
        let saved = ReadingSource.imported(key: "owned.long", title: "航路", record: restored, vocabulary: [])!
        return KnowledgeMap([first, saved])
    }
    let sharedLight = archivedMap().index.first { $0.name == "灯塔" }!
    precondition(sharedLight.crossesBooks && sharedLight.sources.contains { $0.address == PageAddress(book: "owned.long", page: 4) })
    restored.annotate(4, ReadingAnnotation(text: "改写", important: false, quote: "灯塔照亮了海面。", subject: "海面"))
    precondition(archivedMap().index.contains { $0.name == "灯塔" && $0.crossesBooks })
    restored.annotate(4, ReadingAnnotation(text: "", important: false, quote: "", subject: nil))
    precondition(!archivedMap().index.contains { $0.crossesBooks })
    print("Atlas: archived quote survives cache eviction, reload, edit and deletion")
    var record = sources[0].record
    let quote = KnowledgeMap([sources[0]]).passages[11].quote(for: "灯塔")
    precondition(record.shelfMark == .visited)
    record.annotate(11, ReadingAnnotation(text: "灯塔亮了", important: true, quote: quote, subject: "灯塔"))
    record.annotate(0, ReadingAnnotation(text: "一封信", important: false, quote: "信封上是她自己的字。", subject: "信封"))
    precondition(record.shelfMark == .starred)
    sources[0].record = record
    let annotated = KnowledgeMap(sources)
    precondition(annotated.notes.first?.note == "灯塔亮了" && annotated.notes.count == 2)
    precondition(annotated.topics.first?.priority == 3)
    precondition(annotated.topics.filter { $0.priority == 3 }.map(\.name) == ["灯塔"])
    precondition(annotated.notes.first?.original == quote)
    precondition(annotated.topics.first?.sources.first?.address.page == 11)
    precondition(annotated.takeaways.allSatisfy { $0.quote != "灯塔亮了" })
    record.save(key: "harbor", store: store)
    precondition(ReadingRecord.load(key: "harbor", count: 12, store: store) == record)
    let short = ReadingRecord.load(key: "harbor", count: 3, store: store)
    precondition(short.seen.count == 3 && short.notes.count == 1 && short.importantNotes.isEmpty)
    record.annotate(11, ReadingAnnotation(text: " ", important: false, quote: "", subject: nil))
    precondition(record.importantNotes.isEmpty && record.notes.count == 1)
    precondition(record.shelfMark == .annotated)
    print("Atlas: 48 pages, visited-only scope, quoted evidence, cross-book links and notes passed")
}
