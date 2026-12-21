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
    let atlas: KnowledgeMap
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
        var grouping = false
    }
    @State private var confirmed: Bool?
    @State private var grouped = false
    @State private var preview = [AtlasPresentation.Group]()
    @State private var conflict = false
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
                        Self.source(left ? pair.left : pair.right)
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
            if action.grouping {
                let label = action.confirm ? groupLabel(action.pair) : "撤销分组"
                return Alert(title: Text(label + "？"),
                             message: Text(action.confirm
                                ? "仅改变星图中这两条出处的展示分组。原词条、原句和书籍均保留。"
                                : "恢复原来的展示分组，保留建议确认和原始出处。"),
                             primaryButton: .default(Text(label)) { apply(action) },
                             secondaryButton: .cancel(Text("取消")))
            }
            return Alert(title: Text(action.confirm ? "确认这条建议？" : "撤销这条确认？"),
                  message: Text(action.confirm
                    ? "仅在本机记录对这两条原句的判断，不会合并词条或改变阅读进度。"
                    : "移除本机的确认记录及该建议的手动分组。两侧摘录和批注会保留。"),
                  primaryButton: .default(Text(action.confirm ? "确认建议" : "撤销确认")) { apply(action) },
                  secondaryButton: .cancel(Text("取消")))
        }
        .onDisappear { write?.cancel() }
        .task(id: request) {
            write?.cancel()
            choice = nil
            confirmed = nil
            grouped = false
            preview = []
            conflict = false
            decisionError = nil
            loaded = nil
            rows = []
            guard request.active else { return }
            if case let .review(pair) = request.page {
                do {
                    let key = try await store.checkedDecision(pair)
                    guard !Task.isCancelled else { return }
                    let record = try store.readCitationDecisions().first { $0.basis == key }
                    confirmed = record != nil
                    grouped = record?.display != nil
                    var projection = AtlasPresentation(atlas)
                    if projection.project(pair) {
                        preview = projection.groups.filter { $0.manual == pair }
                    }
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
              write == nil else { return }
        if action.grouping {
            guard confirmed == true, grouped != action.confirm else { return }
        } else if confirmed == action.confirm || confirmed == nil { return }
        write = Task { @MainActor in
            defer { write = nil }
            do {
                if action.grouping {
                    let change = action.confirm ? AtlasDisplayAction.allowed(for: action.pair.relation) : nil
                    try await store.setAtlasDisplay(change, for: action.pair, in: atlas)
                    guard !Task.isCancelled else { return }
                    grouped = action.confirm
                } else {
                    try await store.setCitationConfirmed(action.confirm, for: action.pair)
                    guard !Task.isCancelled else { return }
                    confirmed = action.confirm
                    grouped = false
                }
                conflict = false
                decisionError = nil
            } catch CollectionStore.CitationDecisionError.conflict {
                guard !Task.isCancelled else { return }
                conflict = true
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

    private func groupLabel(_ pair: Pair) -> String {
        pair.relation == .distinguish ? "分开显示" : "归并显示"
    }

    @ViewBuilder private func original(_ pair: Pair, left: Bool) -> some View {
        let side = left ? pair.left : pair.right
        Text("《\(side.title)》 · 第 \(side.paragraph + 1) 段")
            .font(.caption).foregroundStyle(.secondary)
        Text(side.sentence).font(.system(.body, design: .serif))
            .accessibilityIdentifier(left ? "quote-left" : "quote-right")
        Button("查看出处") { page = .source(pair, left) }
            .accessibilityIdentifier(left ? "source-left" : "source-right")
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
                    if confirmed && (grouped || !preview.isEmpty) {
                        Button(grouped ? "撤销分组" : groupLabel(pair)) {
                            choice = Choice(pair: pair, confirm: !grouped, grouping: true)
                        }
                        .accessibilityIdentifier(grouped ? "group-undo" : "group-apply")
                    }
                    if conflict {
                        Text("出处与已有分组冲突。原分组已保留，请先撤销冲突的分组。")
                            .font(.footnote).foregroundStyle(.secondary)
                    }
                }
            }
            if grouped && !preview.isEmpty {
                ForEach(preview.indices, id: \.self) { i in
                    let members = preview[i].members
                    let heading = members.count == 1 ? "分组 \(i + 1) · \(members[0].term)"
                        : "同组 · " + members.map(\.term).joined(separator: " / ")
                    Section {
                        ForEach(members, id: \.passage.address) { member in
                            original(pair, left: member.passage.address.book == pair.left.key)
                        }
                    } header: {
                        Text(heading).textCase(nil).accessibilityIdentifier("manual-group-\(i)")
                    }
                }
            } else {
                Section("原句一") { original(pair, left: true) }
                Section("原句二") { original(pair, left: false) }
            }
        }
    }

    static func source(_ side: CitationReview.Evidence) -> some View {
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
