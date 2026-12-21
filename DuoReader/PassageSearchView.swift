import SwiftUI

struct PassageSearchView: View {
    let read: (ReadingDestination) -> Void
    @EnvironmentObject private var store: CollectionStore
    @State private var query = ""
    @State private var matches: [CollectionPassages.Match] = []
    @State private var completed = ""
    @State private var waiting = false
    @State private var warning: String?
    @State private var attempt = 0
    @FocusState private var focused: Bool
    private var phrase: String { query.trimmingCharacters(in: .whitespacesAndNewlines) }
    private var request: String { "\(store.revision):\(attempt):" + phrase }

    var body: some View {
        VStack(spacing: 0) {
            TextField("输入原文，区分大小写", text: $query)
                .focused($focused).textFieldStyle(.roundedBorder)
                .textInputAutocapitalization(.never).autocorrectionDisabled()
                .submitLabel(.search).onSubmit { focused = false }
                .accessibilityIdentifier("passage-query").padding()
            List {
                if let warning {
                    Section {
                        Text(warning).accessibilityIdentifier("passage-warning")
                        Button("重新核对馆藏") { store.retryPassages(); attempt += 1 }.accessibilityIdentifier("passage-retry")
                    }
                }
                if store.index.volumes.isEmpty {
                    Text("个人藏书为空。请先导入 TXT 或 EPUB。")
                } else if phrase.isEmpty {
                    Text("搜索个人藏书的原文。查看上下文不会改变阅读进度。")
                } else if waiting || completed != request {
                    ProgressView("正在核对索引并检索…").accessibilityIdentifier("passage-pending")
                } else if matches.isEmpty && warning == nil {
                    Text("未找到匹配的原文").accessibilityIdentifier("passage-empty")
                } else if !matches.isEmpty {
                    Section("匹配段落 · 最多显示 100 段") {
                        ForEach(matches) { item in
                            if let book = store.index.volumes.first(where: { $0.storageKey == item.hit.book }) {
                                NavigationLink {
                                    PassageContext(match: item, title: book.title, read: read)
                                } label: {
                                    VStack(alignment: .leading, spacing: 6) {
                                        Text("\(book.title) · 第 \(item.hit.paragraph + 1) 段")
                                            .font(.headline)
                                        Text(highlighted(item)).font(.body)
                                    }.padding(.vertical, 5)
                                }.accessibilityIdentifier("passage-hit-\(item.hit.paragraph)")
                            }
                        }
                    }
                }
            }.scrollDismissesKeyboard(.immediately)
        }
        .navigationTitle("全文检索").navigationBarTitleDisplayMode(.inline)
        .task(id: request) {
            let term = phrase
            matches = []
            warning = nil
            waiting = false
            guard !term.isEmpty, !store.index.volumes.isEmpty else { return }
            waiting = true
            do {
                try await Task.sleep(for: .milliseconds(250))
                let (rows, failed) = try await store.searchPassages(term)
                try Task.checkCancellation()
                matches = rows
                if failed > 0 { warning = "有 \(failed) 册暂时无法索引，结果可能不完整。" }
            } catch {
                guard !Task.isCancelled else { return }
                warning = "暂时无法读取索引。请检查文件与可用空间。"
            }
            completed = request
            waiting = false
        }
    }
}

private func highlighted(_ item: CollectionPassages.Match) -> AttributedString {
    guard let range = Range(item.hit.selection, in: item.text) else { return AttributedString(item.text) }
    var span = AttributedString(String(item.text[range]))
    span.backgroundColor = Color.yellow
    span.foregroundColor = Color.black
    var result = AttributedString(String(item.text[..<range.lowerBound]))
    result.append(span)
    result.append(AttributedString(String(item.text[range.upperBound...])))
    return result
}

private struct PassageContext: View {
    @EnvironmentObject private var store: CollectionStore
    let match: CollectionPassages.Match
    let title: String
    let read: (ReadingDestination) -> Void
    @State private var opening = false
    @State private var lines: [Int: String] = [:]
    @State private var failed = false
    var body: some View {
        Group {
            if failed {
                ContentUnavailableView("原文暂不可用", systemImage: "doc.badge.ellipsis",
                    description: Text("请返回检索页核对书籍版本或重新检索。"))
            } else if lines.isEmpty {
                ProgressView("核对原文…")
            } else {
                ScrollViewReader { reader in
                  ScrollView {
                    VStack(alignment: .leading, spacing: 18) {
                        ForEach(lines.keys.sorted(), id: \.self) { i in
                            VStack(alignment: .leading, spacing: 5) {
                                Text("第 \(i + 1) 段").font(.caption).foregroundStyle(.secondary)
                                if i == match.hit.paragraph {
                                    Text(highlighted(match)).accessibilityIdentifier("passage-original-\(i)")
                                } else {
                                    Text(lines[i] ?? "")
                                }
                            }.id(i)
                        }
                    }.lineSpacing(6).padding()
                  }.onAppear { reader.scrollTo(match.hit.paragraph, anchor: .center) }
                }
            }
        }
        .safeAreaInset(edge: .bottom) {
            if !failed && !lines.isEmpty {
                Button("在书中查看") { opening = true }
                    .buttonStyle(.borderedProminent).disabled(opening)
                    .accessibilityIdentifier("passage-read").padding(.vertical, 6)
            }
        }
        .task(id: opening) {
            guard opening else { return }
            defer { opening = false }
            do {
                let checked = try await store.originalPassage(match)
                try Task.checkCancellation()
                guard checked == lines else { failed = true; return }
                read(ReadingDestination(address: PageAddress(book: match.hit.book, page: match.hit.paragraph),
                                        quote: match.text))
            } catch { if !Task.isCancelled { failed = true } }
        }
        .navigationTitle(title).navigationBarTitleDisplayMode(.inline)
        .task(id: store.revision) {
            lines = [:]
            failed = false
            do {
                let original = try await store.originalPassage(match)
                try Task.checkCancellation()
                lines = original
                #if targetEnvironment(simulator)
                if ProcessInfo.processInfo.arguments.contains("-passageUI") {
                    let key = match.hit.book
                    let record = ReadingRecord.load(key: key, count: 64, store: .standard)
                    precondition(record.page == 7 && record.notes[7]?.text == "旧批注" &&
                                 UserDefaults.standard.integer(forKey: key + ".paragraph") == 7)
                    ArchiveAudit.record("F03-original-\(match.hit.paragraph)-\(match.hit.selection.location)-preserved")
                }
                #endif
            } catch {
                if !Task.isCancelled { failed = true }
            }
        }
    }
}
