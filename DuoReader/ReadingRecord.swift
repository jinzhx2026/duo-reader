import Foundation

/// Sample books currently have fixed page breaks. Keep the selected page and
/// bookmarks separate from the first page of a spread.
struct ReadingRecord: Codable, Equatable {
    var page = 0
    var bookmarks: Set<Int> = []

    private var visited: Set<Int>?
    private var reflections: [Int: String]?
    var seen: Set<Int> { visited ?? [] }
    var notes: [Int: String] { reflections ?? [:] }

    init(page: Int = 0) { self.page = page }

    mutating func visit(_ window: ReadingWindow) {
        var pages = seen
        for p in window.base..<(window.base + window.step) where p < window.count { pages.insert(p) }
        if pages != seen { visited = pages }
    }

    mutating func annotate(_ page: Int, text: String) {
        var values = notes
        let clean = text.trimmingCharacters(in: .whitespacesAndNewlines)
        values[page] = clean.isEmpty ? nil : String(clean.prefix(800))
        reflections = values.isEmpty ? nil : values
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
        record.reflections = record.reflections?.filter { $0.key >= 0 && $0.key < count }
        return record
    }

    func save(key: String, store: UserDefaults) {
        if let data = try? JSONEncoder().encode(self) { store.set(data, forKey: key) }
    }
}
