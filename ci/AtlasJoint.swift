    let left, right: KnowledgeMap.Passage
    let topic: String
    let sources: [ReadingSource]
    let store: CollectionStore?
    var a: String { left.quote(for: topic) }
    var b: String { right.quote(for: topic) }
    init(_ gate: Gate) {
        left = gate.hits[0]
        right = gate.hits[1]
        topic = gate.topic
        sources = gate.sources
        store = gate.store
    }
// PROBE
@MainActor func joint() async {
    typealias Model = LanguageModelSession
    let defaults = UserDefaults.standard
    let books = [OwnedVolume(id: String(repeating: "c", count: 64), title: "自编海图"),
                 OwnedVolume(id: String(repeating: "d", count: 64), title: "自编渔港")]
    let shelf = CollectionStore(index: .init(volumes: books), available: true)
    var sources = [ReadingSource]()
    for volume in books {
        let src = CollectionPassages.Source(digest: volume.id, file: shelf.url(volume))
        let lines = try! VolumeSnapshot.open(src).paragraphs
        precondition(defaults.data(forKey: src.key) == nil)
        let reader = DwellReader(ProbeSnapshot(paragraphs: lines, source: src), defaults: defaults)
        reader.reopen()
        await reader.settle(2, after: 1400)
        let saved = ReadingRecord.load(key: src.key, count: lines.count, store: defaults)
        precondition(saved.page == 2 && saved.seen == [0])
        precondition(saved.extracts?.map(\.index) == [2])
        precondition(saved.extracts?.first?.dwellRevision == src.revision)
        precondition(saved.extracts?.first?.capturedRevision == src.revision)
        sources.append(ReadingSource.imported(key: src.key, title: volume.title, record: saved, vocabulary: [])!)
    }
    let graph = KnowledgeMap(sources)
    let topic = graph.index.first { $0.name == "灯塔" }!
    let hits = books.map { book in topic.sources.first { $0.address.book == book.storageKey }! }
    precondition(hits.allSatisfy { $0.address.page == 2 })
    let gate = Gate(sources: sources, hits: hits, topic: topic.name, store: shelf)
    let initial = await gate.verified()
    precondition(initial && Model.prompts.isEmpty)
    let card = Card(gate)
    precondition(card.a == "海图上的灯塔指向南岸码头。" && card.b == "港口边的灯塔照亮北岸渔船。")
    let answer = AtlasComparison(first: "南岸码头", second: "北岸渔船", insight: "灯塔分别指向码头和照亮渔船。")
    func data() -> [Data] { books.map { defaults.data(forKey: $0.storageKey)! } }
    let before = data()
    let approved = await card.begin()
    Model.finish(answer)
    await approved.value
    precondition(card.visible.contains(answer.insight) && Model.prompts.count == 1 && data() == before)
    print("JOINT two current later paragraphs, explicit comparison once PASS")

    // Revoke only the second stored dwell qualification while the model waits.
    let pending = await card.begin()
    let key = books[1].storageKey
    var json = try! JSONSerialization.jsonObject(with: before[1]) as! [String: Any]
    var entries = json["extracts"] as! [[String: Any]]
    entries[0].removeValue(forKey: "dwellRevision")
    json["extracts"] = entries
    defaults.set(try! JSONSerialization.data(withJSONObject: json), forKey: key)
    let withdrawn = data()
    Model.finish(answer)
    await pending.value
    precondition(!card.visible.contains(answer.insight) && !card.busy)
    let denied = await gate.verified()
    precondition(!denied)
    card.click()
    let retry = Task { await card.run() }
    while card.busy && Model.waiting.isEmpty { await Task.yield() }
    precondition(Model.waiting.isEmpty && Model.prompts.count == 2)
    await retry.value
    precondition(data() == withdrawn && !card.visible.contains(answer.insight))
    for book in books {
        let record = ReadingRecord.load(key: book.storageKey, count: 3, store: defaults)
        precondition(record.seen == [0] && record.page == 2)
        precondition(defaults.integer(forKey: book.storageKey + ".paragraph") == 2)
    }
    print("JOINT revoked dwell: late result and cached retry blocked, progress unchanged PASS")
}
