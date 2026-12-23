import SwiftUI

// Only a local import with a committed visit AND a versioned, exact quotation
// can contribute a paragraph. No reader navigation or progress writes.
enum AtlasSourceCheck {
    @MainActor static func load(_ volume: OwnedVolume, in store: CollectionStore) async -> [CitationReview.Evidence]? {
        guard store.index.volumes.contains(volume),
              volume.file == volume.id + ".epub" || volume.file == volume.id + ".txt" else { return nil }
        let source = CollectionPassages.Source(digest: volume.id, file: store.url(volume))
        guard let data = UserDefaults.standard.data(forKey: source.key) else { return [] }
        let work = Task.detached(priority: .userInitiated) { () -> [CitationReview.Evidence]? in
            guard let record = try? JSONDecoder().decode(ReadingRecord.self, from: data) else { return nil }
            guard !record.seen.isEmpty else { return [] }
            guard !Task.isCancelled, let opened = try? VolumeSnapshot.open(source) else { return nil }
            let snapshot = CitationReview.Snapshot(key: source.key, revision: source.revision,
                title: volume.title, paragraphs: opened.paragraphs)
            guard let book = CitationReview.eligible(record, storedKey: source.key, current: snapshot) else { return [] }
            // Imported seen tracks the opening visit, not every scroll position.
            // Only accept additional visits tied to this exact verified excerpt.
            var visits = record.seen
            for excerpt in record.extracts ?? [] where excerpt.dwellRevision == source.revision &&
                excerpt.capturedRevision == source.revision && book.paragraphs.indices.contains(excerpt.index) &&
                book.paragraphs[excerpt.index].utf8.elementsEqual(excerpt.text.utf8) {
                visits.insert(excerpt.index)
            }
            return visits.sorted().compactMap { index in
                guard book.paragraphs.indices.contains(index), !book.paragraphs[index].isEmpty else { return nil }
                return CitationReview.Evidence(key: source.key, title: book.title, revision: book.revision,
                    sentence: book.paragraphs[index], paragraph: index)
            }
        }
        let rows = await withTaskCancellationHandler(operation: { await work.value }, onCancel: { work.cancel() })
        guard !Task.isCancelled, store.index.volumes.contains(volume),
              UserDefaults.standard.data(forKey: source.key) == data else { return nil }
        return rows
    }
}

struct AtlasBookDirectory: View {
    @ObservedObject var store: CollectionStore
    @State private var book: OwnedVolume?
    var body: some View {
        List {
            Section {
                ForEach(store.index.volumes) { volume in
                    Button { book = volume } label: {
                        Label {
                            VStack(alignment: .leading, spacing: 4) {
                                Text(volume.title).font(.headline)
                                if !volume.author.isEmpty {
                                    Text(volume.author).font(.caption).foregroundStyle(.secondary)
                                }
                            }
                        } icon: { Image(systemName: "book.closed") }
                    }
                    .accessibilityIdentifier("atlas-book-" + volume.id)
                }
            } footer: {
                Text("从本地导入的书中查找已翻阅、能核对采集版本的完整原段。查看出处不会改变阅读进度。")
            }
        }
        .navigationDestination(item: $book) { volume in
            AtlasParagraphs(store: store, volume: volume)
        }
        .navigationTitle("馆内书籍")
        .navigationBarTitleDisplayMode(.inline)
    }
}

private struct AtlasParagraphs: View {
    @ObservedObject var store: CollectionStore
    let volume: OwnedVolume
    private struct Selection: Identifiable {
        let row: CitationReview.Evidence
        var id: Int { row.paragraph }
    }
    @State private var selected: Selection?

    var body: some View {
        CheckedBook(store: store, volume: volume) { rows in
            List {
                Section("已翻阅 · \(rows.count) 处") {
                    ForEach(rows, id: \.paragraph) { row in
                        Button { selected = Selection(row: row) } label: {
                            HStack {
                                Label("第 \(row.paragraph + 1) 段", systemImage: "text.quote")
                                Spacer()
                                Text("查看原文").font(.subheadline).foregroundStyle(.secondary)
                            }
                            .frame(minHeight: 44).contentShape(Rectangle())
                        }
                        .accessibilityIdentifier("atlas-passage-\(row.paragraph)")
                    }
                }
            }
        }
        .navigationTitle(volume.title)
        .navigationBarTitleDisplayMode(.inline)
        // Keep the list mounted, including its exact scroll position.
        .sheet(item: $selected) { choice in
            NavigationStack {
                CheckedBook(store: store, volume: volume) { rows in
                    if let current = rows.first(where: { $0 == choice.row }) {
                        CitationBrowser.source(current)
                    } else {
                        SourceUnavailable()
                    }
                }
                .navigationTitle("原文出处")
                .navigationBarTitleDisplayMode(.inline)
                .toolbar {
                    ToolbarItem(placement: .confirmationAction) {
                        Button("返回段落") { selected = nil }.accessibilityIdentifier("atlas-source-back")
                    }
                }
            }
        }
    }
}

private struct SourceUnavailable: View {
    var body: some View {
        ContentUnavailableView("无法核对出处", systemImage: "book.closed",
            description: Text("请检查馆藏、原件和采集版本。"))
            .accessibilityIdentifier("atlas-source-unavailable")
    }
}

private struct CheckedBook<Content: View>: View {
    @ObservedObject var store: CollectionStore
    let volume: OwnedVolume
    @ViewBuilder let content: ([CitationReview.Evidence]) -> Content
    @Environment(\.scenePhase) private var phase
    private struct Request: Equatable {
        let available: Bool
        let active: Bool
        let volume: OwnedVolume
    }
    @State private var loaded: Request?
    @State private var rows: [CitationReview.Evidence]?

    var body: some View {
        let request = Request(available: store.index.volumes.contains(volume), active: phase == .active, volume: volume)
        Group {
            if !request.available {
                SourceUnavailable()
            } else if !request.active || loaded != request {
                ProgressView("正在核对原件")
            } else if let rows {
                if rows.isEmpty {
                    ContentUnavailableView("暂无可核对的原段", systemImage: "text.quote")
                } else {
                    content(rows)
                }
            } else {
                SourceUnavailable()
            }
        }
        .task(id: request) {
            loaded = nil
            rows = nil
            guard request.active && request.available else { return }
            let checked = await AtlasSourceCheck.load(volume, in: store)
            guard !Task.isCancelled else { return }
            rows = checked
            loaded = request
        }
    }
}
