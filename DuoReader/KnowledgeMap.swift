import Foundation

/// A citation is scoped to an edition, never to the position of a book on screen.
struct PageAddress: Hashable, Identifiable {
    let book: String
    let page: Int
    var id: String { "\(book)#\(page)" }
}

struct ReadingSource {
    let key: String
    let title: String
    let text: LibraryText
    var record: ReadingRecord
}

struct KnowledgeMap {
    struct Passage: Identifiable {
        let address: PageAddress
        let book: String
        let heading: String
        let lines: [String]
        let subjects: [String]
        let bookmarked: Bool
        let important: Bool
        let note: String
        var priority: Int { important ? 3 : (!note.isEmpty ? 2 : (bookmarked ? 1 : 0)) }
        var id: String { address.id }

        func quote(for term: String) -> String {
            let matches = lines.filter { $0.contains(term) }
            return matches.first(where: { $0.count >= 12 }) ?? matches.first ?? heading
        }
    }
    struct Topic: Identifiable {
        let name: String
        let sources: [Passage]
        var id: String { name }
        var priority: Int { sources.map(\.priority).max() ?? 0 }
        var crossesBooks: Bool { Set(sources.map { $0.address.book }).count > 1 }
    }
    struct Link: Identifiable {
        let a: Int
        let b: Int
        let sources: [Passage]
        var id: Int { a * 10 + b }
    }
    struct Takeaway: Identifiable {
        let source: Passage
        let quote: String
        var id: String { source.id }
    }

    let passages: [Passage]
    var notes: [Passage] {
        passages.filter { !$0.note.isEmpty }.sorted { $0.priority > $1.priority }
    }
    let topics: [Topic]
    let links: [Link]
    let takeaways: [Takeaway]

    init(_ books: [ReadingSource], includeUnseen: Bool = false) {
        var documents = [Passage]()
        for book in books {
            let record = book.record
            for (page, text) in book.text.pages.enumerated() {
                guard includeUnseen || record.seen.contains(page) ||
                        record.bookmarks.contains(page) || record.notes[page] != nil else { continue }
                let parts = text.components(separatedBy: "\n\n")
                let heading = parts.count > 1 ? parts[0] : ""
                let body = parts.count > 1 ? parts.dropFirst().joined(separator: "\n") : text
                let lines = Self.sentences(body)
                let terms = book.text.subjects.filter { body.contains($0) }
                documents.append(Passage(address: PageAddress(book: book.key, page: page),
                                         book: book.title, heading: heading, lines: lines,
                                         subjects: terms, bookmarked: record.bookmarks.contains(page),
                                         important: record.importantNotes.contains(page),
                                         note: record.notes[page] ?? ""))
            }
        }
        passages = documents
        let ranking = Self.rank(documents)
        let ranked = ranking.keys.sorted { a, b in
            ranking[a]! == ranking[b]! ? a < b : ranking[a]! > ranking[b]!
        }.map { name in
            Topic(name: name, sources: documents.filter { $0.subjects.contains(name) }.sorted { $0.priority > $1.priority })
        }
        // A multi-book atlas surfaces common subjects before isolated clusters.
        let candidates = ranked.filter(\.crossesBooks) + ranked.filter { !$0.crossesBooks }
        let visible = Array(candidates.sorted { $0.priority > $1.priority }.prefix(7))
        topics = visible
        var edges = [Link]()
        for a in visible.indices {
            for b in visible.indices where a < b {
                let common = visible[a].sources.filter { $0.subjects.contains(visible[b].name) }
                if !common.isEmpty { edges.append(Link(a: a, b: b, sources: common)) }
            }
        }
        links = edges
        takeaways = Self.extract(documents, scores: ranking)
    }

    /// Respect Chinese sentence endings and keep quotations literal.
    private static func sentences(_ text: String) -> [String] {
        var lines = [String]()
        var start = text.startIndex
        for i in text.indices where "。！？!?\n".contains(text[i]) {
            let value = text[start...i].trimmingCharacters(in: .whitespacesAndNewlines)
            if !value.isEmpty { lines.append(value) }
            start = text.index(after: i)
        }
        let tail = text[start...].trimmingCharacters(in: .whitespacesAndNewlines)
        if !tail.isEmpty { lines.append(tail) }
        return lines
    }

    /// Weighted co-occurrence graph. Only literal matches on the same page
    /// form edges. A connected pair implies shared context, never causality.
    private static func rank(_ pages: [Passage]) -> [String: Double] {
        let names = Set(pages.flatMap(\.subjects)).sorted()
        guard !names.isEmpty else { return [:] }
        var matrix = [String: [String: Double]]()
        var prior = [String: Double]()
        for page in pages {
            let weight = [1.0, 1.25, 1.8, 2.6][page.priority]
            for a in page.subjects {
                prior[a, default: 0] += weight
                for b in page.subjects where a != b {
                    matrix[a, default: [:]][b, default: 0] += weight
                }
            }
        }
        let total = names.reduce(0.0) { $0 + (prior[$1] ?? 0) }
        let seed = prior.mapValues { $0 / total }
        var scores = seed
        for _ in 0..<16 {
            var next = seed.mapValues { $0 * 0.15 }
            for a in names {
                let out = matrix[a] ?? [:]
                let mass = 0.85 * (scores[a] ?? 0)
                let degree = names.reduce(0.0) { $0 + (out[$1] ?? 0) }
                for b in names {
                    let share = degree > 0 ? (out[b] ?? 0) / degree : (seed[b] ?? 0)
                    next[b, default: 0] += mass * share
                }
            }
            scores = next
        }
        return scores
    }

    // Extract one sentence per source, rewarding new subjects, then put
    // excerpts back in reading order. No text leaves the device.
    private static func extract(_ pages: [Passage], scores: [String: Double]) -> [Takeaway] {
        var covered = Set<String>()
        var chosen = [Takeaway]()
        for _ in 0..<min(5, pages.count) {
            var best: (Takeaway, Double, [String])?
            for page in pages where !chosen.contains(where: { $0.id == page.id }) {
                for quote in page.lines where !chosen.contains(where: { $0.quote == quote }) {
                    let terms = page.subjects.filter { quote.contains($0) }
                    let salience = terms.reduce(0.0) {
                        $0 + (scores[$1] ?? 0) * (covered.contains($1) ? 0.26 : 1)
                    }
                    let personal: Double = page.bookmarked || !page.note.isEmpty ? 0.12 : 0
                    let value = (salience + personal + 0.01) * (quote.count < 10 ? 0.4 : 1)
                    if value > (best?.1 ?? -1) {
                        best = (Takeaway(source: page, quote: quote), value, terms)
                    }
                }
            }
            guard let best else { break }
            chosen.append(best.0)
            covered.formUnion(best.2)
        }
        return pages.compactMap { page in chosen.first(where: { $0.id == page.id }) }
    }
}
