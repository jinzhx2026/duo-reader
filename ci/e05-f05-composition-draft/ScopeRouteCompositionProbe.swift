import Foundation

// One new compatibility fixture on actual unchanged graph construction and
// both composed policy helpers. No UI, persistence or external data.
@main struct ScopeRouteCompositionProbe {
    static func main() {
        let text = LibraryText(subjects: ["灯塔"], pages: ["灯塔甲。", "灯塔乙。", "灯塔丙。"])
        var fixedRecord = ReadingRecord(page: 1)
        fixedRecord.visit(ReadingWindow(count: 3, spread: false, anchor: 0))
        fixedRecord.visit(ReadingWindow(count: 3, spread: false, anchor: 1))
        let fixed = ReadingSource(key: "fixed", title: "同名藏书", text: text, record: fixedRecord)
        let fixed0 = PageAddress(book: fixed.key, page: 0)
        let fixed1 = PageAddress(book: fixed.key, page: 1)
        let unseen = PageAddress(book: fixed.key, page: 2)
        let part = KnowledgeMap([fixed])
        let whole = KnowledgeMap([fixed], includeUnseen: true)
        precondition(KnowledgeMap.offersWholeBook([fixed]))
        precondition(part.scopeCaption([fixed], whole: false) == "已翻阅 2 页")
        precondition(whole.scopeCaption([fixed], whole: true) == "全书 3 页")
        let partTopic = part.topics.first { $0.name == "灯塔" }!
        let wholeTopic = whole.topics.first { $0.name == "灯塔" }!
        let partialRoute = AtlasTopicSourceRoute(topic: partTopic, root: nil, selected: fixed0)!
        // The scope label/admission does not widen an already listed
        // choice. Same offered PageAddress remains resolvable, newly
        // admitted whole-book addresses were not originally listed.
        precondition(partialRoute.resolve(fixed1, in: wholeTopic, root: nil) != nil)
        precondition(partialRoute.resolve(unseen, in: wholeTopic, root: nil) == nil)
        let wholeRoute = AtlasTopicSourceRoute(topic: wholeTopic, root: nil, selected: unseen)!
        precondition(wholeRoute.resolve(unseen, in: partTopic, root: nil) == nil)

        var candidate = ReadingRecord(page: 4)
        candidate.paragraphCount = 16
        candidate.remember(8, text: "灯塔星光。", terms: ["灯塔"],
                           verifiedRevision: "import-1:test", afterDwell: true)
        let imported = ReadingSource.imported(key: "owned.test", title: "同名藏书",
                                              record: candidate, vocabulary: [])!
        let imported8 = PageAddress(book: imported.key, page: 8)
        var graph = KnowledgeMap([fixed, imported])
        graph.focus(on: "灯塔")
        precondition(graph.scopeCaption([fixed, imported], whole: false) == "阅读线索 3 条")
        precondition(graph.scopeCaption([fixed, imported], whole: true) == "阅读线索 3 条")
        precondition(!KnowledgeMap.offersWholeBook([fixed, imported]))
        precondition(!KnowledgeMap.offersWholeBook([imported]))
        precondition(imported.paragraphIDs == [8])
        let topic = graph.topics.first { $0.name == "灯塔" }!
        let route = AtlasTopicSourceRoute(topic: topic, root: "灯塔", selected: fixed0)!
        precondition(Set(route.books.map(\.key)) == Set([fixed.key, imported.key]))
        precondition(route.books[0].label != route.books[1].label)
        precondition(route.books.first { $0.key == imported.key }!.entries[0].label == "第 9 段")
        let selection = route.resolve(imported8, in: topic, root: "灯塔")!
        precondition(topic.sources[selection].address == imported8)
        let reranked = KnowledgeMap.Topic(name: topic.name, sources: Array(topic.sources.reversed()))
        precondition(route.resolve(imported8, in: reranked, root: "灯塔") != nil)
        precondition(route.resolve(imported8, in: reranked, root: nil) == nil)
        let removed = KnowledgeMap.Topic(name: topic.name, sources: topic.sources.filter { $0.address != imported8 })
        precondition(route.resolve(imported8, in: removed, root: "灯塔") == nil)
        let duplicate = KnowledgeMap.Topic(name: topic.name, sources: topic.sources + [topic.sources[selection]])
        precondition(route.resolve(imported8, in: duplicate, root: "灯塔") == nil)
        precondition(fixed.record == fixedRecord && fixedRecord.seen == [0,1] && fixedRecord.page == 1)
        precondition(imported.record == candidate && candidate.seen.isEmpty && candidate.page == 4)
        precondition(graph.passages.count == 3 && graph.topics[0].name == "灯塔")
        print("E05_F05_SCOPE_ROUTE_COMPOSITION_OK")
    }
}
