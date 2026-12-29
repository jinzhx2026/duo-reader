import Foundation

// Standalone host fixture runner: source-backed legacy examples and synthetic
// exact JSON controls. This file is not an app entry point or a product test.
@main
struct StrictReadingRecordJSONFixtures {
    private struct Fixture: Decodable {
        let name: String
        let raw: String?
        let bytes: [UInt8]?
        let expected: String
        let quoteUTF8: [UInt8]?
    }

    static func main() throws {
        precondition(CommandLine.arguments.count == 2, "pass the exact fixtures.json path")
        let fixtures = try JSONDecoder().decode([Fixture].self,
            from: Data(contentsOf: URL(fileURLWithPath: CommandLine.arguments[1])))
        for fixture in fixtures {
            precondition((fixture.raw == nil) != (fixture.bytes == nil), fixture.name)
            let data: Data
            if let raw = fixture.raw {
                data = Data(raw.utf8)
            } else {
                data = Data(fixture.bytes!)
            }
            do {
                let record = try StrictReadingRecordJSON.readingRecord(from: data)
                precondition(fixture.expected == "accept", "unexpected admission: \(fixture.name)")
                if let bytes = fixture.quoteUTF8 {
                    precondition(record.notes[0]?.quote.utf8.elementsEqual(bytes) == true, fixture.name)
                }
                if fixture.name == "repository-oldest" {
                    precondition(record.page == 4 && record.bookmarks == [4] &&
                                 record.notes.isEmpty && record.seen.isEmpty)
                }
                if fixture.name == "repository-legacy-note-extract" {
                    precondition(record.page == 1 && record.bookmarks == [0])
                    precondition(record.notes[1]?.text == "旧笔记")
                    precondition(record.notes[1]?.quote == "番茄又称西红柿。")
                    precondition(record.notes[1]?.subject == nil &&
                                 record.notes[1]?.capturedRevision == nil &&
                                 record.extracts?.first?.capturedRevision == nil &&
                                 record.extracts?.first?.dwellRevision == nil)
                }
                if fixture.name == "ordered-non-set-array-duplicates-preserved" {
                    precondition(record.extracts?.first?.terms == ["水", "河", "水"])
                }
            } catch let failure as StrictReadingRecordJSON.Failure {
                precondition(fixture.expected == "reject" ||
                             fixture.expected == String(describing: failure),
                             "\(fixture.name): \(failure), expected \(fixture.expected)")
            } catch {
                preconditionFailure("unexpected error \(fixture.name): \(error)")
            }
        }

        // Exercise actual current synthesized Codable, including nonempty
        // optional data and ordered fields, without touching UserDefaults.
        var current = ReadingRecord(page: 2)
        current.paragraphCount = 3
        current.continuous = true
        current.flowPoints = 20
        current.bookmarks = [0, 2]
        current.visit(ReadingWindow(count: 3, spread: false, anchor: 2))
        let quote = "灯塔 e\u{0301} 河流"
        current.remember(1, text: quote, terms: ["灯塔", "河流"],
                         verifiedRevision: "fixture-revision", afterDwell: true)
        current.annotate(1, ReadingAnnotation(text: "个人笔记", important: true,
                                              quote: quote, subject: "灯塔"),
                         verifiedRevision: "fixture-revision")
        guard let mark = PassageLocation(edition: "synthetic", chapter: "continuous",
                                        revision: "1", text: "河流与灯塔",
                                        selection: NSRange(location: 0, length: 2)) else {
            preconditionFailure("construct passage fixture")
        }
        current.addPassage(mark)
        current.flowPosition = try JSONEncoder().encode(mark)
        let encoded = try JSONEncoder().encode(current)
        let decoded = try StrictReadingRecordJSON.readingRecord(from: encoded)
        precondition(decoded == current &&
                     decoded.notes[1]?.quote.utf8.elementsEqual(quote.utf8) == true &&
                     decoded.extracts?.first?.text.utf8.elementsEqual(quote.utf8) == true &&
                     decoded.notes[1]?.capturedRevision == "fixture-revision" &&
                     decoded.extracts?.first?.dwellRevision == "fixture-revision")
        print("\(fixtures.count) exact JSON fixtures + 1 current Codable round-trip passed")
    }
}
