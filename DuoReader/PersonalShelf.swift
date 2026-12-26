import SwiftUI
import CryptoKit
import NaturalLanguage
import UniformTypeIdentifiers
import UIKit

// The catalog recreates Book.id on launch. Persist edition keys only.
struct PersonalShelf: Codable, Equatable {
    var favorites = Set<String>()
    var recent = [String]()

    #if targetEnvironment(simulator)
    static let orderRun: String? = {
        guard ProcessInfo.processInfo.arguments.contains("-fiveRackTest"),
              let run = ProcessInfo.processInfo.environment["D01_RUN"] else { return nil }
        return UUID(uuidString: run)?.uuidString
    }()
    #endif
    static let key: String = {
        #if targetEnvironment(simulator)
        if let run = orderRun { return "test.order." + run }
        if ProcessInfo.processInfo.arguments.contains("-emptyRecents") {
            return "test.recents." + UUID().uuidString
        }
        #endif
        return "library.personalShelf.v1"
    }()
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

// Own one system picker per presentation, with no second modal inside the shelf.
struct ShelfDocumentPicker: UIViewControllerRepresentable {
    let finish: ([URL]?) -> Void

    func makeCoordinator() -> Coordinator { Coordinator(finish) }

    func makeUIViewController(context: Context) -> UIDocumentPickerViewController {
        var types = [UTType(filenameExtension: "epub") ?? .data, .plainText, .pdf]
        if let docx = UTType(filenameExtension: "docx") { types.append(docx) }
        let picker = UIDocumentPickerViewController(forOpeningContentTypes: types, asCopy: true)
        picker.allowsMultipleSelection = true
        picker.delegate = context.coordinator
        return picker
    }

    func updateUIViewController(_ picker: UIDocumentPickerViewController, context: Context) {}

    @MainActor final class Coordinator: NSObject, UIDocumentPickerDelegate {
        private var completion: (([URL]?) -> Void)?
        init(_ completion: @escaping ([URL]?) -> Void) { self.completion = completion }

        private func resolve(_ urls: [URL]?) {
            let action = completion
            completion = nil
            action?(urls)
        }

        func documentPickerWasCancelled(_ controller: UIDocumentPickerViewController) {
            resolve(nil)
        }

        func documentPicker(_ controller: UIDocumentPickerViewController, didPickDocumentsAt urls: [URL]) {
            resolve(urls)
        }
    }
}

struct PersonalShelfView: View {
    var readPassage: (ReadingDestination) -> Void = { _ in }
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

    @EnvironmentObject private var store: CollectionStore
    let requestLocal: () -> Void

    @State private var renaming: OwnedVolume?
    @State private var inspecting: OwnedVolume?
    @State private var newTitle = ""
    @State private var deleting: Set<String>?
    @Binding var groupID: String
    @Binding var search: String
    @State private var selecting = false
    @State private var selected: Set<String> = []
    @Environment(\.accessibilityReduceMotion) private var reduced
    @AppStorage("desk.quiet") private var quiet = false

    private func finishSelection() {
        selected.removeAll()
        selecting = false
    }

    private func place(_ target: String?) {
        let ids = selected.intersection(owned.map(\.id))
        guard !ids.isEmpty else { return }
        if store.change({ $0.assign(ids, to: target) }) { finishSelection() }
    }

    private var selectionBar: some View {
        let ids = Set(owned.map(\.id))
        let full = ids.isSubset(of: selected)
        return HStack {
            Button(full ? "取消全选" : "全选") {
                selected = full ? [] : ids
            }.accessibilityIdentifier("batch-all")
            Spacer()
            Text("已选 \(selected.count) 册").monospacedDigit()
                .accessibilityIdentifier("batch-count")
            Spacer()
            Menu {
                ForEach(store.index.groups) { group in
                    Button(group.name) { place(group.id) }
                        .accessibilityIdentifier("batch-to-" + group.id)
                }
                Divider()
                Button("恢复自动分类") { place(nil) }
            } label: { Label("移至", systemImage: "tray.and.arrow.down") }
                .accessibilityIdentifier("batch-move")
                .disabled(selected.isEmpty)
            Button(role: .destructive) {
                deleting = selected.intersection(ids)
            } label: {
                Image(systemName: "trash").frame(width: 44, height: 44)
            }.disabled(selected.isEmpty)
                .accessibilityLabel("移入回收站").accessibilityIdentifier("batch-trash")
        }.font(.subheadline.bold()).padding(.horizontal).frame(minHeight: 48)
            .background(.cyan.opacity(0.08))
    }

    private func selectionRow(_ book: OwnedVolume) -> some View {
        let marked = selected.contains(book.id)
        return Button {
            if !selected.insert(book.id).inserted { selected.remove(book.id) }
        } label: {
            HStack(spacing: 14) {
                Image(systemName: marked ? "checkmark.circle.fill" : "circle")
                    .font(.title2)
                    .rotation3DEffect(.degrees(marked ? 360 : 0), axis: (x: 0, y: 1, z: 0))
                VStack(alignment: .leading) {
                    Text(book.title).foregroundStyle(.white)
                    Text(store.index.groups.first { $0.id == book.group }?.name ?? "待整理")
                        .font(.caption).foregroundStyle(.secondary)
                }
                Spacer()
            }.frame(minHeight: 48).contentShape(Rectangle())
        }
        .accessibilityValue(marked ? "已选" : "未选")
        .accessibilityIdentifier("batch-item-" + book.id)
        .listRowBackground(Color.cyan.opacity(marked ? 0.14 : 0))
        .animation(reduced || quiet ? nil : .easeOut(duration: 0.34), value: marked)
    }


    private var owned: [OwnedVolume] {
        let all = store.index.volumes
        let marks = shelf
        let query = search.trimmingCharacters(in: .whitespacesAndNewlines)
        switch filter {
        case .all:
            return all.filter { book in
                (groupID.isEmpty || book.group == groupID) &&
                (query.isEmpty || book.title.localizedCaseInsensitiveContains(query) ||
                    book.author.localizedCaseInsensitiveContains(query))
            }
        case .favorites: return all.filter { marks.favorites.contains($0.storageKey) }
        case .recent:
            let lookup = Dictionary(uniqueKeysWithValues: all.map { ($0.storageKey, $0) })
            return marks.recent.compactMap { lookup[$0] }
        }
    }

    var body: some View {
        NavigationStack {
            VStack(spacing: 0) {
                if selecting { selectionBar } else {
                    Picker("书目范围", selection: $filter) {
                        ForEach(Filter.allCases, id: \.self) { Text($0.rawValue).tag($0) }
                    }
                    .pickerStyle(.segmented)
                    .padding(.horizontal).padding(.vertical, 8)
                    if filter == .all { actions }
                }
                if filter != .all && books.isEmpty && owned.isEmpty {
                    ContentUnavailableView(
                        filter == .favorites ? "还没有收藏" : "还没有打开过书",
                        systemImage: filter == .favorites ? "heart" : "clock",
                        description: Text(filter == .favorites
                            ? "在「全部」中轻点书名旁的爱心，即可收藏。" : "打开过的书会按时间排列在这里。")
                    )
                } else { inventory }
            }
            .background(LinearGradient(colors: [Color(red: 0.04, green: 0.12, blue: 0.19), .black],
                                       startPoint: .top, endPoint: .bottom))
            .navigationTitle("馆藏管理")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    if selecting {
                        Button("取消") { finishSelection() }.accessibilityIdentifier("batch-cancel")
                    } else if !owned.isEmpty && !store.busy {
                        Button("多选") { selecting = true }.accessibilityIdentifier("batch-start")
                    }
                }
                ToolbarItem(placement: .topBarTrailing) {
                    if !selecting {
                        NavigationLink { PassageSearchView(read: readPassage) } label: {
                            Label("全文检索", systemImage: "doc.text.magnifyingglass")
                        }.accessibilityIdentifier("passage-search")
                    }
                }
                ToolbarItem(placement: .confirmationAction) {
                    if !selecting {
                        Button("完成") { dismiss() }.accessibilityIdentifier("personal-close")
                    }
                }
            }
            .sheet(item: $inspecting) { item in
                JacketInspection(item: item)
            }
            .alert("修改馆内书名", isPresented: Binding(
                get: { renaming != nil }, set: { if !$0 { renaming = nil } }), presenting: renaming) { book in
                TextField("书名", text: $newTitle)
                Button("取消", role: .cancel) {}
                Button("保存") { store.rename(book, to: newTitle) }
                    .disabled(newTitle.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty || newTitle.count > 120)
            } message: { _ in Text("仅修改馆内显示名称，原文件和阅读位置会保留。") }
            .alert("移入回收站？", isPresented: Binding(
                get: { deleting != nil }, set: { if !$0 { deleting = nil } }), presenting: deleting) { ids in
                Button("取消", role: .cancel) {}
                Button("移除", role: .destructive) {
                    if store.archive(ids) {
                        finishSelection()
                        filter = .all
                        groupID = ""
                        search = ""
                    }
                }
            } message: { ids in
                Text("共 \(ids.count) 册。保留本机副本、收藏和阅读进度，随时可以恢复。")
            }
            .onChange(of: store.index.groups) {
                if !store.index.groups.contains(where: { $0.id == groupID }) { groupID = "" }
            }
            .onChange(of: store.arrival) {
                if !selecting { groupID = ""; search = "" }
            }
        }
        .overlay(alignment: .bottom) { CollectionReceipt() }
        .preferredColorScheme(.dark)
        .tint(.cyan)
    }

    private var actions: some View {
        HStack {
            Button(action: requestLocal) { Label("本地", systemImage: "folder.badge.plus") }
                .accessibilityIdentifier("collection-local")
            Spacer()
            NavigationLink { SourceLibrary() } label: { Label("书源", systemImage: "globe.asia.australia") }
                .accessibilityIdentifier("collection-web")
            Spacer()
            NavigationLink { GroupEditor() } label: { Label("分类", systemImage: "square.grid.2x2") }
                .accessibilityIdentifier("collection-groups")
            Spacer()
            NavigationLink {
                RecycleList { book in
                    var saved = shelf
                    saved.favorites.remove(book.storageKey)
                    saved.recent.removeAll { $0 == book.storageKey }
                    save(saved)
                }
            } label: {
                Image(systemName: store.index.bin.isEmpty ? "trash" : "trash.fill")
                    .foregroundStyle(store.index.bin.isEmpty ? Color.secondary : AtlasInk.gold)
                    .frame(width: 44, height: 44)
            }.accessibilityLabel("回收站 \(store.index.bin.count) 册")
                .accessibilityIdentifier("collection-trash")
        }
        .font(.subheadline.bold()).padding(.horizontal, 22).frame(minHeight: 44)
    }

    private var inventory: some View {
        let items = owned
        return List {
            if filter == .all && !selecting {
                Section {
                    Text("藏书 \(store.index.volumes.count) 册 · 样书 \(sampleBooks.count) 册")
                        .foregroundStyle(AtlasInk.gold).accessibilityIdentifier("owned-count")
                    if let batch = store.lastRemoval {
                        let ids = Set(store.index.bin.filter { $0.batch == batch }.map(\.id))
                        if !ids.isEmpty {
                            Button {
                                store.recover(ids)
                            } label: {
                                Label("撤销移除 · \(ids.count) 册", systemImage: "arrow.uturn.backward.circle")
                                    .frame(minHeight: 44)
                            }.accessibilityIdentifier("undo-removal")
                        }
                    }
                    if store.index.volumes.isEmpty {
                        Text("馆中有四本可读样书。星图书皮代表空位。选择本地 TXT、EPUB、PDF 或 DOCX、从书源下载，或从其他 App 分享 EPUB、TXT，新书会替换书皮。")
                            .font(.caption).foregroundStyle(.secondary)
                    }
                    if let message = store.message { Text(message).font(.caption).foregroundStyle(.cyan) }
                    if store.busy { ProgressView("正在入馆…") }
                    #if targetEnvironment(simulator)
                    if ProcessInfo.processInfo.arguments.contains("-orbitPicker"),
                       ProcessInfo.processInfo.arguments.contains("-orbitService"), store.index.volumes.isEmpty, store.index.bin.isEmpty {
                        Button("仅测试导入服务") {
                            store.receive([URL.documentsDirectory.appendingPathComponent("OrbitD10.txt")])
                        }.accessibilityIdentifier("orbit-service-only")
                    }
                    if ProcessInfo.processInfo.arguments.contains("-collectionFixture") {
                        Button("导入测试文件") {
                            if let txt = Bundle.main.url(forResource: "ImportProof", withExtension: "txt"),
                               let epub = Bundle.main.url(forResource: "ImportProof", withExtension: "epub") {
                                store.receive([txt, epub, txt])
                            }
                        }.accessibilityIdentifier("import-fixture")
                    }
                    #endif
                    if !store.index.volumes.isEmpty {
                        HStack {
                            TextField("书名或作者", text: $search)
                            Picker("分类", selection: $groupID) {
                                Text("全馆").tag("")
                                ForEach(store.index.groups) { Text($0.name).tag($0.id) }
                            }.labelsHidden().accessibilityIdentifier("group-filter")
                        }
                    }
                }.listRowBackground(Color.clear)
            }
            if !items.isEmpty {
                Section("个人藏书 · " + String(items.count)) {
                    ForEach(items) { book in
                        if selecting { selectionRow(book) } else { ownedRow(book) }
                    }
                }
            } else if filter == .all && !store.index.volumes.isEmpty {
                Text("没有匹配的藏书").foregroundStyle(.secondary)
            }
            if !selecting && !books.isEmpty && (filter != .all || (groupID.isEmpty && search.isEmpty)) {
                Section("馆内样书 · 不计入个人藏书") {
                    ForEach(books, id: \.storageKey) { book in
                        row(book).swipeActions(edge: .trailing, allowsFullSwipe: false) {
                            if filter == .recent { forget(book.storageKey) }
                        }
                    }
                }
            }
        }
        .listStyle(.plain).scrollContentBackground(.hidden)
    }

    private func forget(_ key: String) -> some View {
        Button("移出最近", systemImage: "clock.badge.xmark") {
            var saved = shelf
            saved.recent.removeAll { $0 == key }
            save(saved)
        }.tint(.orange)
    }

    private func browse(_ book: OwnedVolume) {
        if let edition = store.edition(for: book.storageKey) { open(edition) }
    }

    private func shelfCaption(_ book: OwnedVolume, category: String, code: String) -> some View {
        let byline = book.author + " · " + category
        return VStack(alignment: .leading, spacing: 6) {
            Text(book.title).font(.system(.headline, design: .serif))
            Text(byline).font(.caption).foregroundStyle(.secondary)
            HStack(spacing: 6) {
                Text(code).font(.caption2.monospaced().bold()).foregroundStyle(.cyan).fixedSize()
                if let source = book.source { Text(source.site).font(.caption2).lineLimit(1) }
            }
        }.frame(maxWidth: .infinity, alignment: .leading).contentShape(Rectangle())
    }

    private func ownedRow(_ book: OwnedVolume) -> some View {
        let saved = shelf.favorites.contains(book.storageKey)
        let category = store.index.groups.first { $0.id == book.group }?.name ?? "待整理"
        let code = store.directory.byBook[book.storageKey]?.code ?? ""
        return HStack {
            Button { inspecting = book } label: {
                JacketThumbnail(item: book, revision: store.jacketRevision)
            }
            .buttonStyle(.plain)
            .accessibilityLabel("查看《" + book.title + "》封面")
            .accessibilityIdentifier("jacket-" + book.title)
            Button { browse(book) } label: {
                shelfCaption(book, category: category, code: code)
            }.buttonStyle(.plain).accessibilityIdentifier("owned-" + book.title)
            .accessibilityLabel([book.title, book.author, category, code].joined(separator: "，"))
            Button {
                var marks = shelf
                marks.toggle(book.storageKey)
                save(marks)
            } label: {
                Image(systemName: saved ? "heart.fill" : "heart")
                    .foregroundStyle(saved ? Color.pink : Color.secondary).frame(width: 44, height: 44)
            }.buttonStyle(.plain).accessibilityLabel(saved ? "取消收藏" : "收藏")
            Menu {
                Button("修改书名") { newTitle = book.title; renaming = book }
                let suggested = store.index.suggest(book.hints)
                if suggested != "inbox", suggested != book.group,
                   let group = store.index.groups.first(where: { $0.id == suggested }) {
                    let hits = group.words.filter { book.hints.localizedCaseInsensitiveContains($0) }
                    Section("匹配关键词 · " + hits.prefix(3).joined(separator: "、")) {
                        Button("采用建议 · " + group.name) { store.move(book, to: nil) }
                    }
                } else if book.manual || suggested != book.group {
                    Button("按关键词重新分类") { store.move(book, to: nil) }
                }
                if !code.isEmpty {
                    Button("定位书架 · " + code, systemImage: "scope") {
                        store.locate(book)
                        dismiss()
                    }.accessibilityIdentifier("locate-" + book.id)
                }
                Section("手动指定后保留") {
                    ForEach(store.index.groups) { group in
                        Button { store.move(book, to: group.id) } label: {
                            if group.id == book.group { Label(group.name, systemImage: "checkmark") }
                            else { Text(group.name) }
                        }
                    }
                }
                Button("移除藏书", role: .destructive) { deleting = [book.id] }
            } label: { Image(systemName: "ellipsis.circle").frame(width: 44, height: 44) }
            .accessibilityIdentifier("move-" + book.title)
        }
        .swipeActions(allowsFullSwipe: false) { if filter == .recent { forget(book.storageKey) } }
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

// Keep the displayed paragraphs and provenance together across the opening transition.
struct VolumeSnapshot: Sendable {
    let paragraphs: [String]
    let wordHeadings: [Int:Int]
    private let source: CollectionPassages.Source

    static func open(_ source: CollectionPassages.Source) throws -> Self {
        let url = source.file
        // A PDF is rendered from its original pages, never as a UTF-8 snapshot.
        guard url.pathExtension.lowercased() != "pdf" else { throw ImportedBook.Failure.invalid }
        let limit = url.pathExtension.lowercased() == "epub" ? 128 << 20 : 8 << 20
        guard let size = try url.resourceValues(forKeys: [.fileSizeKey]).fileSize,
              size <= limit else { throw ImportedBook.Failure.tooLarge }
        let bytes = try Data(contentsOf: url)
        guard bytes.count <= limit else { throw ImportedBook.Failure.tooLarge }
        let digest = SHA256.hash(data: bytes).map { String(format: "%02x", $0) }.joined()
        guard digest == source.digest else { throw ImportedBook.Failure.invalid }
        try Task.checkCancellation()
        let parsed = try ImportedBook.openSnapshot(bytes, named: url)
        return Self(paragraphs: parsed.paragraphs, wordHeadings: parsed.wordHeadings, source: source)
    }

    func capture(_ index: Int, key: String, quote: String, terms: [String],
                 annotation: ReadingAnnotation? = nil, afterDwell: Bool = false, into record: inout ReadingRecord) {
        guard key == source.key, record.paragraphCount == paragraphs.count,
              paragraphs.indices.contains(index) else { return }
        // Revisiting an existing excerpt or editing a note must never certify
        // an older item, even if its quote happens to match today's text.
        let exact = paragraphs[index].utf8.elementsEqual(quote.utf8)
        let prior = record.extracts?.first { $0.index == index }
        let canVerify = prior == nil || prior?.capturedRevision == source.revision
        record.remember(index, text: quote, terms: terms,
                        verifiedRevision: exact && quote.count <= 240 && canVerify ? source.revision : nil,
                        afterDwell: afterDwell && annotation == nil)
        if let annotation {
            let fresh = record.notes[index] == nil && exact && annotation.quote.utf8.elementsEqual(quote.utf8)
            record.annotate(index, annotation, verifiedRevision: fresh ? source.revision : nil)
        }
    }

    func matchesFile(_ url: URL) -> Bool {
        guard url == source.file, let handle = try? FileHandle(forReadingFrom: url) else { return false }
        defer { try? handle.close() }
        var hash = SHA256()
        var total = 0
        do {
            while let chunk = try handle.read(upToCount: 262144), !chunk.isEmpty {
                total += chunk.count
                guard total <= 128 << 20, !Task.isCancelled else { return false }
                hash.update(data: chunk)
            }
        } catch { return false }
        return hash.finalize().map { String(format: "%02x", $0) }.joined() == source.digest
    }

    func belongs(to key: String) -> Bool { source.key == key }
}

// Begin visible reading
enum VisibleReading {
    static func anchor(_ rows: [Int: CGRect], _ viewport: CGRect, _ preferred: Int?, em: CGFloat = 20) -> Int? {
        guard !viewport.isEmpty else { return nil }
        func visible(_ rect: CGRect) -> Bool {
            // Ignore a clipped sliver. One scaled em remains attainable even
            // for paragraphs much taller than the viewport.
            let shown = rect.intersection(viewport)
            return !shown.isEmpty && shown.height >= min(em, rect.height)
        }
        if let preferred {
            guard let frame = rows[preferred], visible(frame) else { return nil }
            return preferred
        }
        // VolumeText lays out the indexed paragraphs in ascending order.
        return rows.compactMap { visible($0.value) ? $0.key : nil }.min()
    }

    static func candidate(_ anchor: Int?, _ active: Bool, _ idle: Bool,
                          _ closing: Bool, _ current: Bool) -> Int? {
        guard active, idle, !closing, current else { return nil }
        return anchor
    }
}
// End visible reading

private struct ParagraphFrames: PreferenceKey {
    static var defaultValue: [Int: CGRect] { [:] }
    static func reduce(value: inout [Int: CGRect], nextValue: () -> [Int: CGRect]) {
        value.merge(nextValue(), uniquingKeysWith: { _, latest in latest })
    }
}

struct VolumeText: View {
    @Environment(\.scenePhase) private var readerScene
    // Default .title3 is 20pt at Large, scaled with the paragraph font.
    @ScaledMetric(relativeTo: .title3) private var paragraphEm: CGFloat = 20
    @State private var readingBounds = CGRect.zero
    @State private var rowBounds: [Int: CGRect] = [:]
    @State private var requestedParagraph: Int?
    @State private var isStill = true

    private var readingAnchor: Int? {
        VisibleReading.anchor(rowBounds, readingBounds, requestedParagraph, em: paragraphEm)
    }
    private struct Dwell: Equatable {
        let index: Int
        let key: String
        let revision: Int
    }
    private var dwell: Dwell? {
        guard let i = VisibleReading.candidate(readingAnchor, readerScene == .active,
                  isStill, closing || annotation != nil || lamp != nil,
                  snapshot?.belongs(to: volume.storageKey) == true),
              paragraphs.indices.contains(i),
              store.index.volumes.contains(where: { $0.id == volume.id && $0.file == volume.file }) else { return nil }
        return Dwell(index: i, key: volume.storageKey, revision: store.revision)
    }

    let close: () -> Void
    let volume: OwnedVolume
    let viewport: BookViewport
    let insets: EdgeInsets
    let prepared: VolumeSnapshot?
    var citedParagraph: Int? = nil

    nonisolated private static func subjects(_ excerpt: String) -> [String] {
        let tagger = NLTagger(tagSchemes: [.lexicalClass])
        tagger.string = excerpt
        var result = [String]()
        tagger.enumerateTags(in: excerpt.startIndex..<excerpt.endIndex, unit: .word, scheme: .lexicalClass,
                             options: [.omitWhitespace, .omitPunctuation]) { tag, range in
            let word = String(excerpt[range])
            if (tag == .noun || tag == .otherWord || tag == nil), (2...16).contains(word.count),
               !result.contains(word) { result.append(word) }
            return result.count >= 6
        }
        return result
    }

    @EnvironmentObject private var store: CollectionStore
    @Environment(\.dismiss) private var dismiss
    @State private var snapshot: VolumeSnapshot?
    private var paragraphs: [String] { snapshot?.paragraphs ?? [] }
    @State private var headings: [Int: String] = [:]
    @State private var failed = false
    @State private var position: Int?
    @State private var reading = ReadingRecord()
    @State private var annotation: PageAddress?
    @State private var lamp: LampText?
    @State private var closing = false
    @Environment(\.accessibilityReduceMotion) private var reduced

    private func keep(_ i: Int) {
        guard paragraphs.indices.contains(i) else { return }
        reading.paragraphCount = paragraphs.count
        reading.page = i
        // The imported reader needs a visit flag, not an ever-growing scroll history.
        if reading.seen.isEmpty {
            reading.visit(ReadingWindow(count: paragraphs.count, spread: false, anchor: i))
        }
        UserDefaults.standard.set(i, forKey: key)
        reading.save(key: volume.storageKey, store: .standard)
    }

    private func closeBook() {
        guard !closing else { return }
        guard !paragraphs.isEmpty else { close(); return }
        keep(requestedParagraph ?? readingAnchor ?? reading.page)
        withAnimation(.easeInOut(duration: reduced ? 0.12 : 0.5)) { closing = true }
    }
    @State private var visibleTools = false
    private var key: String { volume.storageKey + ".paragraph" }
    var body: some View {
        ZStack(alignment: .bottom) {
            BookPaper(tone: .white).ignoresSafeArea()
            Group {
                if failed {
                    ContentUnavailableView("无法打开馆内副本", systemImage: "doc.badge.ellipsis")
                } else if paragraphs.isEmpty { ProgressView() }
                else {
                    ScrollView {
                        LazyVStack(alignment: .leading, spacing: 16) {
                            ForEach(paragraphs.indices, id: \.self) { i in
                                let heading = snapshot?.wordHeadings[i]
                                Text(paragraphs[i])
                                    .font(.system(heading == 1 ? .title : .title3, design: .serif,
                                                  weight: heading == nil ? .regular : .bold))
                                    .accessibilityAddTraits(heading == nil ? [] : .isHeader)
                                    .lineSpacing(6)
                                    .background(reading.notes[i] == nil ? Color.clear : Color.yellow.opacity(0.17))
                                    .accessibilityIdentifier("owned-ink-\(i)")
                                    .onTapGesture(count: 2) {
                                        annotation = PageAddress(book: volume.storageKey, page: i)
                                    }
                                    .background {
                                        GeometryReader { proxy in
                                            Color.clear.preference(key: ParagraphFrames.self,
                                                value: [i: proxy.frame(in: .global)])
                                        }
                                    }
                                    .id(i)
                            }
                        }.scrollTargetLayout().padding()
                    }
                    .scrollPosition(id: $position, anchor: .top)
                    .onGeometryChange(for: CGRect.self) { $0.frame(in: .global) } action: { readingBounds = $0 }
                    .onPreferenceChange(ParagraphFrames.self) { rowBounds = $0 }
                    .onScrollPhaseChange { _, phase in
                        isStill = phase == .idle
                        if phase == .interacting { requestedParagraph = nil }
                    }
                    .onChange(of: readingAnchor) {
                        if let i = readingAnchor, !closing, lamp == nil { keep(i) }
                    }
                    .safeAreaInset(edge: .top, spacing: 4) {
                        if volume.file.hasSuffix(".docx") {
                            Text("DOCX 自适应阅读 · 原版暂不可用 · 图形仅保留在原件中")
                                .font(.caption).frame(maxWidth: .infinity, alignment: .leading)
                                .padding(.horizontal).accessibilityIdentifier("docx-reflow-only")
                        }
                    }
                    // Hidden system overlays can leave the reader with no top inset.
                    // Protect the first line on both ordinary and citation entry.
                    .padding(.top, max(0, 28 - insets.top))

                }
            }
            .foregroundStyle(Color(red: 0.14, green: 0.12, blue: 0.10))
            .frame(maxWidth: .infinity, maxHeight: .infinity)
            .padding(insets)
            .paperPress { visibleTools.toggle() }
            if !closing {
                if visibleTools || failed {
                    if !failed { Color.clear.contentShape(Rectangle()).onTapGesture { visibleTools = false } }
                    PaperTools(width: viewport.layout.size.width - 2 * abs(viewport.layout.controlsOffset) - insets.leading - insets.trailing) {
                        Button(action: closeBook) { PaperCommand(icon: "chevron.backward", title: "书架") }
                            .accessibilityLabel("返回书架").accessibilityIdentifier("owned-close")
                        if !failed {
                            Button {
                                let i = requestedParagraph ?? readingAnchor ?? reading.page
                                if paragraphs.indices.contains(i) {
                                    let next = LampText(paragraphs[i])
                                    if !next.lines.isEmpty { visibleTools = false; lamp = next }
                                }
                            } label: { PaperCommand(icon: "headphones", title: "听书") }
                            .accessibilityIdentifier("listen-now").disabled(paragraphs.isEmpty)
                        }
                        if let source = volume.source {
                            Link(destination: source.page) { PaperCommand(icon: "link", title: "来源") }
                        }
                        if !failed {
                            Button { visibleTools = false } label: { PaperCommand(icon: "chevron.down", title: "收起") }
                        }
                    }
                    .padding(.bottom, max(insets.bottom, 8))
                    .offset(x: viewport.layout.controlsOffset)
                } else {
                    PaperMargin(id: "owned-tools", value: volume.title) { visibleTools = true }
                        .padding(.bottom, max(insets.bottom, 8))
                        .offset(x: viewport.layout.controlsOffset)
                }
            }
        }
        .persistentSystemOverlays(.hidden)
        .allowsHitTesting(!closing && lamp == nil)
        .overlay {
            if let lamp {
                ReadingLamp(section: store.directory.byBook[volume.storageKey]?.book.address.section ?? .literature,
                            text: lamp, page: (requestedParagraph ?? readingAnchor ?? reading.page) + 1, viewport: viewport, insets: insets,
                            pages: paragraphs, bookTitle: volume.title, importedHeading: headings.keys.filter { $0 <= (requestedParagraph ?? readingAnchor ?? reading.page) }.max().flatMap { headings[$0] }, startOnEntry: true, localImport: true, turn: { target, next in
                    requestedParagraph = target
                    position = target
                    keep(target)
                    self.lamp = next
                }) { self.lamp = nil }
            }
        }
        .overlay {
            ReadingRibbon(layout: viewport.layout, second: viewport.layout.spread && !reading.page.isMultiple(of: 2), progress: closing ? 1 : 0, reduced: reduced)
        }
        .task(id: closing) {
            guard closing else { return }
            do { try await Task.sleep(for: .milliseconds(reduced ? 150 : 620)) } catch { return }
            close()
        }
        .task(id: dwell) {
            guard let ticket = dwell, let source = snapshot else { return }
            let i = ticket.index
            try? await Task.sleep(for: .milliseconds(1400))
            guard !Task.isCancelled, dwell == ticket else { return }
            let excerpt = String(source.paragraphs[i].prefix(240))
            let url = store.url(volume)
            let work = Task.detached(priority: .utility) { () -> [String]? in
                let terms = Self.subjects(excerpt)
                return source.matchesFile(url) ? terms : nil
            }
            let result = await withTaskCancellationHandler {
                await work.value
            } onCancel: {
                work.cancel()
            }
            guard let terms = result, !Task.isCancelled, dwell == ticket,
                  paragraphs[i].utf8.elementsEqual(source.paragraphs[i].utf8) else { return }
            source.capture(i, key: volume.storageKey, quote: excerpt, terms: terms, afterDwell: true, into: &reading)
            reading.save(key: volume.storageKey, store: .standard)
        }
        .sheet(item: $annotation) { anchor in
            let i = anchor.page
            let old = reading.notes[i]
            ReadingNote(title: volume.title, page: i, unit: "段", passage: paragraphs[i], lines: [],
                        initial: old?.text ?? "", starred: old?.important ?? false) { text, important, quote in
                let terms = Self.subjects(String(quote.prefix(240)))
                let note = ReadingAnnotation(text: text, important: important, quote: quote, subject: terms.first)
                snapshot?.capture(i, key: volume.storageKey, quote: quote, terms: terms, annotation: note, into: &reading)
                reading.save(key: volume.storageKey, store: .standard)
            }
        }
        .task {
            let url = store.url(volume)
            do {
                if let prepared, prepared.belongs(to: volume.storageKey) { snapshot = prepared }
                else {
                    let source = CollectionPassages.Source(digest: volume.id, file: url)
                    let loaded = try await Task.detached { try VolumeSnapshot.open(source) }.value
                    try Task.checkCancellation()
                    snapshot = loaded
                }
                guard !paragraphs.isEmpty else { failed = true; return }
                reading = ReadingRecord.load(key: volume.storageKey, count: paragraphs.count, store: .standard)
                position = min(max(0, citedParagraph ?? UserDefaults.standard.integer(forKey: key)), paragraphs.count - 1)
                requestedParagraph = position
                if let position { keep(position) }
                #if targetEnvironment(simulator)
                if ProcessInfo.processInfo.arguments.contains("-passageUI") {
                    precondition(citedParagraph == 40 && position == 40 && reading.notes[7]?.text == "旧批注")
                    ArchiveAudit.record("F03-reader-40-note-preserved")
                }
                #endif
                let loaded = paragraphs
                headings = await Task.detached(priority: .utility) { LampText.headings(loaded) }.value
            } catch { failed = true }
        }
    }
}

private struct JacketThumbnail: View {
    let item: OwnedVolume
    let revision: Int
    @State private var board: UIImage?

    var body: some View {
        ZStack {
            item.jacketColor
            if let board { Image(uiImage: board).resizable() }
        }
        .frame(width: 44, height: 70)
        .clipShape(RoundedRectangle(cornerRadius: 3))
        .rotation3DEffect(.degrees(-12), axis: (x: 0, y: 1, z: 0))
        .shadow(color: .black.opacity(0.45), radius: 3, x: 2, y: 3)
        .task(id: String(revision) + "|" + item.title) {
            board = BoundEdition.ownedJacket(item, small: true).image
        }
    }
}

private struct JacketInspection: View {
    let item: OwnedVolume
    @EnvironmentObject private var store: CollectionStore
    @Environment(\.dismiss) private var dismiss
    @Environment(\.accessibilityReduceMotion) private var reduced
    @AppStorage("desk.quiet") private var quiet = false
    @State private var board: UIImage?
    @State private var original = false
    @State private var angle: Double = -38
    private var still: Bool { reduced || quiet }

    var body: some View {
        VStack(spacing: 14) {
            HStack {
                Text("装帧预览").font(.headline)
                Spacer()
                Button("完成") { dismiss() }.frame(minHeight: 44).accessibilityIdentifier("jacket-close")
            }
            if let board {
                Text(original ? "EPUB 原封面" : "星图装帧")
                    .font(.caption.bold()).foregroundStyle(AtlasInk.gold)
                    .accessibilityIdentifier(original ? "jacket-embedded" : "jacket-generated")
                Image(uiImage: board).resizable().scaledToFit()
                    .shadow(color: .black.opacity(0.75), radius: 16, x: 9, y: 12)
                    .rotation3DEffect(.degrees(still ? 0 : angle), axis: (x: 0, y: 1, z: 0), perspective: 0.55)
                    .padding(.horizontal, 24).padding(.vertical, 10)
                    .gesture(DragGesture(minimumDistance: 5)
                        .onChanged { value in
                            if !still { angle = min(46, max(-46, Double(value.translation.width) / 3)) }
                        }
                        .onEnded { _ in
                            withAnimation(still ? nil : .spring(duration: 0.46)) { angle = 0 }
                        })
                    .accessibilityHidden(true)
                    .onAppear {
                        withAnimation(still ? nil : .easeOut(duration: 0.56)) { angle = 0 }
                    }
            } else { ProgressView().frame(maxHeight: .infinity) }
            Text(item.title).font(.title3.bold()).lineLimit(2).multilineTextAlignment(.center)
            Text(item.author).font(.subheadline).foregroundStyle(.secondary).lineLimit(1)
        }
        .padding(22).frame(maxWidth: .infinity, maxHeight: .infinity)
        .background(RadialGradient(colors: [item.jacketColor, .black], center: .center, startRadius: 5, endRadius: 430))
        .preferredColorScheme(.dark)
        .task(id: store.jacketRevision) {
            let jacket = BoundEdition.ownedJacket(item)
            original = jacket.original
            board = jacket.image
        }
    }
}

private struct RecycleList: View {
    @EnvironmentObject private var store: CollectionStore
    @Environment(\.accessibilityReduceMotion) private var reduced
    @AppStorage("desk.quiet") private var quiet = false
    @State private var purging: OwnedVolume?
    let forget: (OwnedVolume) -> Void

    var body: some View {
        List {
            Section {
                if store.index.bin.isEmpty {
                    ContentUnavailableView("回收站为空", systemImage: "trash")
                } else {
                    Button("全部恢复") {
                        store.recover(Set(store.index.bin.map(\.id)))
                    }.accessibilityIdentifier("restore-all")
                }
                if let message = store.message { Text(message).font(.caption).foregroundStyle(.cyan) }
            } footer: {
                Text("回收站保留本机副本，不会自动清空。原分类已删除时，图书恢复到待整理。")
            }
            ForEach(store.index.bin) { entry in
                let book = entry.book
                VStack(alignment: .leading, spacing: 4) {
                    Text(book.title).font(.headline)
                    Text(book.author + " · " + (store.index.groups.first { $0.id == book.group }?.name ?? "待整理"))
                        .font(.caption).foregroundStyle(.secondary)
                    HStack {
                        Button("恢复上架") { store.recover([book.id]) }
                            .accessibilityIdentifier("restore-" + book.id)
                        Spacer()
                        Button("永久删除", role: .destructive) { purging = book }.disabled(store.busy)
                    }.buttonStyle(.borderless).frame(minHeight: 44)
                }.transition(reduced || quiet ? .identity : .move(edge: .trailing).combined(with: .opacity))
            }
        }
        .animation(reduced || quiet ? nil : .easeOut(duration: 0.32), value: store.index.bin.map(\.id))
        .toolbar(.hidden, for: .navigationBar)
        .safeAreaInset(edge: .top, spacing: 0) { CollectionBack(title: "回收站") }
        .alert("永久删除本机副本？", isPresented: Binding(
            get: { purging != nil }, set: { if !$0 { purging = nil } }), presenting: purging) { book in
            Button("取消", role: .cancel) {}
            Button("永久删除", role: .destructive) {
                if store.purge(book) { forget(book) }
            }
        } message: { book in
            Text("《" + book.title + "》的本机副本、收藏和进度将被清除，无法撤销。原始来源文件不受影响。")
        }
    }
}
