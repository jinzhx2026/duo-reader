import Foundation
import CryptoKit

enum FixtureFailure: Error { case invalid }
func require(_ yes: @autoclosure () -> Bool, _ why: String) throws {
    guard yes() else { FileHandle.standardError.write(Data((why + "\n").utf8)); throw FixtureFailure.invalid }
}
typealias Candidate = (CollectionPassages.Source, String, Data)
final class Trace {
    private let lock = NSLock()
    private var rows: [URL] = []
    func append(_ url: URL) { lock.lock(); defer { lock.unlock() }; rows.append(url) }
    func read() -> [URL] { lock.lock(); defer { lock.unlock() }; return rows }
}
@main struct F04Checks {
    static func main() async throws {
        let root = FileManager.default.temporaryDirectory.appendingPathComponent("f04-live-citation-" + UUID().uuidString, isDirectory: true)
        try FileManager.default.createDirectory(at: root, withIntermediateDirectories: false)
        defer { ImportedBook.setObserver(nil); try? FileManager.default.removeItem(at: root) }
        let txt = ["苹果是一种水果。\n", "苹果是一家科技公司。\n番茄又称西红柿。\n", "西红柿又称番茄。\n"]
        let changed = Data("苹果是一种蔬菜。\n".utf8)
        let raw = txt.map { Data($0.utf8) }
        try require(changed.count == raw[0].count && changed != raw[0], "equal-length different source")
        let sources = raw.map { data -> CollectionPassages.Source in
            let digest = SHA256.hash(data: data).map { String(format: "%02x", $0) }.joined()
            return CollectionPassages.Source(digest: digest, file: root.appendingPathComponent(digest + ".txt"))
        }
        var candidates: [Candidate] = []
        for i in sources.indices {
            try raw[i].write(to: sources[i].file, options: .withoutOverwriting)
            let opened = try VolumeSnapshot.open(sources[i])
            var record = ReadingRecord()
            record.paragraphCount = opened.paragraphs.count
            for j in opened.paragraphs.indices {
                opened.capture(j, key: sources[i].key, quote: opened.paragraphs[j], terms: [], afterDwell: true, into: &record)
            }
            let data = try JSONEncoder().encode(record)
            candidates.append((sources[i], ["A","B","C"][i], data))
        }
        let healthy = await CitationReview.worker(candidates, matching: nil)
        try require(healthy.count == 2, "two exact glossary proposals")
        let a = healthy[0], b = healthy[1]
        try require(a.relation == .distinguish && a.left.key == sources[0].key && a.right.key == sources[1].key && a.left.paragraph == 0 && a.right.paragraph == 0 && a.left.sentence == "苹果是一种水果。" && a.right.sentence == "苹果是一家科技公司。", "actual A/B proposal identity")
        try require(b.relation == .alias && b.left.key == sources[1].key && b.right.key == sources[2].key && b.left.paragraph == 1 && b.right.paragraph == 0 && b.left.sentence == "番茄又称西红柿。" && b.right.sentence == "西红柿又称番茄。", "actual B/C proposal identity")
        try require(a.left.revision == sources[0].revision && a.right.revision == sources[1].revision && b.left.revision == sources[1].revision && b.right.revision == sources[2].revision, "exact captured revisions")
        func arm(_ sequence: [URL]) -> Trace {
            let trace = Trace()
            ImportedBook.setObserver { bytes, url in
                trace.append(url)
                let seen = trace.read()
                try require(seen.count <= sequence.count && seen == Array(sequence.prefix(seen.count)), "exact deterministic parse order")
                if url == sources[1].file {
                    // A completed its verified open/eligibility before this B parse.
                    // Probe A's current raw leaf; only synthetic A is replaced.
                    let prior = try Data(contentsOf: sources[0].file)
                    try require(prior == raw[0] && bytes == raw[1], "late mutation preimage")
                    try changed.write(to: sources[0].file, options: .atomic)
                }
            }
            return trace
        }
        let trace = arm(sources.map(\.file))
        let late = await CitationReview.worker(candidates, matching: nil)
        ImportedBook.setObserver(nil)
        try require(trace.read() == sources.map(\.file), "all three actual snapshot opens observed")
        let replaced = try Data(contentsOf: sources[0].file)
        try require(replaced == changed, "actual synthetic same-length A replacement")
        #if F04_LEGACY
        try require(late == healthy, "old worker admits stale A/B plus healthy B/C")
        #else
        try require(late == [b], "new worker rejects only stale A/B")
        #endif
        try raw[0].write(to: sources[0].file, options: .atomic)
        let pairTrace = arm(Array(sources.prefix(2)).map(\.file))
        let requested = await CitationReview.worker(Array(candidates.prefix(2)), matching: a)
        ImportedBook.setObserver(nil)
        try require(pairTrace.read() == Array(sources.prefix(2)).map(\.file), "exact requested pair opens")
        #if F04_LEGACY
        try require(requested == [a], "old specific stale pair accepted")
        #else
        try require(requested.isEmpty, "new specific stale pair rejected")
        #endif
        // Before-open corruption remains rejected on both revisions.
        let invalid = await CitationReview.worker(candidates, matching: nil)
        try require(invalid == [b], "before-open corruption rejects A/B on both")
        try raw[0].write(to: sources[0].file, options: .atomic)
        let restored = await CitationReview.worker(candidates, matching: nil)
        try require(restored == healthy, "exact restored bytes recover both pairs/order")
        let specific = await CitationReview.worker(Array(candidates.suffix(2)), matching: b)
        try require(specific == [b], "healthy matching pair preserved")
        #if !F04_LEGACY
        // Deterministic cancellation on the last parse, after all earlier
        // opens. The exact detached worker must not return any pair.
        let cancellation = Trace()
        ImportedBook.setObserver { bytes, url in
            cancellation.append(url)
            if url == sources[2].file {
                try require(bytes == raw[2], "actual last source bytes")
                withUnsafeCurrentTask { $0?.cancel() }
            }
        }
        let cancelled = await CitationReview.worker(candidates, matching: nil)
        ImportedBook.setObserver(nil)
        try require(cancellation.read() == sources.map(\.file) && cancelled.isEmpty, "cancelled detached worker no pairs")
        #endif
        for i in sources.indices {
            let final = try Data(contentsOf: sources[i].file)
            try require(final == raw[i], "all disposable originals restored")
        }
        #if F04_LEGACY
        print("F04_EXACT_LEGACY_WORKER_STALE_CITATION_OBSERVED")
        #else
        print("F04_EXACT_WORKER_LATE_CITATION_RECHECK_OK")
        #endif
    }
}
