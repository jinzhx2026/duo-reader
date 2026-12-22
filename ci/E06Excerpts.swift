import Foundation

/*WINDOW*/
/*REVIEW*/

// Deliberately substitute disk verification. The actual loader still checks
// membership, current defaults, committed visits and exact versioned text.
struct OwnedVolume: Equatable {
    let id = String(repeating: "a", count: 64)
    let title = "自编航记"
    var storageKey: String { "owned." + id }
    var file: String { id + ".txt" }
}
struct CollectionStore {
    struct Index { let volumes: [OwnedVolume] }
    let index: Index
    let available: Bool
    func url(_ volume: OwnedVolume) -> URL {
        URL(fileURLWithPath: available ? "/fixture" : "/withdrawn")
    }
}
enum CollectionPassages {
    struct Source {
        let digest: String
        let file: URL
        var key: String { "owned." + digest }
        var revision: String { "import-1:" + digest }
    }
}
struct VolumeSnapshot {
    static let lines = ["未读的甲段。", "另一条未读的乙段。", "海图上的灯塔指向南岸码头。"]
    let paragraphs: [String]
    static func open(_ source: CollectionPassages.Source) throws -> Self {
        guard source.file.path == "/fixture" else { throw CocoaError(.fileReadCorruptFile) }
        return Self(paragraphs: lines)
    }
}
/*LOADER*/

struct Gate {
    let sources: [ReadingSource]
    let hits: [KnowledgeMap.Passage]
    let topic: String
    let store: CollectionStore
    /*REQUEST*/
    private var identity: Request {
        let root: String? = nil
        /*IDENTITY*/
        return request
    }
    func reuses(_ other: Self) -> Bool { identity == other.identity }
    @MainActor func verified() async -> Bool { await matches(identity) }
/*MATCHES*/

// A rendering sink, not an iOS view. Exercise the production row body and
// collect the exact title, string and navigation address that would be emitted.
typealias Rows = [String]
@resultBuilder enum Stack {
    static func buildBlock(_ parts: Rows...) -> Rows { parts.flatMap { $0 } }
}
enum Alignment { case leading }
func ScrollView(@Stack content: () -> Rows) -> Rows { content() }
func VStack(alignment: Alignment, spacing: Int, @Stack content: () -> Rows) -> Rows { content() }
func Text(_ value: String) -> Rows { ["text:" + value] }
func ForEach(_ items: [KnowledgeMap.Takeaway], content: (KnowledgeMap.Takeaway) -> Rows) -> Rows {
    items.flatMap(content)
}
struct Display {
    let graph: KnowledgeMap
    let accepted: [PageAddress: String]
    func sourceTitle(_ hit: KnowledgeMap.Passage) -> Rows { ["title:" + hit.id] }
    func actions(_ hit: KnowledgeMap.Passage, _ quote: String) -> Rows { ["open:" + hit.id + ":" + quote] }
    func checkedTopic(_ term: String, _ hits: [KnowledgeMap.Passage], content: () -> Rows) -> Rows {
        precondition(hits.count == 1)
        let address = hits[0].address
        if address.book.hasPrefix("owned.") && accepted[address] != term { return ["unavailable"] }
        return content()
    }
    var excerpts: Rows {/*ROWS*/
    }
}

@main
enum Check {
    @MainActor static func main() async {
        let volume = OwnedVolume()
        let key = volume.storageKey
        let line = VolumeSnapshot.lines[2]
        let revision = "import-1:" + volume.id
        let defaults = UserDefaults.standard // disposable no-network container
        var failures = 0
        for name in ["valid", "unvisited", "legacy", "wrong-version", "changed", "retired",
                     "file-unavailable", "withdrawn", "restored"] {
            var record = ReadingRecord()
            record.paragraphCount = 3
            record.page = 2
            if name != "unvisited" { record.visit(ReadingWindow(count: 3, spread: false, anchor: 2)) }
            if name == "withdrawn" {
                record.annotate(2, ReadingAnnotation(text: "个人解释", important: true, quote: line,
                                                     subject: nil), verifiedRevision: revision)
            } else {
                let tag = name == "legacy" ? nil : name == "wrong-version" ? "import-0:" + volume.id : revision
                record.remember(2, text: name == "changed" ? "海图上的灯塔指向北岸码头。" : line,
                                terms: ["灯塔"], verifiedRevision: tag)
            }
            let src = ReadingSource.imported(key: key, title: volume.title, record: record, vocabulary: [])!
            let graph = KnowledgeMap([src])
            precondition(graph.takeaways.count == 1)
            let hit = graph.takeaways[0]
            precondition(hit.source.address == PageAddress(book: key, page: 2))
            var current = record
            if name == "withdrawn" {
                current.annotate(2, ReadingAnnotation(text: "", important: false, quote: "", subject: nil))
            }
            current.save(key: key, store: defaults)
            defaults.set(2, forKey: key + ".paragraph")
            let prior = defaults.data(forKey: key)!
            let store = CollectionStore(index: .init(volumes: name == "retired" ? [] : [volume]),
                                        available: name != "file-unavailable")
            let valid = await Gate(sources: [src], hits: [hit.source], topic: hit.quote, store: store).verified()
            precondition(valid == (name == "valid" || name == "restored"))
            let display = Display(graph: graph, accepted: valid ? [hit.source.address: hit.quote] : [:])
            let values = Array(display.excerpts.dropFirst())
            let expected = valid ? ["title:" + key + "#2", "text:" + line, "open:" + key + "#2:" + line] : ["unavailable"]
            print("E06", name, "verified", valid, "visible", values.contains("text:" + hit.quote),
                  "action", values.contains { $0.hasPrefix("open:") })
            if values != expected { failures += 1 }
            precondition(src.record == record && defaults.data(forKey: key) == prior &&
                         defaults.integer(forKey: key + ".paragraph") == 2)
        }

        // The in-place note editor updates the record, not the already captured
        // LibraryText. ForEach and .task(id:) must not reuse an accepted result.
        var note = ReadingRecord()
        note.paragraphCount = 3
        note.visit(ReadingWindow(count: 3, spread: false, anchor: 2))
        note.annotate(2, ReadingAnnotation(text: "个人解释", important: true, quote: line, subject: nil),
                      verifiedRevision: revision)
        note.save(key: key, store: defaults)
        var cached = ReadingSource.imported(key: key, title: volume.title, record: note, vocabulary: [])!
        let store = CollectionStore(index: .init(volumes: [volume]), available: true)
        let original = KnowledgeMap([cached]).takeaways[0]
        let priorGate = Gate(sources: [cached], hits: [original.source], topic: original.quote, store: store)
        let accepted = await priorGate.verified()
        precondition(accepted)
        cached.record.annotate(2, ReadingAnnotation(text: "", important: false, quote: "", subject: nil))
        cached.record.save(key: key, store: defaults)
        let refreshed = KnowledgeMap([cached])
        let item = refreshed.takeaways[0]
        let next = Gate(sources: [cached], hits: [item.source], topic: item.quote, store: store)
        let fresh = await next.verified()
        precondition(!fresh)
        let reused = original.id == item.id && priorGate.reuses(next)
        let visible = Display(graph: refreshed, accepted: reused ? [item.source.address:item.quote] : [:]).excerpts
        print("E06 in-place withdrawal same request", reused, "freshly verified", fresh)
        if Array(visible.dropFirst()) != ["unavailable"] { failures += 1 }

        let pages = (0..<7).map { "海岛第\($0)座灯塔映照平静海面。" }
        var progress = ReadingRecord()
        for i in [1, 4] { progress.visit(ReadingWindow(count: 7, spread: false, anchor: i)) }
        progress.page = 4
        progress.annotate(4, ReadingAnnotation(text: "私人归纳", important: true, quote: pages[4], subject: nil))
        let sample = ReadingSource(key: "sample", title: "自编七页",
                                   text: LibraryText(subjects: ["灯塔"], pages: pages), record: progress)
        for whole in [false, true, false] {
            let graph = KnowledgeMap([sample], includeUnseen: whole)
            let rows = Display(graph: graph, accepted: [:]).excerpts
            precondition(rows.first?.contains("原文摘选") == true)
            let ids = graph.takeaways.map { $0.source.address.page }
            precondition(whole ? (ids.count == 5 && ids == ids.sorted()) : ids == [1,4])
            for item in graph.takeaways {
                let page = item.source.address.page
                precondition(item.quote.utf8.elementsEqual(pages[page].utf8))
                precondition(rows.contains("open:sample#\(page):" + item.quote))
            }
            precondition(!rows.contains("text:私人归纳") && sample.record == progress)
        }
        print("E06 original-only, fixed scope, order, limit and progress PASS")
        let missing = await checkDwellSources(volume)
        failures += missing
        if failures > 0 {
            print("E06 invalid presentation states:", failures)
            exit(1)
        }
        print("E06 PASS current sources only")
    }
}
