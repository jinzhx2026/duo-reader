import Foundation

/// Keep the reader’s own words separate from the exact source sentence.
/// The subject is the selected star, not every term elsewhere on the page.
struct ReadingAnnotation: Codable, Equatable {
    var text: String
    let important: Bool
    let quote: String
    let subject: String?
}

/// Sample books currently have fixed page breaks. Keep the selected page and
/// bookmarks separate from the first page of a spread.
struct ReadingRecord: Codable, Equatable {
    var page = 0
    var bookmarks: Set<Int> = []

    private var visited: Set<Int>?
    private var annotations: [Int: ReadingAnnotation]?
    var seen: Set<Int> { visited ?? [] }
    var importantNotes: Set<Int> { Set(notes.compactMap { $0.value.important ? $0.key : nil }) }
    var notes: [Int: ReadingAnnotation] { annotations ?? [:] }

    enum ShelfMark: Int { case unopened, visited, annotated, starred }

    struct ShelfBookmark: Equatable {
        let mark: ShelfMark
        // Fraction of usable travel from the centre towards the front (+X).
        let position: Float
        static let unopened = ShelfBookmark(mark: .unopened, position: 0)
    }

    func shelfBookmark(count: Int) -> ShelfBookmark {
        let mark = shelfMark
        guard count > 0, mark != .unopened else { return .unopened }
        let index = min(max(0, page), count - 1)
        let fraction = count == 1 ? 0.5 : Float(index) / Float(count - 1)
        return ShelfBookmark(mark: mark, position: 1 - 2 * fraction)
    }

    var shelfMark: ShelfMark {
        if !importantNotes.isEmpty { return .starred }
        if !notes.isEmpty { return .annotated }
        if !seen.isEmpty || !bookmarks.isEmpty { return .visited }
        return .unopened
    }

    init(page: Int = 0) { self.page = page }

    mutating func visit(_ window: ReadingWindow) {
        var pages = seen
        for p in window.base..<(window.base + window.step) where p < window.count { pages.insert(p) }
        if pages != seen { visited = pages }
    }

    mutating func annotate(_ page: Int, _ annotation: ReadingAnnotation) {
        var values = notes
        var value = annotation
        value.text = String(annotation.text.trimmingCharacters(in: .whitespacesAndNewlines).prefix(800))
        values[page] = value.text.isEmpty ? nil : value
        annotations = values.isEmpty ? nil : values
    }

    mutating func toggleBookmark() {
        if !bookmarks.insert(page).inserted { bookmarks.remove(page) }
    }

    static func load(key: String, count: Int, store: UserDefaults) -> Self {
        guard let data = store.data(forKey: key),
              var record = try? JSONDecoder().decode(Self.self, from: data)
        else { return Self() }
        record.page = min(max(0, record.page), max(0, count - 1))
        record.bookmarks = record.bookmarks.filter { $0 >= 0 && $0 < count }
        record.visited = record.visited?.filter { $0 >= 0 && $0 < count }
        record.annotations = record.annotations?.filter { $0.key >= 0 && $0.key < count }
        return record
    }

    func save(key: String, store: UserDefaults) {
        if let data = try? JSONEncoder().encode(self) { store.set(data, forKey: key) }
    }
}
