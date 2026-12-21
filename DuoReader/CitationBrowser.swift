import SwiftUI

extension CitationReview.Relation {
    var caption: String {
        switch self {
        case .alias: return "可能是同义词"
        case .distinguish: return "同名，含义可能不同"
        case .translation: return "可能是互译词"
        }
    }
}

struct CitationBrowser: View {
    typealias Pair = CitationReview.Suggestion
    @ObservedObject var store: CollectionStore
    @Environment(\.dismiss) private var dismiss
    @Environment(\.scenePhase) private var phase

    private enum Page: Hashable {
        case list
        case review(Pair)
        case source(Pair, Bool)
        var pair: Pair? {
            switch self {
            case .list: return nil
            case let .review(p), let .source(p, _): return p
            }
        }
    }
    private struct Request: Equatable {
        let page: Page
        let volumes: [OwnedVolume]
        let active: Bool
    }
    @State private var page = Page.list
    @State private var loaded: Request?
    @State private var rows = [Pair]()

    private struct Choice: Identifiable {
        let id = UUID()
        let pair: Pair
        let confirm: Bool
    }
    @State private var confirmed: Bool?
    @State private var choice: Choice?
    @State private var write: Task<Void, Never>?
    @State private var decisionError: String?

    var body: some View {
        let request = Request(page: page, volumes: store.index.volumes, active: phase == .active)
        NavigationStack {
            Group {
                if !request.active || loaded != request {
                    ProgressView("正在核对两侧原件")
                } else if page == .list {
                    suggestions
                } else if let pair = rows.first {
                    if case let .source(_, left) = page {
                        source(left ? pair.left : pair.right)
                    } else {
                        review(pair)
                    }
                } else {
                    ContentUnavailableView("无法核对两侧出处", systemImage: "book.closed",
                        description: Text("原件、馆藏或摘录版本已变动。请返回建议列表重新核对。"))
                }
            }
            .navigationTitle(page == .list ? "词义建议" : (isSource ? "原句出处" : "建议依据"))
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                if page != .list {
                    ToolbarItem(placement: .cancellationAction) {
                        Button("返回") {
                            if case let .source(pair, _) = page { page = .review(pair) }
                            else { page = .list }
                        }.accessibilityIdentifier("citation-back")
                    }
                }
                ToolbarItem(placement: .confirmationAction) {
                    Button("完成") { dismiss() }.accessibilityIdentifier("citation-close")
                }
            }
        }
        .disabled(write != nil)
        .interactiveDismissDisabled(write != nil)
        .alert(item: $choice) { action in
            Alert(title: Text(action.confirm ? "确认这条建议？" : "撤销这条确认？"),
                  message: Text(action.confirm
                    ? "仅在本机记录对这两条原句的判断，不会合并词条或改变阅读进度。"
                    : "移除本机的确认记录。建议仍可查看，两侧摘录和批注会保留。"),
                  primaryButton: .default(Text(action.confirm ? "确认建议" : "撤销确认")) { apply(action) },
                  secondaryButton: .cancel(Text("取消")))
        }
        .onDisappear { write?.cancel() }
        .task(id: request) {
            write?.cancel()
            choice = nil
            confirmed = nil
            decisionError = nil
            loaded = nil
            rows = []
            guard request.active else { return }
            if case let .review(pair) = request.page {
                do {
                    let value = try await store.citationConfirmed(pair)
                    guard !Task.isCancelled else { return }
                    confirmed = value
                    rows = [pair]
                } catch CollectionStore.CitationDecisionError.unavailable {
                    guard !Task.isCancelled else { return }
                    rows = []
                } catch {
                    guard !Task.isCancelled else { return }
                    decisionError = "无法读取本机确认记录。请稍后重新打开建议。"
                    rows = [pair]
                }
            } else {
                let verified = await CitationReview.review(in: store, matching: request.page.pair)
                guard !Task.isCancelled else { return }
                rows = verified
            }
            loaded = request
        }
    }

    private func apply(_ action: Choice) {
        guard page == .review(action.pair), phase == .active,
              confirmed == !action.confirm, write == nil else { return }
        write = Task { @MainActor in
            defer { write = nil }
            do {
                try await store.setCitationConfirmed(action.confirm, for: action.pair)
                guard !Task.isCancelled else { return }
                confirmed = action.confirm
                decisionError = nil
            } catch CollectionStore.CitationDecisionError.unavailable {
                guard !Task.isCancelled else { return }
                confirmed = nil
                rows = []
            } catch {
                guard !Task.isCancelled else { return }
                confirmed = nil
                decisionError = "无法保存本机确认记录。请重新打开建议核对。"
            }
        }
    }

    private var isSource: Bool {
        if case .source = page { return true }
        return false
    }

    @ViewBuilder private var suggestions: some View {
        if rows.isEmpty {
            ContentUnavailableView("暂无可核对的建议", systemImage: "books.vertical",
                description: Text("两本在馆书都需要有版本可核对的完整摘录或批注原句。"))
        } else {
            List {
                Section {
                    ForEach(rows, id: \.self) { pair in
                        Button { page = .review(pair) } label: {
                            VStack(alignment: .leading, spacing: 6) {
                                Text(pair.relation.caption).font(.headline)
                                Text("《\(pair.left.title)》与《\(pair.right.title)》")
                                    .font(.subheadline).foregroundStyle(.secondary)
                                Text("第 \(pair.left.paragraph + 1) 段 · 第 \(pair.right.paragraph + 1) 段")
                                    .font(.caption).foregroundStyle(.secondary)
                            }.padding(.vertical, 4)
                        }.accessibilityIdentifier("citation-pair")
                    }
                } footer: { Text("仅供对照原句。查看建议不会合并词条或改变阅读进度。") }
            }
        }
    }

    private func review(_ pair: Pair) -> some View {
        List {
            Section {
                Text(pair.relation.caption).font(.headline)
                if let decisionError {
                    Text(decisionError).foregroundStyle(.secondary)
                } else if let confirmed {
                    HStack {
                        Label(confirmed ? "已确认" : "未确认", systemImage: confirmed ? "checkmark.circle.fill" : "circle")
                            .font(.subheadline)
                            .accessibilityIdentifier(confirmed ? "decision-yes" : "decision-no")
                        Spacer()
                        Button(confirmed ? "撤销确认" : "确认建议") {
                            choice = Choice(pair: pair, confirm: !confirmed)
                        }
                        .buttonStyle(.bordered)
                        .accessibilityIdentifier(confirmed ? "decision-revoke" : "decision-confirm")
                    }
                }
            }
            ForEach([true, false], id: \.self) { left in
                let side = left ? pair.left : pair.right
                Section("《\(side.title)》 · 第 \(side.paragraph + 1) 段") {
                    Text(side.sentence).font(.system(.body, design: .serif)).accessibilityIdentifier(left ? "quote-left" : "quote-right")
                    Button("查看出处") { page = .source(pair, left) }
                        .accessibilityIdentifier(left ? "source-left" : "source-right")
                }
            }
        }
    }

    private func source(_ side: CitationReview.Evidence) -> some View {
        List {
            Section {
                Text("《\(side.title)》").font(.headline).accessibilityIdentifier("citation-book")
                Text("第 \(side.paragraph + 1) 段").foregroundStyle(.secondary)
                Text(side.sentence).font(.system(.title3, design: .serif)).lineSpacing(6)
                    .accessibilityIdentifier("citation-original")
            }
            Section("采集版本") {
                Text(side.revision).font(.system(.footnote, design: .monospaced)).textSelection(.enabled)
                Label("已与馆内原件核对", systemImage: "checkmark.circle").foregroundStyle(.secondary)
            }
        }
    }
}
