import SwiftUI

// The catalog recreates Book.id on launch. Persist edition keys only.
struct PersonalShelf: Codable, Equatable {
    var favorites = Set<String>()
    var recent = [String]()

    static let key = "library.personalShelf.v1"
    static func decode(_ data: Data) -> Self {
        (try? JSONDecoder().decode(Self.self, from: data)) ?? Self()
    }

    mutating func opened(_ key: String) {
        recent.removeAll { $0 == key }
        recent.insert(key, at: 0)
        recent = Array(recent.prefix(20))
    }

    mutating func toggle(_ key: String) {
        if !favorites.insert(key).inserted { favorites.remove(key) }
    }
}

struct PersonalShelfView: View {
    let records: [String: ReadingRecord]
    let open: (Book) -> Void
    @Binding var data: Data
    @Environment(\.dismiss) private var dismiss
    private enum Filter: String, CaseIterable {
        case all = "全部", favorites = "收藏", recent = "最近打开"
    }
    @State private var filter = Filter.all
    private var shelf: PersonalShelf { PersonalShelf.decode(data) }

    private var books: [Book] {
        let saved = shelf
        switch filter {
        case .all: return sampleBooks
        case .favorites: return sampleBooks.filter { saved.favorites.contains($0.storageKey) }
        case .recent:
            return saved.recent.compactMap { key in sampleBooks.first { $0.storageKey == key } }
        }
    }

    var body: some View {
        NavigationStack {
            VStack(spacing: 0) {
                Picker("书目范围", selection: $filter) {
                    ForEach(Filter.allCases, id: \.self) { Text($0.rawValue).tag($0) }
                }
                .pickerStyle(.segmented)
                .padding()
                if books.isEmpty {
                    ContentUnavailableView(
                        filter == .favorites ? "还没有收藏" : "还没有打开过书",
                        systemImage: filter == .favorites ? "heart" : "clock",
                        description: Text(filter == .favorites
                            ? "在「全部」中轻点书名旁的爱心，即可收藏。" : "打开过的书会按时间排列在这里。")
                    )
                } else {
                    List(books, id: \.storageKey) { book in
                        row(book)
                            .swipeActions(edge: .trailing, allowsFullSwipe: false) {
                                if filter == .recent {
                                    Button("移出最近", systemImage: "clock.badge.xmark") {
                                        var saved = shelf
                                        saved.recent.removeAll { $0 == book.storageKey }
                                        save(saved)
                                    }.tint(.orange)
                                }
                            }
                    }
                    .listStyle(.plain)
                }
            }
            .navigationTitle("我的书架")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .confirmationAction) {
                    Button("完成") { dismiss() }.accessibilityIdentifier("personal-close")
                }
            }
        }
    }

    private func save(_ saved: PersonalShelf) {
        if let result = try? JSONEncoder().encode(saved) { data = result }
    }

    private func row(_ book: Book) -> some View {
        let key = book.storageKey
        let favorite = shelf.favorites.contains(key)
        let record = records[key] ?? ReadingRecord()
        return HStack(spacing: 12) {
            Button { open(book) } label: {
                HStack(spacing: 12) {
                    RoundedRectangle(cornerRadius: 4)
                        .fill(book.color)
                        .frame(width: 40, height: 56)
                        .overlay(Image(systemName: "book.closed").foregroundStyle(.white))
                    VStack(alignment: .leading, spacing: 4) {
                        Text(book.title).font(.system(.headline, design: .serif))
                        Text(book.author + " · " + book.address.section.name)
                            .font(.subheadline).foregroundStyle(.secondary)
                        Text(record.seen.isEmpty ? "未翻阅" : "原版第 \(record.page + 1) 页 · 已翻阅 \(record.seen.count) 页")
                            .font(.caption).foregroundStyle(.secondary)
                    }
                }
                .frame(maxWidth: .infinity, alignment: .leading)
                .contentShape(Rectangle())
            }
            .buttonStyle(.plain)
            .accessibilityIdentifier("personal-open-" + key)
            Button {
                var saved = shelf
                saved.toggle(key)
                save(saved)
            } label: {
                Image(systemName: favorite ? "heart.fill" : "heart")
                    .font(.title3).foregroundStyle(favorite ? Color.pink : Color.secondary)
                    .frame(width: 44, height: 44).contentShape(Rectangle())
            }
            .buttonStyle(.plain)
            .accessibilityLabel((favorite ? "取消收藏" : "收藏") + book.title)
            .accessibilityIdentifier((favorite ? "unfavorite-" : "favorite-") + key)
        }
        .padding(.vertical, 5)
    }
}
