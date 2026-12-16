import Foundation

/// Index complete sentences against the edition, independent of the current
/// line breaks. A sentence is eligible only if its entire range was displayed.
struct ChapterEvidence: Identifiable {
    let id = UUID()
    struct Entry {
        let location: PassageLocation
        let first: Int
        let last: Int
        var label: String {
            first == last ? "第 \(first + 1) 页" : "第 \(first + 1)–\(last + 1) 页"
        }
    }

    let entries: [Entry]
    let source: ReadingSource
    let graph: KnowledgeMap

    init(key: String, title: String, text: String, subjects: [String],
         pages: [NSRange], shown: IndexSet) {
        var items: [Entry] = []
        var start = text.startIndex
        func collect(_ end: String.Index) {
            defer { start = end }
            let piece = text[start..<end]
            guard let from = piece.firstIndex(where: { !$0.isWhitespace }),
                  let through = piece.lastIndex(where: { !$0.isWhitespace }) else { return }
            let quote = String(text[from...through])
            guard subjects.contains(where: { quote.contains($0) }) else { return }
            let range = NSRange(from..<text.index(after: through), in: text)
            guard shown.contains(integersIn: range.location..<NSMaxRange(range)),
                  let a = pages.firstIndex(where: { NSLocationInRange(range.location, $0) }),
                  let b = pages.firstIndex(where: { NSLocationInRange(NSMaxRange(range) - 1, $0) }),
                  let location = PassageLocation(edition: key, chapter: "sea", revision: "1",
                                                 text: text, selection: range) else { return }
            items.append(Entry(location: location, first: a, last: b))
        }
        for i in text.indices where "。？！!?\n".contains(text[i]) { collect(text.index(after: i)) }
        collect(text.endIndex)
        entries = items
        var record = ReadingRecord()
        for i in items.indices { record.visit(ReadingWindow(count: items.count, spread: false, anchor: i)) }
        // The map's ordinal is local to this presentation. Never persist it
        // as a page number or resolve an ambiguous quote by its first match.
        let excerpt = LibraryText(subjects: subjects, pages: items.map { $0.location.quote })
        let reading = ReadingSource(key: key, title: title, text: excerpt, record: record)
        source = reading
        graph = KnowledgeMap([reading])
    }

    func location(for destination: ReadingDestination) -> PassageLocation? {
        let i = destination.address.page
        guard destination.address.book == source.key, entries.indices.contains(i),
              entries[i].location.quote == destination.quote else { return nil }
        return entries[i].location
    }
}
