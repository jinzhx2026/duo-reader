import Foundation

// Isolated glossary experiment. No graph edits or model inference.
// Accept only complete, affirmative glossary entries in the controlled format.
struct CitationReview {
    struct Book {
        let title: String
        let revision: String
        let paragraphs: [String]
    }
    struct Evidence: Codable, Hashable {
        let key, title, revision, sentence: String
        let paragraph: Int // zero-based, same convention as PassageIndex
    }
    enum Relation: String, Codable { case distinguish, alias, translation }
    struct Suggestion: Codable, Hashable {
        let relation: Relation
        let left, right: Evidence
    }

    static func proposals(_ books: [String: Book]) -> Set<Suggestion> {
        let glossary: [(String, String, Relation)] = [
            ("苹果是一种水果。", "苹果是一家科技公司。", .distinguish),
            ("番茄又称西红柿。", "西红柿又称番茄。", .alias),
            ("光合作用的英文是 photosynthesis。", "Photosynthesis means 光合作用。", .translation)
        ]
        var citations = [String: [Evidence]]()
        let accepted = Set(glossary.flatMap { [$0.0, $0.1] })
        for (key, book) in books where !key.isEmpty && !book.revision.isEmpty && !book.title.isEmpty {
            for (i, line) in book.paragraphs.enumerated() where accepted.contains(line) {
                citations[line, default: []].append(Evidence(key: key, title: book.title,
                    revision: book.revision, sentence: line, paragraph: i))
            }
        }
        var result = Set<Suggestion>()
        for (a, b, kind) in glossary {
            for left in citations[a] ?? [] {
                for right in citations[b] ?? [] where left.key != right.key {
                    result.insert(Suggestion(relation: kind, left: left, right: right))
                }
            }
        }
        return result
    }

    let file: URL
    func confirmed(in books: [String: Book]) throws -> Set<Suggestion> {
        guard FileManager.default.fileExists(atPath: file.path) else { return [] }
        return try JSONDecoder().decode(Set<Suggestion>.self, from: Data(contentsOf: file))
            .intersection(Self.proposals(books))
    }

    enum Failure: Error { case stale }
    // Explicit, single-writer decisions only. Revocation removes just this pair.
    func set(_ suggestion: Suggestion, confirmed value: Bool, in books: [String: Book]) throws {
        guard Self.proposals(books).contains(suggestion) else { throw Failure.stale }
        var decisions = try confirmed(in: books)
        if value { decisions.insert(suggestion) } else { decisions.remove(suggestion) }
        try JSONEncoder().encode(decisions).write(to: file, options: .atomic)
    }
}
