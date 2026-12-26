import Foundation

/// One ephemeral chooser for a concrete topic group. No quote, progress,
/// annotations, model input or persistent store is part of this value.
struct AtlasTopicSourceRoute: Identifiable {
    struct Entry: Identifiable, Equatable {
        let address: PageAddress
        let bookTitle: String
        var id: PageAddress { address }
        var label: String {
            let unit = address.book.hasPrefix("owned.") ? "段" : "页"
            return "第 \(address.page + 1) \(unit)"
        }
        var accessibilityID: String { "atlas-topic-source-" + address.book + "-" + String(address.page) }
    }

    struct Book: Identifiable, Equatable {
        let key: String
        let title: String
        let label: String
        let entries: [Entry]
        var id: String { key }
    }

    let id = UUID()
    let root: String?
    let topic: String
    let selected: PageAddress
    let books: [Book]

    init?(topic: KnowledgeMap.Topic, root: String?, selected: PageAddress) {
        guard !topic.name.isEmpty, topic.sources.count > 1 else { return nil }
        var ordered: [String] = []
        var entries: [String: [Entry]] = [:]
        var titles: [String: String] = [:]
        var addresses = Set<PageAddress>()
        for source in topic.sources {
            let address = source.address
            guard !address.book.isEmpty, address.page >= 0, address.page < Int.max,
                  !source.book.isEmpty, addresses.insert(address).inserted else { return nil }
            if let title = titles[address.book] {
                guard title.utf8.elementsEqual(source.book.utf8) else { return nil }
            } else {
                ordered.append(address.book)
                titles[address.book] = source.book
            }
            entries[address.book, default: []].append(Entry(address: address, bookTitle: source.book))
        }
        guard addresses.contains(selected) else { return nil }
        self.root = root
        self.topic = topic.name
        self.selected = selected
        self.books = ordered.compactMap { key in
            guard let title = titles[key], let rows = entries[key] else { return nil }
            // Same visible titles must not collapse different storage keys.
            // Number matching titles by key, independent of ranking/reordering.
            let namesakes = ordered.filter { titles[$0] == title }.sorted()
            let label: String
            if namesakes.count > 1, let i = namesakes.firstIndex(of: key) {
                label = title + "（同名藏书 \(i + 1)）"
            } else { label = title }
            return Book(key: key, title: title, label: label,
                        entries: rows.sorted { $0.address.page < $1.address.page })
        }
    }

    /// Resolve only the originally displayed semantic address in the actual
    /// still-selected topic and group. A rank reorder may move the slot; a
    /// deleted/moved/duplicate address, renamed book or stale group rejects.
    func resolve(_ address: PageAddress, in current: KnowledgeMap.Topic,
                 root currentRoot: String?) -> Int? {
        guard root == currentRoot, topic.utf8.elementsEqual(current.name.utf8),
              let choice = books.first(where: { $0.key == address.book })?.entries.first(where: { $0.address == address }),
              Set(current.sources.map(\.address)).count == current.sources.count,
              let offset = current.sources.firstIndex(where: { $0.address == address }),
              current.sources[offset].book.utf8.elementsEqual(choice.bookTitle.utf8) else { return nil }
        return offset
    }
}
