import Foundation

/// Sample books currently have fixed page breaks. Keep the selected page and
/// bookmarks separate from the first page of a spread.
struct ReadingRecord: Codable, Equatable {
    var page = 0
    var bookmarks: Set<Int> = []

    mutating func toggleBookmark() {
        if !bookmarks.insert(page).inserted { bookmarks.remove(page) }
    }

    static func load(key: String, count: Int, store: UserDefaults) -> Self {
        guard let data = store.data(forKey: key),
              var record = try? JSONDecoder().decode(Self.self, from: data)
        else { return Self() }
        record.page = min(max(0, record.page), max(0, count - 1))
        record.bookmarks = record.bookmarks.filter { $0 >= 0 && $0 < count }
        return record
    }

    func save(key: String, store: UserDefaults) {
        if let data = try? JSONEncoder().encode(self) { store.set(data, forKey: key) }
    }
}
