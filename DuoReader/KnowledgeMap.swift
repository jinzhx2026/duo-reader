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
    var paragraphIDs: [Int]? = nil

    static func imported(key: String, title: String, record: ReadingRecord, vocabulary: [String]) -> Self? {
        var contents = [Int: String]()
        var words = Set(vocabulary)
        for extract in record.extracts ?? [] {
            contents[extract.index] = extract.text
            words.formUnion(extract.terms)
        }
        for (id,note) in record.notes where !note.quote.isEmpty {
            contents[id] = note.quote
            if let subject = note.subject { words.insert(subject) }
            words.formUnion(note.evidenceTerms ?? [])
        }
        let ids = contents.keys.sorted()
        guard !ids.isEmpty else { return nil }
        let text = LibraryText(subjects: words.sorted(), pages: ids.compactMap { contents[$0] })
        return Self(key: key, title: title, text: text, record: record, paragraphIDs: ids)
    }
}

struct KnowledgeMap {
    struct Passage: Identifiable {
        let address: PageAddress
        let book: String
        let heading: String
        let lines: [String]
        let subjects: [String]
        let bookmarked: Bool
        let annotation: ReadingAnnotation?
        var important: Bool { annotation?.important == true }
        var note: String { annotation?.text ?? "" }

        var original: String {
            if let annotation, lines.contains(annotation.quote) { return annotation.quote }
            return lines.first ?? heading
        }

        func priority(for term: String) -> Int {
            if let annotation, annotation.subject == term { return priority }
            return bookmarked ? 1 : 0
        }
        var priority: Int { important ? 3 : (!note.isEmpty ? 2 : (bookmarked ? 1 : 0)) }
        var id: String { address.id }

        func quote(for term: String) -> String {
            if annotation?.subject == term && original.contains(term) { return original }
            let matches = lines.filter { $0.contains(term) }
            return matches.first(where: { $0.count >= 12 }) ?? matches.first ?? heading
        }
    }
    struct Topic: Identifiable {
        let name: String
        let sources: [Passage]
        var id: String { name }
        var priority: Int { sources.map { $0.priority(for: name) }.max() ?? 0 }
        var bookCount: Int { Set(sources.map { $0.address.book }).count }
        var crossesBooks: Bool { bookCount > 1 }
        func comparison(to i: Int) -> Int {
            guard sources.indices.contains(i) else { return 0 }
            return sources.firstIndex { $0.address.book != sources[i].address.book }
                ?? ((i + 1) % sources.count)
        }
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
        passages.filter { !$0.note.isEmpty || $0.important }.sorted { $0.priority > $1.priority }
    }
    let index: [Topic]
    private(set) var topics: [Topic]
    private(set) var links: [Link]

    // Keep one index of evidence. Selecting a subject reveals its local
    // neighbourhood without re-reading documents or inventing relationships.
    mutating func focus(on name: String?) {
        guard let name, let root = index.first(where: { $0.name == name }) else {
            topics = Array(index.prefix(7))
            links = Self.edges(among: topics)
            return
        }
        let neighbours = Set(root.sources.flatMap(\.subjects)).subtracting([name])
        let adjacent = index.lazy.filter { neighbours.contains($0.name) }.prefix(6)
        topics = [root] + Array(adjacent)
        links = Self.edges(among: topics)
    }

    let takeaways: [Takeaway]

    init(_ books: [ReadingSource], includeUnseen: Bool = false) {
        var documents = [Passage]()
        for book in books {
            let record = book.record
            for (offset, text) in book.text.pages.enumerated() {
                let page = book.paragraphIDs?[offset] ?? offset
                guard book.paragraphIDs != nil || includeUnseen || record.seen.contains(page) ||
                        record.bookmarks.contains(page) || record.notes[page] != nil else { continue }
                let parts = book.paragraphIDs != nil ? [text] : text.components(separatedBy: "\n\n")
                let heading = parts.count > 1 ? parts[0] : ""
                let body = parts.count > 1 ? parts.dropFirst().joined(separator: "\n") : text
                let lines = Self.sentences(body)
                let terms = book.text.subjects.filter { body.contains($0) }
                documents.append(Passage(address: PageAddress(book: book.key, page: page),
                                         book: book.title, heading: heading, lines: lines,
                                         subjects: terms, bookmarked: record.bookmarks.contains(page),
                                         annotation: record.notes[page]))
            }
        }
        passages = documents
        var hitsByTerm = [String: [Passage]]()
        for document in documents {
            for word in document.subjects { hitsByTerm[word, default: []].append(document) }
        }
        let ranking = Self.rank(documents)
        let ranked = ranking.keys.sorted { a, b in
            ranking[a]! == ranking[b]! ? a < b : ranking[a]! > ranking[b]!
        }.map { name in
            let hits = (hitsByTerm[name] ?? []).sorted {
                $0.priority(for: name) > $1.priority(for: name)
            }
            return Topic(name: name, sources: hits)
        }
        // A multi-book atlas surfaces common subjects before isolated clusters.
        let candidates = ranked.filter(\.crossesBooks) + ranked.filter { !$0.crossesBooks }
        index = candidates.sorted { $0.priority > $1.priority }
        topics = Array(index.prefix(7))
        links = Self.edges(among: topics)
        takeaways = Self.extract(documents, scores: ranking)
    }

    private static func edges(among visible: [Topic]) -> [Link] {
        var edges = [Link]()
        for a in visible.indices {
            for b in visible.indices where a < b {
                let common = visible[a].sources.filter { $0.subjects.contains(visible[b].name) }
                if !common.isEmpty { edges.append(Link(a: a, b: b, sources: common)) }
            }
        }
        return edges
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
            for a in page.subjects {
                let weight = [1.0, 1.25, 1.8, 2.6][page.priority(for: a)]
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
            var unlinked = 0.0
            for a in names {
                let out = matrix[a] ?? [:]
                let mass = 0.85 * (scores[a] ?? 0)
                let degree = out.values.reduce(0,+)
                if degree == 0 { unlinked += mass; continue }
                for (b, weight) in out {
                    next[b, default: 0] += mass * weight / degree
                }
            }
            for b in names { next[b, default: 0] += unlinked * (seed[b] ?? 0) }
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
                    let marked = page.annotation?.quote == quote
                    let personal: Double = marked ? (page.important ? 0.66 : 0.26) : (page.bookmarked ? 0.08 : 0)
                    let definition: Double = ["单位", "表示", "称为", "叫作", "是指", "通常", "一般", "因为", "相当于", "连接", "不是", "能够"]
                        .contains(where: { quote.contains($0) }) ? 0.18 : 0
                    let value = (salience + personal + definition + 0.01) * (quote.count < 10 ? 0.4 : 1)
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
