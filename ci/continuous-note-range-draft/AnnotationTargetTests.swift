import Foundation

/// Exercises the exact transaction called by ContinuousReader's double tap.
@main enum AnnotationTargetTests {
    static func main() {
        let edition = "synthetic.note.range"
        let pages = ["甲🌊\n乙", "e\u{301}字", "", "   ", "重复。\n重复。", "👨‍👩‍👧‍👦家"]
        let body = ContinuousText(pages)
        var record = ReadingRecord(page: 4)
        record.bookmarks = [4]
        precondition(body.resume(at: body.starts[4], edition: edition, into: &record))
        let original = record

        // Core Text may report the second UTF-16 code unit of an emoji.
        let wave = body.annotationTarget(at: 2, edition: edition, into: &record)!
        precondition(wave.page == 0 && wave.offset == 1 && wave.quote.utf8.elementsEqual("甲🌊".utf8))
        precondition(record.page == 0 && record.bookmarks == original.bookmarks && record.seen == original.seen)
        let waveMark = try! JSONDecoder().decode(PassageLocation.self, from: record.flowPosition!)
        precondition(body.locate(waveMark, edition: edition) == 1)

        // Same issue for decomposed accents and joined emoji; never normalize quote bytes.
        let accentOffset = body.starts[1]
        let accent = body.annotationTarget(at: accentOffset + 1, edition: edition, into: &record)!
        precondition(accent.page == 1 && accent.offset == accentOffset &&
                     accent.quote.utf8.elementsEqual(pages[1].utf8))
        let familyStart = body.starts[5]
        for i in 1..<11 {
            let family = body.annotationTarget(at: familyStart + i, edition: edition, into: &record)!
            precondition(family.page == 5 && family.offset == familyStart && family.quote == pages[5])
        }

        // Identical paragraph text preserves the actual tapped location rather than first match.
        let repeated = body.starts[4]
        let first = body.annotationTarget(at: repeated + 1, edition: edition, into: &record)!
        let firstMark = record.flowPosition
        let second = body.annotationTarget(at: repeated + 5, edition: edition, into: &record)!
        precondition(first.quote == second.quote && first.offset == repeated + 1 && second.offset == repeated + 5)
        precondition(firstMark != record.flowPosition)
        let secondMark = try! JSONDecoder().decode(PassageLocation.self, from: record.flowPosition!)
        precondition(body.locate(secondMark, edition: edition) == second.offset)

        // Original-source page mapping and UTF-16 anchor persist across reloading/layout.
        let suite = "annotation-target." + UUID().uuidString
        let defaults = UserDefaults(suiteName: suite)!
        defer { defaults.removePersistentDomain(forName: suite) }
        record.save(key: edition, store: defaults)
        var restored = ReadingRecord.load(key: edition, count: pages.count, store: defaults)
        precondition(restored == record)
        precondition(body.locate(try! JSONDecoder().decode(PassageLocation.self, from: restored.flowPosition!), edition: edition) == second.offset)

        // Synthetic separators, blank source rows, and invalid offsets cannot move progress.
        let before = restored
        for invalid in [-1, pages[0].utf16.count, pages[0].utf16.count + 1, body.starts[2],
                        body.starts[3] + 1, body.text.utf16.count, Int.max] {
            precondition(body.annotationTarget(at: invalid, edition: edition, into: &restored) == nil)
            precondition(restored == before)
        }

        // Long original paragraph across rendered lines is selected without truncation,
        // original page and exact insertion anchor preserved.
        let long = String(repeating:"长段🌊",count:90)
        let continuous = ContinuousText(["另一页",long+"\n尾句"])
        let offset = continuous.starts[1] + 123
        var longRecord = ReadingRecord()
        let target = continuous.annotationTarget(at: offset, edition: edition, into: &longRecord)!
        precondition(target.page == 1 && target.quote.utf8.elementsEqual(long.utf8))
        precondition(continuous.locate(try! JSONDecoder().decode(PassageLocation.self,from:longRecord.flowPosition!),edition:edition)==target.offset)
        print("Exact continuous annotation transaction passed: graphemes, duplicates, source separators, persistence and long paragraph")
    }
}
