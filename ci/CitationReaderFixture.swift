import SwiftUI
import CryptoKit

// Installed only in the disposable simulator build. The reader and editor
// receive no test-specific actions or mutations.
struct CitationReaderFixture: View {
    @EnvironmentObject private var collection: CollectionStore
    @State private var volume: OwnedVolume?
    @State private var failure = false

    var body: some View {
        Group {
            if let volume {
                HingeBookWindow { viewport, insets in
                    VolumeText(close: {}, volume: volume, viewport: viewport,
                               insets: insets, prepared: nil)
                }
            } else if failure {
                Text("F04 fixture failure")
            } else {
                ProgressView().task {
                    do { volume = try prepare() }
                    catch { failure = true; print("F04 fixture failure", error) }
                }
            }
        }
    }

    private func prepare() throws -> OwnedVolume {
        let original = Data(base64Encoded: "__ORIGINAL__")!
        let replacement = Data(base64Encoded: "__REPLACEMENT__")!
        let other = Data(base64Encoded: "__OTHER__")!
        func digest(_ data: Data) -> String {
            SHA256.hash(data: data).map { String(format: "%02x", $0) }.joined()
        }
        func check(_ ok: Bool, _ line: Int = #line) throws {
            if !ok { throw NSError(domain: "CitationReaderFixture", code: line) }
        }
        let id = digest(original)
        let volume = OwnedVolume(id: id, title: "菜园", author: "自编", file: id + ".epub",
                                 source: nil, hints: "", group: "inbox", manual: false)
        let file = collection.url(volume)
        let key = volume.storageKey
        let source = CollectionPassages.Source(digest: id, file: file)
        let pid = ProcessInfo.processInfo.processIdentifier
        let root = URL.documentsDirectory
        let marker = root.appendingPathComponent("f04-seed.txt")
        if ProcessInfo.processInfo.arguments.contains("-f04Seed") {
            try check(!FileManager.default.fileExists(atPath: file.path))
            try check(UserDefaults.standard.data(forKey: key) == nil)
            try original.write(to: file, options: .withoutOverwriting)
            try String(pid).write(to: marker, atomically: true, encoding: .utf8)
            return volume
        }
        let previous = try String(contentsOf: marker, encoding: .utf8)
        try check(previous != String(pid))
        try check(try Data(contentsOf: file) == original)
        // Inspect the persisted domain before VolumeText can visit or save.
        let plist = URL.libraryDirectory.appendingPathComponent("Preferences")
            .appendingPathComponent(Bundle.main.bundleIdentifier! + ".plist")
        let domain = try PropertyListSerialization.propertyList(from: Data(contentsOf: plist), format: nil)
        guard let bytes = (domain as? [String: Any])?[key] as? Data else { throw ImportedBook.Failure.invalid }
        try check(UserDefaults.standard.data(forKey: key) == bytes)
        let record = ReadingRecord.load(key: key, count: 2, store: .standard)
        let quote = "番茄又称西红柿。"
        let excerpt = record.extracts?.first { $0.index == 0 }
        try check(excerpt?.text == quote && excerpt?.capturedRevision == source.revision)
        let note = record.notes[1]
        try check(note?.quote == "夏日菜园。" && note?.text == "2048" && note?.capturedRevision == source.revision)
        let second = CollectionPassages.Source(digest: digest(other), file: root.appendingPathComponent("other.epub"))
        try other.write(to: second.file, options: .atomic)
        let right = try VolumeSnapshot.open(second)
        var otherRecord = ReadingRecord()
        otherRecord.paragraphCount = right.paragraphs.count
        right.capture(0, key: second.key, quote: "西红柿又称番茄。", terms: [], into: &otherRecord)
        func evidence(_ src: CollectionPassages.Source, _ saved: ReadingRecord) -> CitationReview.Book? {
            guard let book = try? VolumeSnapshot.open(src) else { return nil }
            let snap = ReadCitationProbe.Snapshot(key: src.key, revision: src.revision,
                                                  title: src.file.lastPathComponent, paragraphs: book.paragraphs)
            return ReadCitationProbe.eligible(saved, storedKey: src.key, current: snap)
        }
        guard let rhs = evidence(second, otherRecord) else { throw ImportedBook.Failure.invalid }
        func count(_ src: CollectionPassages.Source) -> Int {
            var books = [second.key: rhs]
            books[src.key] = evidence(src, record)
            return CitationReview.proposals(books).count
        }
        try check(count(source) == 1 && original.count == replacement.count)
        try replacement.write(to: file, options: .atomic)
        try check(count(source) == 0)
        let changed = CollectionPassages.Source(digest: digest(replacement), file: file)
        let updated = try VolumeSnapshot.open(changed)
        try check(updated.paragraphs == [quote, "冬日菜园。"] && count(changed) == 0)
        try original.write(to: file, options: .atomic)
        try check(count(source) == 1)
        try "F04 EPUB PASS seed=\(previous) verify=\(pid) disk=1 proposals=1/0/0/1"
            .write(to: root.appendingPathComponent("f04-verify.txt"), atomically: true, encoding: .utf8)
        return volume
    }
}
