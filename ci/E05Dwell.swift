// Template for e05_dwell.py. The build fails closed when production anchors move.
import Foundation
/*REVIEW*/

struct ProbeSource: Equatable, Sendable {/*SOURCE*/
}

struct ProbeSnapshot {
    let paragraphs: [String]
    let source: ProbeSource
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

@main
enum DwellChecks {
    @MainActor static func main() async {
        let suite = "e05." + UUID().uuidString
        let defaults = UserDefaults(suiteName: suite)!
        defer { defaults.removePersistentDomain(forName: suite) }
        let source = ProbeSource(digest: String(repeating: "a", count: 64),
                                 file: URL(fileURLWithPath: "/synthetic.txt"))
        let lines = ["快速滑过灯塔。", "南岸灯塔。", "北岸灯塔。", "北岸灯塔。", "未到访灯塔。",
                     String(repeating: "光", count: 241)]
        let book = ProbeSnapshot(paragraphs: lines, source: source)
        let reader = DwellReader(book, defaults: defaults)
        func eligible(_ record: ReadingRecord, _ text: [String], _ revision: String) -> [String]? {
            let current = CitationReview.Snapshot(key: source.key, revision: revision,
                                                  title: "自编", paragraphs: text)
            return CitationReview.eligible(record, storedKey: source.key, current: current)?.paragraphs
        }
        let fast = await reader.begin(0)
        reader.advance(1399)
        precondition(reader.tokenCalls == 0 && reader.reading.extracts == nil)
        fast.cancel()
        reader.wake()
        await fast.value
        precondition(reader.tokenCalls == 0 && reader.reading.seen == [0])
        precondition(ReadingSource.imported(key: source.key, title: "自编",
                                            record: reader.reading, vocabulary: []) == nil)

        // Cancellation still wins when the deadline and wake-up coincide.
        let edge = await reader.begin(2)
        edge.cancel()
        reader.advance(1400)
        await edge.value
        precondition(reader.tokenCalls == 0)
        for mode in ["cancel", "move", "close"] {
            let pending = await reader.begin(2)
            reader.advance(1400)
            await reader.parsing()
            switch mode {
            case "cancel": pending.cancel()
            case "move": reader.position = 1
            default: reader.closing = true
            }
            await reader.finish(pending)
            precondition(reader.reading.extracts == nil)
        }
        await reader.settle(3, after: 1400)
        await reader.settle(1, after: 1401)
        let saved = reader.reading
        precondition(saved.extracts?.map(\.index) == [3, 1])
        precondition(saved.extracts?.allSatisfy { $0.capturedRevision == source.revision } == true)
        precondition(saved.seen == [0] && saved.page == 1)
        let masked = ["", lines[1], "", lines[3], "", ""]
        precondition(eligible(saved, lines, source.revision) == masked)
        precondition(eligible(saved, lines, "import-0:" + source.digest) == nil)
        var changed = lines
        changed[3] = "西岸灯塔。"
        precondition(eligible(saved, changed, source.revision) == ["", lines[1], "", "", "", ""])
        // A syntactically correct revision for another edition cannot certify this one.
        let other = ProbeSource(digest: String(repeating: "b", count: 64), file: source.file)
        let otherSnapshot = CitationReview.Snapshot(key: other.key, revision: other.revision,
                                                    title: "另一版", paragraphs: lines)
        precondition(CitationReview.eligible(saved, storedKey: other.key, current: otherSnapshot) == nil)
        var legacy = ReadingRecord()
        legacy.paragraphCount = lines.count
        legacy.remember(3, text: lines[3], terms: [])
        book.capture(3, key: source.key, quote: lines[3], terms: [], into: &legacy)
        precondition(eligible(legacy, lines, source.revision) == nil)
        var wrong = saved
        book.capture(4, key: "owned.other", quote: lines[4], terms: [], into: &wrong)
        precondition(wrong == saved)

        let imported = ReadingSource.imported(key: source.key, title: "自编", record: saved, vocabulary: [])!
        var fixed = ReadingRecord()
        fixed.visit(ReadingWindow(count: 2, spread: false, anchor: 0))
        let sample = ReadingSource(key: "sample", title: "对照",
                                   text: LibraryText(subjects: ["灯塔"], pages: ["灯塔亮起。", "灯塔熄灭。"]),
                                   record: fixed)
        let prior = defaults.data(forKey: source.key)
        precondition(prior != nil)
        for whole in [false, true, false] {
            let graph = KnowledgeMap([sample, imported], includeUnseen: whole)
            let expected = (whole ? ["sample#0", "sample#1"] : ["sample#0"]) +
                           [source.key + "#1", source.key + "#3"]
            precondition(graph.passages.map(\.id) == expected)
            precondition(imported.record == saved && sample.record == fixed && reader.reading == saved)
            precondition(defaults.integer(forKey: reader.key) == 1 && defaults.data(forKey: source.key) == prior)
            precondition(ReadingRecord.load(key: source.key, count: lines.count, store: defaults) == saved)
            precondition(eligible(imported.record, lines, source.revision) == masked)
        }
        await reader.settle(5, after: 1400)
        precondition(reader.reading.extracts?.last?.text.count == 240)
        precondition(reader.reading.extracts?.last?.capturedRevision == nil)
        precondition(eligible(reader.reading, lines, source.revision) == masked)
        print("E05 PASS controlled dwell, evidence masking, source order and analysis isolation")
    }
}
