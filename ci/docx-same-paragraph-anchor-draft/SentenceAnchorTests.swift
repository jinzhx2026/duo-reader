import Foundation
@main struct SentenceAnchorTests {
    struct Fixture: Decodable { let rows: [String]; let a, b: [Int]; let archiveDigest, revision: String }
    static func main() throws {
        let fixture = try JSONDecoder().decode(Fixture.self, from: Data(contentsOf: URL(fileURLWithPath: "fixture.json")))
        let book = "owned." + fixture.archiveDigest
        let row = 1
        func rec(_ range: [Int], point: Int, version: UInt8 = 1) -> SentenceAnchor.Record {
            .init(version: version, ownedKey: book, semanticRevision: fixture.revision, row: row,
                  start: range[0], end: range[1], point: point)
        }
        func plan(_ record: SentenceAnchor.Record?, _ part: [Int], citation: Int? = nil, exact: Bool = true, revision: String? = nil, key: String? = nil) -> SentenceAnchor.Plan {
            SentenceAnchor.plan(rows: fixture.rows, originalPart: (row, part[0], part[1]),
                                ownedKey: key ?? book, semanticRevision: revision ?? fixture.revision,
                                legacy: 1, citation: citation, exactMappingVerified: exact, record: record)
        }
        let a = rec(fixture.a, point: 0)
        let b = rec(fixture.b, point: 144)
        precondition(plan(a, fixture.a) == .exact(a))
        precondition(plan(b, fixture.b) == .exact(b))
        precondition(plan(b, fixture.a) == .paragraph(1))
        precondition(plan(b, fixture.b, citation: 0) == .citation(0))
        precondition(plan(b, fixture.b, exact: false) == .paragraph(1))
        precondition(plan(b, fixture.b, revision: "other") == .paragraph(1))
        precondition(plan(b, fixture.b, key: "owned.other") == .paragraph(1))
        precondition(plan(rec(fixture.b, point: fixture.b[1]), fixture.b) == .paragraph(1))
        precondition(plan(rec(fixture.b, point: 144, version: 2), fixture.b) == .paragraph(1))
        precondition(plan(nil, fixture.b) == .paragraph(1))
        let source = fixture.rows[row]
        for needle in ["🧭", "e\u{301}"] {
            let span = source.range(of: needle, options: .backwards)!
            let point = source.utf8.distance(from: source.utf8.startIndex, to: span.lowerBound) + 1
            precondition(plan(rec(fixture.b, point: point), fixture.b) == .paragraph(1))
        }
        let data = try JSONEncoder().encode(b)
        precondition(SentenceAnchor.decode(data) == b)
        precondition(SentenceAnchor.decode(Data(repeating: 0, count: 4097)) == nil)
        print("14/14 Swift model and record checks PASS")
    }
}
