import Foundation
import CryptoKit

/// Uses the exact extracted product VolumeSnapshot and Source declaration,
/// actual ImportedBook/EPUB parser, and local synthetic files only.
@main struct ChapterSnapshotChecks {
    static func digest(_ bytes: Data) -> String {
        SHA256.hash(data: bytes).map { String(format: "%02x", $0) }.joined()
    }
    static func mustThrow(_ body: () throws -> Void) {
        do { try body(); preconditionFailure("unexpected accepted source") } catch { }
    }

    static func main() throws {
        precondition(CommandLine.arguments.count == 2)
        let input = URL(fileURLWithPath: CommandLine.arguments[1], isDirectory: true)
        let temp = FileManager.default.temporaryDirectory.appendingPathComponent("chapter-snapshot-" + UUID().uuidString)
        try FileManager.default.createDirectory(at: temp, withIntermediateDirectories: false)
        defer { try? FileManager.default.removeItem(at: temp) }
        let file = temp.appendingPathComponent("valid.epub")
        let bytes = try Data(contentsOf: input.appendingPathComponent("valid.epub"))
        try bytes.write(to: file, options: .atomic)
        let hash = digest(bytes)
        let source = CollectionPassages.Source(digest: hash, file: file)
        let snapshot = try VolumeSnapshot.open(source)
        let expected = ["封面说明。", "第一章", "灯塔。 潮汐。", String(repeating: "甲", count: 350),
                        String(repeating: "甲", count: 10) + "。", "第二章", "海风。"]
        precondition(snapshot.paragraphs == expected)
        func at(_ index: Int) -> ChapterSnapshotProvenance.Availability {
            snapshot.chapterAvailability(at: index, key: source.key, currentURL: file)
        }
        precondition(at(0) == .noVerifiedChapter && at(-1) == .noVerifiedChapter && at(7) == .noVerifiedChapter)
        guard case .needsVerifiedDisplay(let a) = at(1),
              case .needsVerifiedDisplay(let b) = at(5) else { preconditionFailure("missing metadata") }
        precondition(a.paragraphs == 1..<5 && b.paragraphs == 5..<7)
        precondition(a.pathUTF8 == Data("OPS/text/a.xhtml".utf8) && a.spineIDUTF8 == Data("a".utf8))
        precondition(b.pathUTF8 == Data("OPS/text/b.xhtml".utf8) && b.spineIDUTF8 == Data("b".utf8))
        precondition(a.label == "第一章" && b.label == "第二章")
        precondition(a.sourceDigest == hash && b.sourceDigest == hash)
        precondition(a.sourceRevision == source.revision && a.mappingVersion == "epub-chapter-provenance-v2")
        for i in 1..<5 { precondition(at(i) == .needsVerifiedDisplay(a)) }
        for i in 5..<7 { precondition(at(i) == .needsVerifiedDisplay(b)) }
        precondition(snapshot.chapterAvailability(at: 1, key: "owned." + String(repeating: "a", count: 64),
                    currentURL: file) == .sourceUnavailable)
        precondition(snapshot.chapterAvailability(at: 1, key: source.key,
                    currentURL: temp.appendingPathComponent("other.epub")) == .sourceUnavailable)
        mustThrow { _ = try VolumeSnapshot.open(.init(digest: String(repeating: "0", count: 64), file: file)) }

        // Equal-length replacement at the real local path: ownership and
        // path spelling still match, only digest recheck rejects it.
        var changed = bytes
        changed[changed.startIndex] ^= 1
        precondition(changed.count == bytes.count)
        try changed.write(to: file, options: .atomic)
        precondition(at(1) == .sourceUnavailable)
        try bytes.write(to: file, options: .atomic)
        precondition(at(1) == .needsVerifiedDisplay(a))

        for name in ["no-nav", "fragment", "duplicate-link", "not-chapter", "duplicate-spine"] {
            let candidate = temp.appendingPathComponent(name + ".epub")
            let original = try Data(contentsOf: input.appendingPathComponent(name + ".epub"))
            try original.write(to: candidate)
            let other = CollectionPassages.Source(digest: digest(original), file: candidate)
            let parsed = try VolumeSnapshot.open(other)
            precondition(!parsed.paragraphs.isEmpty)
            precondition(parsed.chapterAvailability(at: 1, key: other.key, currentURL: candidate) == .noVerifiedChapter, name)
        }
        let plain = temp.appendingPathComponent("plain.txt")
        let plainBytes = Data("第一章\n灯塔。".utf8)
        try plainBytes.write(to: plain)
        let plainSource = CollectionPassages.Source(digest: digest(plainBytes), file: plain)
        let text = try VolumeSnapshot.open(plainSource)
        precondition(text.paragraphs == ["第一章", "灯塔。"])
        precondition(text.chapterAvailability(at: 1, key: plainSource.key, currentURL: plain) == .noVerifiedChapter)
        let pdf = temp.appendingPathComponent("not-snapshot.pdf")
        try plainBytes.write(to: pdf)
        mustThrow { _ = try VolumeSnapshot.open(.init(digest: digest(plainBytes), file: pdf)) }

        // Independent exact binder defense against malformed sidecar input.
        let first = EPUBChapterProvenance.Chapter(path: "a.xhtml", spineID: "a", label: "甲", paragraphs: 1..<3)
        let second = EPUBChapterProvenance.Chapter(path: "b.xhtml", spineID: "b", label: "乙", paragraphs: 4..<6)
        func bind(_ values: [EPUBChapterProvenance.Chapter], _ verified: String? = nil,
                  _ expectedHash: String? = nil, _ revision: String? = nil) -> ChapterSnapshotProvenance? {
            ChapterSnapshotProvenance.bind(.init(chapters: values), verifiedDigest: verified ?? hash,
                expectedDigest: expectedHash ?? hash, sourceRevision: revision ?? source.revision, paragraphCount: 6)
        }
        precondition(bind([first, second])?.availability(at: 3, currentSourceMatches: true) == .noVerifiedChapter)
        precondition(bind([first, second])?.availability(at: 1, currentSourceMatches: false) == .sourceUnavailable)
        precondition(bind([first, first]) == nil && bind([second, first]) == nil)
        let overlaps = EPUBChapterProvenance.Chapter(path: "c.xhtml", spineID: "c", label: "丙", paragraphs: 2..<4)
        let repeatedSpan = EPUBChapterProvenance.Chapter(path: "d.xhtml", spineID: "d", label: "丁", paragraphs: 1..<3)
        let invalidRange = EPUBChapterProvenance.Chapter(path: "e.xhtml", spineID: "e", label: "戊", paragraphs: 4..<7)
        let emptyRange = EPUBChapterProvenance.Chapter(path: "f.xhtml", spineID: "f", label: "己", paragraphs: 4..<4)
        precondition(bind([first, overlaps]) == nil && bind([first, repeatedSpan]) == nil)
        precondition(bind([first, invalidRange]) == nil && bind([first, emptyRange]) == nil)
        let nfc = EPUBChapterProvenance.Chapter(path: "café.xhtml", spineID: "x", label: "甲", paragraphs: 0..<1)
        let nfd = EPUBChapterProvenance.Chapter(path: "cafe\u{301}.xhtml", spineID: "y", label: "乙", paragraphs: 1..<2)
        precondition(nfc.path == nfd.path && !nfc.path.utf8.elementsEqual(nfd.path.utf8))
        precondition(bind([nfc, nfd]) == nil)
        precondition(bind([first], String(repeating: "0", count: 64)) == nil)
        precondition(bind([first], hash, hash, "import-2:" + hash) == nil)
        precondition(bind([first], hash.uppercased(), hash.uppercased(), "import-1:" + hash.uppercased()) == nil)
        precondition(ChapterSnapshotProvenance.bind(nil, verifiedDigest: hash,
                    expectedDigest: hash, sourceRevision: source.revision, paragraphCount: 7) == nil)

        // No mutation path: the query has no record argument and does not
        // persist. Keep an actual in-memory record byte-identical across calls.
        var record = ReadingRecord(); record.paragraphCount = snapshot.paragraphs.count
        record.page = 2; let encoder = JSONEncoder(); encoder.outputFormatting = .sortedKeys
        let before = try encoder.encode(record)
        _ = at(1); _ = at(4); _ = at(6)
        let after = try encoder.encode(record)
        precondition(before == after)
        print("E06_CHAPTER_SNAPSHOT_PROVENANCE_HOST_OK")
    }
}
