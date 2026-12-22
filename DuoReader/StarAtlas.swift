import SwiftUI

struct ReadingDestination: Equatable {
    let address: PageAddress
    let quote: String
}

struct StarAtlas: View {
    struct Companion {
        let source: ReadingSource
        let mode: Binding<ReadingMode>
        let pulse: StudyPulse?
        let compose: () -> Void
        let close: () -> Void
    }

    private let citationStore: CollectionStore?
    @State private var showCitations = false
    private let companion: Companion?
    private let evidence: ChapterEvidence?
    private let palette: AtlasPalette
    private enum Tab: String, CaseIterable {
        case sky = "星图", excerpts = "要点", notes = "我的笔记"
    }
    @State private var sources: [ReadingSource]
    @State private var graph: KnowledgeMap
    @State private var tab: Tab = .sky
    @State private var selection = 0
    @State private var offset = 0
    @State private var partnerIndex: Int?
    @State private var showCard = false
    @State private var showIndex = false
    @State private var topicFilter: String?
    @State private var trail = [AtlasFocus]()
    private let closeLeaf: (() -> Void)?
    @State private var whole = false
    @State private var confirmScope = false
    private struct Draft: Identifiable {
        let hit: KnowledgeMap.Passage
        let sentence: String
        let subject: String?
        var id: String { hit.id }
    }
    @State private var editing: Draft?
    @Environment(\.dismiss) private var dismiss
    private let save: (PageAddress, ReadingAnnotation) -> Void
    private let open: (ReadingDestination) -> Void

    init(sources: [ReadingSource], graph: KnowledgeMap, citationStore: CollectionStore? = nil, companion: Companion? = nil, evidence: ChapterEvidence? = nil, paper: PaperTone? = nil, closeLeaf: (() -> Void)? = nil,
         save: @escaping (PageAddress, ReadingAnnotation) -> Void,
         open: @escaping (ReadingDestination) -> Void) {
        self.citationStore = citationStore
        self.companion = companion
        self.closeLeaf = closeLeaf
        self.evidence = evidence
        self.palette = AtlasPalette(paper: paper)
        if let evidence, let i = evidence.entries.firstIndex(where: { $0.first != $0.last }),
           let topic = graph.topics.firstIndex(where: { $0.sources.contains { $0.address.page == i } }),
           let item = graph.topics[topic].sources.firstIndex(where: { $0.address.page == i }) {
            _selection = State(initialValue: topic)
            _offset = State(initialValue: item)
        }
        _tab = State(initialValue: companion?.mode.wrappedValue == .notes ? .notes : .sky)
        _sources = State(initialValue: sources)
        _graph = State(initialValue: graph)
        self.save = save
        self.open = open
    }

    private func close() {
        if let closeLeaf { closeLeaf() }
        else if let companion { companion.close() } else { dismiss() }
    }

    private var individual: Bool { sources.count == 1 }
    private var hasUnseen: Bool {
        guard individual, let source = sources.first else { return false }
        return source.record.seen.count < source.text.pages.count
    }
    private var title: String {
        if individual { return sources.first?.title ?? "" }
        return "我的藏书"
    }

    @Environment(\.self) private var system
    private var useBar: Bool {
        guard companion == nil, closeLeaf == nil, evidence == nil else { return false }
        if #available(iOS 27.1, *) { return system.toolbarVerticalEdge != nil }
        return false
    }

    var body: some View {
        if useBar {
            NavigationStack {
                atlasBody.navigationBarTitleDisplayMode(.inline)
                    .toolbar {
                        DuoBarItem(placement: .topBarLeading) {
                            Button(action: close) { Image(systemName: "xmark").frame(width: 44, height: 44).contentShape(Rectangle()) }
                                .accessibilityLabel("关闭星图").accessibilityIdentifier("atlas-close")
                        }
                        if hasUnseen {
                            DuoBarItem(placement: .topBarTrailing) {
                                Button {
                                    if whole { refresh(all: false) } else { confirmScope = true }
                                } label: {
                                    Image(systemName: whole ? "book.closed" : "book").frame(width: 44, height: 44).contentShape(Rectangle())
                                }.accessibilityLabel(whole ? "仅已翻页" : "全书")
                            }
                        }
                        DuoBarItem(placement: .bottomBar) { tabButton(.sky, "sparkles") }
                        DuoBarItem(placement: .bottomBar) { tabButton(.excerpts, "text.quote") }
                        DuoBarItem(placement: .bottomBar) { tabButton(.notes, "note.text") }
                    }
            }
        } else { atlasBody }
    }

    private func tabButton(_ item: Tab, _ symbol: String) -> some View {
        Button { tab = item } label: {
            Image(systemName: symbol).frame(width: 44, height: 44).contentShape(Rectangle())
                .background(tab == item ? palette.ice.opacity(0.18) : .clear, in: Circle())
        }
        .accessibilityLabel(item.rawValue).accessibilityIdentifier("atlas-\(item.rawValue)")
        .accessibilityAddTraits(tab == item ? .isSelected : [])
    }

    private var atlasBody: some View {
        GeometryReader { geo in
            let wide = geo.size.width > geo.size.height
            VStack(spacing: 0) {
                header
                if !useBar { tabs }
                if graph.passages.isEmpty {
                    emptyLibrary
                } else {
                    switch tab {
                    case .sky:
                        if let partnerIndex, graph.topics.indices.contains(selection),
                           graph.topics[selection].sources.count > 1 {
                            let topic = graph.topics[selection]
                            let first = min(offset, topic.sources.count - 1)
                            let other = topic.sources.indices.contains(partnerIndex) && partnerIndex != first
                                ? partnerIndex : (first + 1) % topic.sources.count
                            checkedTopic(topic.name, [topic.sources[first], topic.sources[other]], comparing: true) {
                                pairedSources(topic, other: other, wide: wide)
                            }
                        } else {
                            chart(size: geo.size, wide: wide)
                        }
                    case .excerpts: excerpts
                    case .notes: notes
                    }
                }
            }
            .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .top)
        }
        .background {
            if companion != nil || closeLeaf != nil { Color.clear }
            else if let paper = palette.paper { BookPaper(tone: paper).ignoresSafeArea() }
            else { AtlasInk.night.ignoresSafeArea() }
        }
        .foregroundStyle(palette.text)
        .preferredColorScheme(companion == nil ? (palette.printed ? .light : .dark) : nil)
        .onChange(of: companion?.mode.wrappedValue) {
            if companion?.mode.wrappedValue == .notes { tab = .notes }
            else if companion?.mode.wrappedValue == .atlas && tab == .notes { tab = .sky }
        }
        .onChange(of: tab) {
            partnerIndex = nil
            companion?.mode.wrappedValue = tab == .notes ? .notes : .atlas
        }
        .onChange(of: companion?.pulse?.id) {
            guard let companion, let pulse = companion.pulse,
                  let topic = graph.topics.firstIndex(where: { $0.name == pulse.term }) else { return }
            partnerIndex = nil
            selection = topic
            offset = graph.topics[topic].sources.firstIndex {
                $0.address.page == companion.source.record.page
            } ?? 0
        }
        .onChange(of: companion?.source.record) {
            guard let companion else { return }
            let name = graph.topics.indices.contains(selection) ? graph.topics[selection].name : nil
            sources = [companion.source]
            let address = PageAddress(book: companion.source.key, page: companion.source.record.page)
            refresh(all: whole, term: name, address: address)
        }
        .statusBarHidden(companion != nil || closeLeaf != nil)
        .alert("查看全书内容？", isPresented: $confirmScope) {
            Button("仅看已翻页", role: .cancel) {}
            Button("显示全书") { refresh(all: true) }
        } message: {
            Text("将显示尚未翻到的情节和要点，不会改变阅读进度。")
        }
        .sheet(isPresented: $showCitations) {
            if let citationStore { CitationBrowser(store: citationStore, atlas: graph) }
        }
        .sheet(isPresented: $showIndex) {
            TopicDirectory(topics: graph.index, store: citationStore) { name in
                enterGroup(name)
                partnerIndex = nil
                tab = .sky
                showIndex = false
            }
        }
        .sheet(item: $editing) { draft in
            let hit = draft.hit
            ReadingNote(title: hit.book, page: hit.address.page, unit: hit.address.book.hasPrefix("owned.") ? "段" : "页",
                        passage: draft.sentence, initial: hit.note, starred: hit.important) { text, star, quote in
                let annotation = ReadingAnnotation(text: text, important: star, quote: quote, subject: draft.subject)
                let topic = graph.topics.indices.contains(selection) ? graph.topics[selection].name : nil
                guard let i = sources.firstIndex(where: { $0.key == hit.address.book }) else { return }
                sources[i].record.annotate(hit.address.page, annotation)
                save(hit.address, annotation)
                refresh(all: whole, term: topic, address: hit.address)
            }
        }
    }

    private func refresh(all: Bool, term: String? = nil, address: PageAddress? = nil) {
        partnerIndex = nil
        var new = KnowledgeMap(sources, includeUnseen: all)
        if let topicFilter { new.focus(on: topicFilter) }
        let index = new.topics.firstIndex { $0.name == term } ?? 0
        selection = index
        if new.topics.indices.contains(index) {
            offset = new.topics[index].sources.firstIndex { $0.address == address } ?? 0
        } else { offset = 0 }
        graph = new
        whole = all
    }

    private var currentFocus: AtlasFocus? {
        guard graph.topics.indices.contains(selection) else { return nil }
        let topic = graph.topics[selection]
        guard topic.sources.indices.contains(offset) else { return nil }
        return AtlasFocus(root: topicFilter, topic: topic.name, address: topic.sources[offset].address)
    }

    private func enterGroup(_ name: String?, fromNode: Bool = false) {
        let prior = currentFocus
        if citationStore != nil, let prior {
            if name == nil, let global = trail.first {
                trail.removeAll()
                restore(global)
                return
            }
            if name != nil && name != prior.root { trail.append(prior) }
        }
        let previous = graph.topics.indices.contains(selection) ? graph.topics[selection].sources : []
        topicFilter = name
        graph.focus(on: name)
        selection = 0
        offset = 0
        guard let prior, let next = graph.topics.first else { return }
        if let same = next.sources.firstIndex(where: { $0.address == prior.address }) {
            offset = same
        } else if fromNode, let shared = next.sources.firstIndex(where: { candidate in
            previous.contains { $0.address == candidate.address }
        }) {
            offset = shared
        }
    }

    private func restore(_ focus: AtlasFocus) {
        partnerIndex = nil
        topicFilter = focus.root
        graph.focus(on: focus.root)
        guard let index = graph.topics.firstIndex(where: { $0.name == focus.topic }),
              let source = graph.topics[index].sources.firstIndex(where: { $0.address == focus.address }) else {
            selection = -1
            offset = 0
            return
        }
        selection = index
        offset = source
    }

    @ViewBuilder private func checkedTopic<C: View>(_ name: String, _ hits: [KnowledgeMap.Passage],
                                                     comparing: Bool = false, @ViewBuilder content: @escaping () -> C) -> some View {
        if let citationStore, hits.contains(where: { $0.address.book.hasPrefix("owned.") }) {
            AtlasTopicCheck(store: citationStore, sources: sources, hits: hits, topic: name,
                            root: topicFilter, leavePair: comparing ? { partnerIndex = nil } : nil,
                            content: content)
        } else {
            content()
        }
    }

    private var header: some View {
        HStack(spacing: 12) {
            if tab == .sky, let previous = trail.last, partnerIndex == nil {
                Button {
                    if let saved = trail.popLast() { restore(saved) }
                } label: {
                    Label(previous.root.map { "返回「" + $0 + "」" } ?? "返回全馆", systemImage: "chevron.backward")
                        .font(.headline).lineLimit(1).frame(minHeight: 44)
                }
                .foregroundStyle(palette.ice)
                .accessibilityIdentifier("atlas-focus-back")
            } else {
                VStack(alignment: .leading, spacing: 4) {
                    Text(companion != nil && tab == .notes ? "对照笔记" : "知识星图").font(.system(size: 24, weight: .semibold, design: .serif))
                        .accessibilityIdentifier("atlas-title")
                    Text(evidence == nil ? "\(title)  ·  \(whole ? "全书" : "已翻阅") \(graph.passages.count) 页" : "\(title)  ·  已翻阅原句 \(graph.passages.count) 条")
                        .foregroundStyle(palette.silver).font(.caption).lineLimit(1)
                        .accessibilityIdentifier("atlas-scope")
                }
            }
            Spacer(minLength: 0)
            if citationStore != nil {
                Button { showCitations = true } label: {
                    Image(systemName: "quote.bubble").frame(width: 44, height: 44).contentShape(Rectangle())
                }
                .accessibilityLabel("词义建议").accessibilityIdentifier("atlas-citations")
            }
            if (sources.count > 1 && !graph.index.isEmpty) || citationStore?.index.volumes.isEmpty == false {
                Button { showIndex = true } label: {
                    Image(systemName: "list.bullet.indent")
                        .frame(width: 44, height: 44).contentShape(Rectangle())
                }
                .accessibilityLabel("主题索引").accessibilityIdentifier("topic-index")
            }
            if !useBar && hasUnseen {
                Button(whole ? "仅已翻页" : "全书") {
                    if whole { refresh(all: false) } else { confirmScope = true }
                }.font(.subheadline).foregroundStyle(palette.ice).frame(minHeight: 44)
            }
            if !useBar { Button { close() } label: {
                Image(systemName: "xmark").frame(width: 44, height: 44).contentShape(Rectangle())
                    .background(palette.text.opacity(0.08), in: Circle())
            }.accessibilityLabel(companion == nil ? "关闭星图" : "恢复全屏双页").accessibilityIdentifier("atlas-close") }
        }
        .padding(.horizontal, 18).padding(.vertical, 8)
    }

    private var tabs: some View {
        HStack(spacing: 4) {
            ForEach(Tab.allCases.filter { evidence == nil || $0 != .notes }, id: \.self) { item in
                Button { tab = item } label: {
                    let ink = item == .notes ? palette.gold : palette.ice
                    Text(item.rawValue)
                        .font(.system(size: 15, weight: tab == item ? .semibold : .regular))
                        .foregroundStyle(tab == item ? ink : palette.silver)
                        .frame(maxWidth: .infinity, minHeight: 44)
                        .background(tab == item ? ink.opacity(0.12) : .clear, in: Capsule())
                        .contentShape(Rectangle())
                }
                .accessibilityIdentifier("atlas-\(item.rawValue)")
                .accessibilityAddTraits(tab == item ? .isSelected : [])
            }
        }
        .padding(3).background(palette.text.opacity(0.045), in: Capsule())
        .padding(.horizontal, 16)
    }

    private var emptyLibrary: some View {
        VStack(spacing: 16) {
            Image(systemName: "sparkles").font(.largeTitle).foregroundStyle(palette.gold)
            Text("从第一颗星开始").font(.title2)
            Text("翻开一本书，读过的主题会在这里相遇。")
                .foregroundStyle(palette.silver).multilineTextAlignment(.center)
            Button(evidence == nil ? "返回选书" : "继续阅读") { close() }.buttonStyle(.bordered)
        }.padding().frame(maxWidth: .infinity, maxHeight: .infinity)
    }

    @ViewBuilder private func chart(size: CGSize, wide: Bool) -> some View {
        if graph.topics.indices.contains(selection) {
            let layout = wide ? AnyLayout(HStackLayout(spacing: 0)) : AnyLayout(VStackLayout(spacing: 0))
            let h = max(230, size.height - 332)
            let content = layout {
                VStack(spacing: 0) {
                    Constellation(graph: graph, active: selection, palette: palette, sentenceCount: evidence != nil, currentPage: companion?.source.record.page) { i in
                        if citationStore != nil, topicFilter != nil {
                            if i != selection { enterGroup(graph.topics[i].name, fromNode: true) }
                        } else {
                            selection = i
                            offset = 0
                        }
                    }
                    .frame(minHeight: 220)
                    HStack(spacing: 13) {
                        ForEach([0, 2, 3], id: \.self) { p in
                            Label(AtlasInk.label(p), systemImage: AtlasInk.symbol(p))
                                .foregroundStyle(p >= 2 ? palette.gold : palette.ice)
                        }
                        Text(evidence == nil ? "连线 · 同页" : "连线 · 同句").foregroundStyle(palette.silver)
                    }.font(.caption2).padding(.vertical, 6)
                }
                .frame(height: wide ? nil : h)
                .frame(maxWidth: .infinity)
                topicEvidence(graph.topics[selection])
                    .frame(width: wide ? min(390, size.width * 0.43) : nil)
            }
            if wide {
                ScrollView { content.frame(minHeight: max(270, size.height - 125)) }
            } else {
                ScrollView { content }
            }
        } else if selection < 0 {
            Text("此处暂无可核对的原文").accessibilityIdentifier("topic-unavailable")
        } else {
            excerpts
        }
    }

    private func sourceTitle(_ hit: KnowledgeMap.Passage) -> some View {
        HStack(spacing: 6) {
            let unit = hit.address.book.hasPrefix("owned.") ? "段" : "页"
            let label = evidence?.entries[hit.address.page].label ?? "第 \(hit.address.page + 1) \(unit)"
            Text("《\(hit.book)》 · \(label)")
            if hit.bookmarked { Image(systemName: "bookmark.fill") }
        }
        .font(.caption).foregroundStyle(palette.ice).lineLimit(1)
    }

    @ViewBuilder private func topicEvidence(_ topic: KnowledgeMap.Topic) -> some View {
        let count = topic.sources.count
        let i = min(offset, count - 1)
        let hit = topic.sources[i]
        let quote = hit.quote(for: topic.name)
        VStack(alignment: .leading, spacing: 8) {
            HStack(spacing: 6) {
                Text(topic.name).font(.title3.bold()).lineLimit(1).minimumScaleFactor(0.68).accessibilityIdentifier("selected-topic")
                if topic.crossesBooks {
                    Text("跨书").font(.caption).foregroundStyle(palette.gold)
                }
                Spacer(minLength: 0)
                if count > 1 {
                    Button("对照") { partnerIndex = topic.comparison(to: i) }
                        .font(.subheadline.weight(.medium)).foregroundStyle(palette.ice)
                        .frame(minWidth: 44, minHeight: 44)
                        .accessibilityIdentifier("pair-sources")
                    Button { offset = (i + count - 1) % count } label: {
                        Image(systemName: "chevron.left").frame(width: 44, height: 44).contentShape(Rectangle())
                    }.accessibilityLabel("上一处")
                    Text("\(i+1) / \(count)").font(.caption).monospacedDigit()
                    Button { offset = (i + 1) % count } label: {
                        Image(systemName: "chevron.right").frame(width: 44, height: 44).contentShape(Rectangle())
                    }.accessibilityLabel("下一处").accessibilityIdentifier("atlas-next")
                }
            }
            checkedTopic(topic.name, [hit]) {
                if hit.priority(for: topic.name) >= 2 { personal(hit, compact: true) }
                sourceTitle(hit)
                Text(quote).font(.system(size: 15, design: .serif))
                    .lineSpacing(3).foregroundStyle(palette.printed ? palette.text : palette.silver).lineLimit(3)
                    .accessibilityIdentifier("atlas-topic-quote")
                actions(hit, quote, subject: topic.name)
            }
        }
        .padding(.horizontal, 16).padding(.vertical, 10)
        .background(palette.text.opacity(0.055), in: RoundedRectangle(cornerRadius: 20))
        .overlay(RoundedRectangle(cornerRadius: 20).stroke(palette.ice.opacity(0.16)))
        .padding(.horizontal, 14).padding(.vertical, 5)
    }

    private func pairedSources(_ topic: KnowledgeMap.Topic, other: Int, wide: Bool) -> some View {
        let count = topic.sources.count
        let first = min(offset, count - 1)
        let second = other < count && other != first ? other : (first + 1) % count
        let slots = wide ? AnyLayout(HStackLayout(alignment: .top, spacing: 12))
                         : AnyLayout(VStackLayout(spacing: 12))
        return ScrollView {
            VStack(spacing: 12) {
                HStack {
                    Button("返回星图") { partnerIndex = nil }
                        .accessibilityIdentifier("end-pair")
                    Spacer()
                    Text(topic.name).font(.system(.headline, design: .serif))
                    Spacer()
                    if count > 2 {
                        Button("换一处") {
                            let next = (second + 1) % count
                            partnerIndex = next == first ? (next + 1) % count : next
                        }.accessibilityIdentifier("change-source")
                    }
                }.foregroundStyle(palette.ice).frame(minHeight: 44)
                Button { showCard = true } label: {
                    Label("对照摘记", systemImage: "text.book.closed")
                        .frame(maxWidth: .infinity, minHeight: 44)
                        .background(palette.gold.opacity(0.09), in: RoundedRectangle(cornerRadius: 10))
                }
                .foregroundStyle(palette.gold)
                .accessibilityIdentifier("atlas-card")
                .sheet(isPresented: $showCard) {
                    AtlasCard(topic: topic.name, left: topic.sources[first], right: topic.sources[second],
                              sources: sources, store: citationStore)
                        .id([topic.name, topic.sources[first].id, topic.sources[second].id,
                             Data(topic.sources[first].quote(for: topic.name).utf8).base64EncodedString(),
                             Data(topic.sources[second].quote(for: topic.name).utf8).base64EncodedString()])
                }
                slots {
                    ForEach([first, second], id: \.self) { index in
                        let hit = topic.sources[index]
                        let quote = hit.quote(for: topic.name)
                        VStack(alignment: .leading, spacing: 12) {
                            sourceTitle(hit)
                            Text(quote).font(.system(.body, design: .serif))
                                .lineSpacing(5).fixedSize(horizontal: false, vertical: true)
                            actions(hit, quote, subject: topic.name)
                        }
                        .frame(maxWidth: .infinity, alignment: .leading)
                        .padding(14)
                        .background(palette.ice.opacity(0.055), in: RoundedRectangle(cornerRadius: 14))
                    }
                }
            }.padding(.horizontal, 16).padding(.bottom, 12)
        }
    }

    private func actions(_ hit: KnowledgeMap.Passage, _ quote: String, subject: String? = nil) -> some View {
        HStack {
            if evidence == nil {
                Button {
                    let term = subject ?? hit.subjects.first { quote.contains($0) } ?? hit.subjects.first
                    editing = Draft(hit: hit, sentence: hit.note.isEmpty ? quote : hit.original,
                                    subject: hit.annotation?.subject ?? term)
                } label: {
                    Label(hit.note.isEmpty ? "写笔记" : "编辑笔记", systemImage: "square.and.pencil")
                        .foregroundStyle(palette.gold).frame(minHeight: 44)
                }
                .accessibilityIdentifier("write-\(hit.address.page + 1)")
            }
            Spacer()
            Button { open(ReadingDestination(address: hit.address, quote: quote)) } label: {
                Label("回到原文", systemImage: "book")
                    .foregroundStyle(palette.ice).padding(.horizontal, 13)
                    .frame(height: 42).background(palette.ice.opacity(0.12), in: Capsule())
            }
            .accessibilityLabel(evidence == nil && !hit.address.book.hasPrefix("owned.") ? "回到第 \(hit.address.page + 1) 页" : "回到原文")
            .accessibilityIdentifier(evidence.map { "citation-\($0.entries[hit.address.page].location.offset)" } ?? "source-\(hit.address.page + 1)")
        }.font(.subheadline)
    }

    private func personal(_ hit: KnowledgeMap.Passage, compact: Bool) -> some View {
        VStack(alignment: .leading, spacing: 6) {
            Label(hit.important ? "重点笔记" : "我的笔记", systemImage: hit.important ? "star.fill" : "pencil")
                .font(.caption.bold()).foregroundStyle(palette.gold)
            Text(hit.note.isEmpty ? "已标记原文" : hit.note).font(.body).foregroundStyle(palette.text)
                .lineLimit(compact ? 2 : nil).fixedSize(horizontal: false, vertical: true)
        }
        .frame(maxWidth: .infinity, alignment: .leading)
        .padding(.leading, 12)
        .overlay(alignment: .leading) { Capsule().fill(palette.gold).frame(width: hit.important ? 4 : 2) }
    }

    private var notes: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 14) {
                if let companion {
                    let page = companion.source.record.page
                    let existing = companion.source.record.notes[page]
                    Button(action: companion.compose) {
                        HStack {
                            Label(existing == nil ? "记下想法" : "编辑本页笔记", systemImage: "square.and.pencil")
                            Spacer()
                            Text("第 \(page + 1) 页")
                        }
                        .foregroundStyle(palette.gold).padding(.horizontal, 16).frame(height: 46)
                        .background(palette.gold.opacity(0.10), in: RoundedRectangle(cornerRadius: 14))
                    }
                    .accessibilityIdentifier("paired-note")
                }
                Text("共 \(graph.notes.count) 条  ·  重点置顶").font(.caption).foregroundStyle(palette.gold)
                if graph.notes.isEmpty {
                    Text(companion == nil ? "在阅读页点圆点，再点笔尖，记下自己的想法。" : "翻动书页，随时记录。点原文可以回到笔记所在页。")
                        .foregroundStyle(palette.silver)
                }
                ForEach(graph.notes) { hit in
                    let quote = hit.original
                    VStack(alignment: .leading, spacing: 12) {
                        personal(hit, compact: false)
                        Divider()
                        sourceTitle(hit)
                        Text(quote).font(.callout).foregroundStyle(palette.silver).lineLimit(3)
                        actions(hit, quote)
                    }
                    .padding(16)
                    .background(palette.gold.opacity(hit.important ? 0.13 : 0.045),
                                in: RoundedRectangle(cornerRadius: 18))
                    .overlay(RoundedRectangle(cornerRadius: 18)
                        .stroke(palette.gold.opacity(hit.important ? 0.64 : 0.20)))
                }
            }.frame(maxWidth: .infinity, alignment: .leading).padding(18)
        }
    }

    private var excerpts: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 14) {
                Text("原文摘选  ·  按主题关联度挑选，依页序排列")
                    .font(.caption).foregroundStyle(palette.silver)
                ForEach(graph.takeaways) { item in
                    checkedTopic(item.quote, [item.source]) {
                        VStack(alignment: .leading, spacing: 10) {
                            sourceTitle(item.source)
                            Text(item.quote).font(.system(.body, design: .serif)).lineSpacing(5)
                            actions(item.source, item.quote)
                        }.padding(16).background(palette.ice.opacity(0.07), in: RoundedRectangle(cornerRadius: 18))
                    }
                }
            }.padding(18)
        }
    }
}


private struct TopicDirectory: View {
    let topics: [KnowledgeMap.Topic]
    let store: CollectionStore?
    let choose: (String?) -> Void
    @State private var query = ""
    @State private var commonOnly = false
    @Environment(\.dismiss) private var dismiss

    private var filtered: [KnowledgeMap.Topic] {
        let term = query.trimmingCharacters(in: .whitespacesAndNewlines)
        return topics.filter { topic in
            (!commonOnly || topic.crossesBooks) && (term.isEmpty ||
                topic.name.localizedCaseInsensitiveContains(term) ||
                topic.sources.contains { $0.book.localizedCaseInsensitiveContains(term) })
        }
    }

    var body: some View {
        NavigationStack {
            List {
                Section {
                    if let store, !store.index.volumes.isEmpty {
                        NavigationLink {
                            AtlasBookDirectory(store: store)
                        } label: {
                            Label("按书查看出处", systemImage: "books.vertical")
                        }
                        .accessibilityIdentifier("atlas-book-directory")
                    }
                    Button("回到全馆星图") { choose(nil) }
                    Toggle("只看跨书主题", isOn: $commonOnly)
                } footer: {
                    Text("选中主题后，星图只显示它和同段或同页出现的主题。相同词语可能有不同含义，请对照原文。")
                }
                ForEach(filtered) { topic in
                    Button { choose(topic.name) } label: {
                        VStack(alignment: .leading, spacing: 5) {
                            Text(topic.name).font(.headline)
                            Text("\(topic.bookCount) 本书 · \(topic.sources.count) 处原文")
                                .font(.caption).foregroundStyle(.secondary)
                        }
                    }
                    .accessibilityIdentifier("tree-entry-" + topic.name)
                }
            }
            .navigationTitle("主题索引")
            .searchable(text: $query, prompt: "搜索主题或书名")
            .toolbar {
                ToolbarItem(placement: .cancellationAction) { Button("取消") { dismiss() }.accessibilityIdentifier("atlas-index-close") }
            }
        }
    }
}
