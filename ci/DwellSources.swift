// Same virtual clock as E05. Keep, capture, restore and dwell come from the app.
struct ProbeSnapshot {
    let paragraphs: [String]
    let source: CollectionPassages.Source
    func capture(_ index: Int,/*CAPTURE*/
}

@MainActor
final class DwellReader {
    struct Volume { let storageKey: String }
    let volume: Volume
    let snapshot: ProbeSnapshot?
    let paragraphs: [String]
    let defaults: UserDefaults
    var key: String { volume.storageKey + ".paragraph" }
    var reading = ReadingRecord()
    var position: Int?
    var closing = false
    private var clock = Duration.zero
    private var deadline = Duration.zero
    private var timer: CheckedContinuation<Void, Never>?
    private var tokenization: CheckedContinuation<Void, Never>?
    private(set) var tokenCalls = 0

    init(_ book: ProbeSnapshot, defaults: UserDefaults) {
        self.defaults = defaults
        self.snapshot = book
        self.volume = Volume(storageKey: book.source.key)
        self.paragraphs = book.paragraphs
    }
    func reopen() {
        let citedParagraph: Int? = nil
        /*RESTORE*/
    }
    private func keep(_ i: Int) {/*KEEP*/
    }
    private func dwell() async {/*DWELL*/
    }

    private func wait(for delay: Duration) async {
        deadline = clock + delay
        await withCheckedContinuation { timer = $0 }
    }
    private func termsForProbe(_ excerpt: String) async -> [String] {
        tokenCalls += 1
        await withCheckedContinuation { tokenization = $0 }
        return ["灯塔"].filter { excerpt.contains($0) }
    }
    func begin(_ index: Int) async -> Task<Void, Never> {
        precondition(timer == nil && tokenization == nil)
        closing = false
        position = index
        keep(index)
        let task = Task { await self.dwell() }
        while timer == nil { await Task.yield() }
        return task
    }
    func advance(_ milliseconds: Int) {
        clock += .milliseconds(milliseconds)
        if clock >= deadline { wake() }
    }
    func wake() {
        let saved = timer
        timer = nil
        saved?.resume()
    }
    func parsing() async {
        while tokenization == nil { await Task.yield() }
    }
    func finish(_ task: Task<Void, Never>) async {
        let saved = tokenization
        tokenization = nil
        saved?.resume()
        await task.value
    }
    func settle(_ index: Int, after ms: Int) async {
        let job = await begin(index)
        advance(ms)
        await parsing()
        await finish(job)
    }
}

@MainActor
func checkDwellSources(_ volume: OwnedVolume) async -> Int {
    let key = volume.storageKey
    let defaults = UserDefaults.standard
    defaults.removeObject(forKey: key)
    defaults.removeObject(forKey: key + ".paragraph")
    let shelf = CollectionStore(index: .init(volumes: [volume]), available: true)
    let archived = CollectionStore(index: .init(volumes: []), available: true)
    let missing = CollectionStore(index: shelf.index, available: false)
    let source = CollectionPassages.Source(digest: volume.id, file: shelf.url(volume))
    let lines = VolumeSnapshot.lines
    let book = ProbeSnapshot(paragraphs: lines, source: source)
    let reader = DwellReader(book, defaults: defaults)
    func disk() -> ReadingRecord { ReadingRecord.load(key: key, count: lines.count, store: defaults) }
    func rows(_ state: CollectionStore) async -> [Int]? {
        let before = defaults.data(forKey: key)
        let anchor = defaults.integer(forKey: key + ".paragraph")
        let result = await AtlasSourceCheck.load(volume, in: state)
        precondition(defaults.data(forKey: key) == before && defaults.integer(forKey: key + ".paragraph") == anchor)
        return result?.map {
            precondition($0.key == key && $0.title == volume.title && $0.revision == source.revision)
            precondition($0.sentence.utf8.elementsEqual(lines[$0.paragraph].utf8))
            return $0.paragraph
        }
    }
    var failures = 0
    func check(_ stage: String, _ wanted: [Int]) async {
        let actual = await rows(shelf)
        print("DWELL", stage, "seen", disk().seen.sorted(), "returned", actual ?? [-1], "expected", wanted)
        if actual != wanted { failures += 1 }
    }
    reader.reopen()
    let quick = await reader.begin(1)
    reader.advance(1399)
    quick.cancel()
    reader.wake()
    await quick.value
    precondition(disk().page == 1 && disk().seen == [0] && disk().extracts == nil)
    await check("1399-cancel", [])
    let annotation = ReadingAnnotation(text: "合成笔记", important: true, quote: lines[1], subject: nil)
    book.capture(1, key: key, quote: lines[1], terms: [], annotation: annotation, into: &reader.reading)
    reader.reading.save(key: key, store: defaults)
    precondition(disk().notes[1]?.capturedRevision == source.revision)
    await check("note-without-dwell", [])
    let move = await reader.begin(2)
    reader.advance(1400)
    await reader.parsing()
    move.cancel()
    await reader.finish(move)
    await check("cancel-during-tokenization", [])
    let history = disk()
    precondition(history.seen == [0] && history.page == 2)
    await reader.settle(2, after: 1400)
    let saved = disk()
    precondition(saved.extracts?.last?.capturedRevision == source.revision)
    precondition(saved.seen == history.seen && saved.page == history.page && saved.notes == history.notes)
    precondition(saved.shelfBookmark(count: lines.count) == history.shelfBookmark(count: lines.count))
    await check("later-1400", [2])
    let fresh = DwellReader(book, defaults: defaults)
    fresh.reopen()
    precondition(fresh.position == 2 && fresh.reading == saved)
    await check("reopened", [2])
    let absent = await rows(archived)
    let bad = await rows(missing)
    precondition(absent == nil && bad == nil)
    await check("restored", [2])
    await fresh.settle(0, after: 1401)
    let final = disk()
    precondition(final.extracts?.map(\.index) == [1,2,0] && final.page == 0 && final.seen == [0])
    await check("source-order", [0,2])
    let imported = ReadingSource.imported(key: key, title: volume.title, record: final, vocabulary: [])!
    let graph = KnowledgeMap([imported])
    let hit = graph.takeaways.first { $0.source.address.page == 2 }!
    let verified = await Gate(sources: [imported], hits: [hit.source], topic: hit.quote, store: shelf).verified()
    let view = Display(graph: graph, accepted: verified ? [hit.source.address:hit.quote] : [:])
    let visible = view.excerpts.contains("open:" + key + "#2:" + lines[2])
    print("DWELL later topic", verified, "takeaway action", visible)
    if !verified || !visible { failures += 1 }
    precondition(disk() == final)
    return failures
}
