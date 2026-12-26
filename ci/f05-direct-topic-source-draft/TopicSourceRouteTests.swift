import Foundation

@main
struct TopicSourceRouteTests {
    static func hit(_ book: String, _ title: String, _ page: Int) -> KnowledgeMap.Passage {
        KnowledgeMap.Passage(address: PageAddress(book: book, page: page),
                              book: title, heading: "", lines: ["合成灯塔。"],
                              subjects: ["灯塔"], bookmarked: false, annotation: nil)
    }

    static func main() {
        let a = "owned." + String(repeating: "a", count: 64)
        let b = "owned." + String(repeating: "b", count: 64)
        let x = hit(a, "同名藏书", 7), y = hit(b, "同名藏书", 7), z = hit(a, "同名藏书", 2)
        let topic = KnowledgeMap.Topic(name: "灯塔", sources: [x, y, z])
        let route = AtlasTopicSourceRoute(topic: topic, root: "航海", selected: x.address)!
        precondition(route.books.map(\.key) == [a,b])
        precondition(route.books[0].entries.map(\.address) == [z.address,x.address])
        precondition(route.books[1].entries.map(\.address) == [y.address])
        precondition(route.books[0].label != route.books[1].label)
        precondition(route.books[0].label.contains("同名藏书 1") && route.books[1].label.contains("同名藏书 2"))
        precondition(route.books[0].entries[0].label == "第 3 段")
        precondition(route.books[1].entries[0].accessibilityID != route.books[0].entries[1].accessibilityID)
        precondition(route.selected == x.address)

        // Direct target is exact book + original paragraph, not a graph rank,
        // title match, cycling offset or sibling from a same-named book.
        precondition(route.resolve(y.address, in: topic, root: "航海") == 1)
        let reRanked = KnowledgeMap.Topic(name: "灯塔", sources: [z,x,y])
        precondition(route.resolve(y.address, in: reRanked, root: "航海") == 2)
        precondition(route.resolve(x.address, in: reRanked, root: "航海") == 1)
        precondition(route.resolve(y.address, in: reRanked, root: nil) == nil)
        precondition(route.resolve(y.address, in: KnowledgeMap.Topic(name: "潮汐", sources: [y,z]), root: "航海") == nil)
        precondition(route.resolve(y.address, in: KnowledgeMap.Topic(name: "灯塔", sources: [x,z]), root: "航海") == nil)
        precondition(route.resolve(y.address, in: KnowledgeMap.Topic(name: "灯塔", sources: [y,y,z]), root: "航海") == nil)
        precondition(route.resolve(y.address, in: KnowledgeMap.Topic(name: "灯塔", sources: [x,hit(b, "已改名", 7)]), root: "航海") == nil)
        let unseen = hit(b, "同名藏书", 19)
        precondition(route.resolve(unseen.address, in: KnowledgeMap.Topic(name: "灯塔", sources: [x,unseen]), root: "航海") == nil)
        precondition(AtlasTopicSourceRoute(topic: KnowledgeMap.Topic(name: "灯塔", sources: [x,x]), root: nil, selected: x.address) == nil)
        precondition(AtlasTopicSourceRoute(topic: KnowledgeMap.Topic(name: "灯塔", sources: [x,hit(a, "冲突名", 4)]), root: nil, selected: x.address) == nil)
        precondition(AtlasTopicSourceRoute(topic: KnowledgeMap.Topic(name: "灯塔", sources: [x]), root: nil, selected: x.address) == nil)
        precondition(AtlasTopicSourceRoute(topic: KnowledgeMap.Topic(name: "灯塔", sources: [x,hit(b, "同名藏书", Int.max)]), root: nil, selected: x.address) == nil)
        precondition(AtlasTopicSourceRoute(topic: topic, root: nil, selected: unseen.address) == nil)

        // Exercise actual KnowledgeMap and imported record types, not a
        // stand-in route representation. Choosing a source cannot modify
        // the reader record, bookmarks, visits, notes or graph.
        var first = ReadingRecord(page: 1); first.paragraphCount = 20
        first.bookmarks = [1]; first.remember(7, text: "灯塔照亮海面。", terms: ["灯塔"], verifiedRevision: "import-1:" + String(a.dropFirst(6)), afterDwell: true)
        var second = ReadingRecord(page: 4); second.paragraphCount = 20
        second.bookmarks = [4]; second.remember(7, text: "岸边的灯塔。", terms: ["灯塔"], verifiedRevision: "import-1:" + String(b.dropFirst(6)), afterDwell: true)
        let beforeA = first, beforeB = second
        let sourceA = ReadingSource.imported(key: a, title: "同名藏书", record: first, vocabulary: [])!
        let sourceB = ReadingSource.imported(key: b, title: "同名藏书", record: second, vocabulary: [])!
        var graph = KnowledgeMap([sourceA, sourceB])
        graph.focus(on: "灯塔")
        let selectedTopic = graph.topics[0]
        let actual = AtlasTopicSourceRoute(topic: selectedTopic, root: "灯塔", selected: selectedTopic.sources[0].address)!
        let actualOffset = actual.resolve(y.address, in: selectedTopic, root: "灯塔")!
        precondition(selectedTopic.sources[actualOffset].address == y.address)
        precondition(first == beforeA && second == beforeB && sourceA.record == beforeA && sourceB.record == beforeB)
        precondition(graph.topics[0].name == "灯塔" && graph.topics[0].sources.count == 2)
        print("F05_DIRECT_TOPIC_SOURCE_ROUTE_OK")
    }
}
