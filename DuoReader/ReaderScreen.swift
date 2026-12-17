import SwiftUI

enum PaperTone: String, CaseIterable {
    case white = "瓷白", cream = "暖白", green = "薄荷"

    var color: Color {
        switch self {
        case .white: Color(red: 0.985, green: 0.98, blue: 0.965)
        case .cream: Color(red: 0.98, green: 0.938, blue: 0.86)
        case .green: Color(red: 0.875, green: 0.935, blue: 0.9)
        }
    }
}

struct ReaderScreen: View {
    let book: Book
    let viewport: BookViewport
    let insets: EdgeInsets
    let onClose: () -> Void
    private let store: UserDefaults?
    @State private var record: ReadingRecord
    @State private var fontSize: CGFloat = 20
    @State private var paper = PaperTone.white
    @State private var dimming = 0.0
    @State private var graph = KnowledgeMap([])
    @State private var showAtlas = false
    @State private var lamp: LampText?
    // Latch the selected leaf on entry. Following links or turning a
    // single leaf must never send the chart to the other side.
    @State private var pulse: StudyPulse?
    @State private var touch: CGPoint?
    @State private var exitTicket: UUID?
    @State private var mode: ReadingMode = .book
    @State private var writingPage: PageAddress?
    @State private var choosePage = false
    @State private var citation: ReadingDestination?
    @State private var panel: Panel?
    // A scrub is a preview, not a visit. Only Done changes the reader,
    // so intermediate pages cannot enter the personal atlas or saved place.
    #if targetEnvironment(simulator)
    private static let resetFlowSuite: Void = {
        UserDefaults(suiteName: "DuoReader.FlowUITest")?.removePersistentDomain(forName: "DuoReader.FlowUITest")
    }()
    @Environment(\.labStep) private var labStep
    #endif
    @State private var pendingPage = 0
    @State private var inserting = false
    @State private var pinPreview = false
    @Environment(\.accessibilityReduceMotion) private var systemReducedMotion
    private var reduceMotion: Bool {
        #if targetEnvironment(simulator)
        if ProcessInfo.processInfo.arguments.contains("-stillLab") { return true }
        #endif
        return systemReducedMotion
    }
    @State private var showAppearance = false
    @State private var controlsVisible: Bool
    private enum Panel: String, Identifiable {
        case contents = "目录", progress = "进度"
        var id: String { rawValue }
    }

    init(book: Book, destination: ReadingDestination? = nil,
         viewport: BookViewport, insets: EdgeInsets, onClose: @escaping () -> Void) {
        #if targetEnvironment(simulator)
        let launch = ProcessInfo.processInfo.arguments
        let book = launch.contains("-reader")
            ? sampleBooks.first(where: { launch.contains("-edition=" + $0.storageKey) }) ?? book
            : book
        #endif
        self.book = book
        self.viewport = viewport
        self.insets = insets
        self.onClose = onClose
        let args = ProcessInfo.processInfo.arguments
        let snapshot = args.contains("-reader")
        var defaults: UserDefaults? = snapshot ? nil : .standard
        #if targetEnvironment(simulator)
        if snapshot, args.contains("-flowTest") {
            defaults = UserDefaults(suiteName: "DuoReader.FlowUITest")
            if args.contains("-resetFlow") { _ = Self.resetFlowSuite }
        }
        #endif
        store = defaults
        var saved = defaults.map {
            ReadingRecord.load(key: book.storageKey, count: book.pages.count, store: $0)
        } ?? ReadingRecord(page: args.contains("-flip") ? 2 : 0)
        if let destination, destination.address.book == book.storageKey,
           book.pages.indices.contains(destination.address.page) {
            saved.continuous = nil
            saved.page = destination.address.page
            _citation = State(initialValue: destination)
        }
        #if targetEnvironment(simulator)
        if snapshot && args.contains("-folioLab") && !args.contains("-flowTest") {
            saved.page = args.contains("-leftAnchor") ? 0 : 1
            if args.contains("-studySample") {
                saved.annotate(0, ReadingAnnotation(text: "灯塔已经停用，信为什么还会寄到那里？",
                    important: true, quote: "收信的地址却是一座早已停用的灯塔。", subject: "灯塔"))
            }
        }
        if snapshot && args.contains("-penultimate") {
            saved.page = max(0, book.pages.count - 2)
            for index in 0...saved.page {
                saved.visit(ReadingWindow(count: book.pages.count, spread: false, anchor: index))
            }
        }
        #endif
        _record = State(initialValue: saved)
        _controlsVisible = State(initialValue: snapshot && args.contains("-showcontrols"))
    }

    private var source: ReadingSource {
        ReadingSource(key: book.storageKey, title: book.title, text: book.text, record: record)
    }

    private func readingArea(_ viewport: BookViewport, insets: EdgeInsets) -> some View {
        let layout = viewport.layout
        let compare = layout.comparison(mode)
        let textSecond = layout.readingSecond
        let pages = layout.pages(for: mode)
        let window = ReadingWindow(count: book.pages.count, spread: pages.spread, anchor: record.page)
        let full = ReadingWindow(count: book.pages.count, spread: layout.spread, anchor: record.page)
        let padding = compare ? leafInsets(layout, second: textSecond, outer: insets) : insets
        let side = viewport.sideTools(insets)
        let reserve: CGFloat = !viewport.systemTools && side && controlsVisible ? 62 : 0
        let feedback = viewport.feedback(window: window, mode: compare ? mode : .book) + (side ? " tools=side" : " tools=horizontal") + (pulse.map { " topic=" + $0.term } ?? "")
        let textAlignment: Alignment = layout.stacked ? (textSecond ? .bottom : .top) : (textSecond ? .trailing : .leading)
        return ZStack {
            // Keep the original ink under the reveal. The resting backing
            // has no gestures, visit side effects, or second Metal renderer.
            let resting = SpreadReader(book: book, fontSize: fontSize, page: $record.page, paper: paper,
                         format: layout, hinge: viewport.hinge, controlsVisible: controlsVisible && !side,
                         topInset: insets.top, bottomInset: insets.bottom,
                         leadingInset: insets.leading + (viewport.leadingTools ? reserve : 0),
                         trailingInset: insets.trailing + (viewport.leadingTools ? 0 : reserve),
                         citation: citation, annotations: record.notes, previewOnly: compare,
                         bindingLayout: compare ? layout : nil)
            resting
                .accessibilityHidden(compare)
                .allowsHitTesting(!compare)
            ComparisonLeaves(showing: compare, closing: exitTicket != nil, layout: layout, paper: paper,
                             destinationSecond: full.anchor != full.base, reduced: reduceMotion,
                             depth: window.foldedDepth()) {
                SpreadReader(book: book, fontSize: fontSize, page: $record.page, paper: paper,
                             format: pages, hinge: viewport.hinge, controlsVisible: controlsVisible && !side,
                             topInset: insets.top, bottomInset: insets.bottom,
                             leadingInset: insets.leading + (viewport.leadingTools ? reserve : 0),
                         trailingInset: insets.trailing + (viewport.leadingTools ? 0 : reserve),
                             citation: citation, annotations: record.notes,
                             bindingLayout: layout, boundSecond: textSecond,
                             studyTerms: mode == .atlas ? graph.topics.map(\.name) : [])
                    .frame(width: pages.size.width, height: pages.size.height)
                    .clipped()
                    .simultaneousGesture(SpatialTapGesture(coordinateSpace: .named("study-area"))
                        .onEnded { touch = $0.location })
                    .environment(\.openURL, OpenURLAction { url in
                        guard url.scheme == "duoreader-topic", url.host == "select",
                              let i = Int(url.lastPathComponent), graph.topics.indices.contains(i),
                              mode == .atlas, exitTicket == nil else { return .discarded }
                        let term = graph.topics[i].name
                        pulse = StudyPulse(term: term)
                        return .handled
                    })
            } partner: {
                companion(layout, insets: insets)
            } printed: {
                resting.pageSlot(full.base + (layout.stacked ? 1 : 0))
            }
            .frame(width: layout.size.width, height: layout.size.height)
            Group {
                if viewport.systemTools { Color.clear.allowsHitTesting(false) }
                else { chrome(layout: pages, insets: padding, window: window, feedback: feedback, side: side) }
            }
                .frame(width: pages.size.width, height: pages.size.height)
                .overlay {
                    ReadingRibbon(layout: pages, second: window.anchor != window.base,
                                  progress: (inserting || pinPreview) ? 1 : 0, reduced: reduceMotion)
                }
                .frame(width: layout.size.width, height: layout.size.height,
                       alignment: compare ? textAlignment : .center)
        }
        .frame(width: layout.size.width, height: layout.size.height)
        .background(paper.color)
        .toolbar {
            if viewport.systemTools && !inserting { readerBar(window, feedback: feedback) }
        }
        .coordinateSpace(name: "study-area")
        .overlayPreferenceValue(TopicLocations.self) { locations in
            if compare, mode == .atlas, let pulse, let target = locations[pulse.term],
               !reduceMotion, exitTicket == nil {
                GeometryReader { proxy in
                    if let touch {
                        TopicFlight(from: touch, to: proxy[target]).id(pulse.id)
                    }
                }
                .allowsHitTesting(false)
            }
        }
        .onChange(of: record.page) { pulse = nil; touch = nil }
        .onChange(of: layout) { pulse = nil; touch = nil }
        .onChange(of: mode) { pulse = nil; touch = nil }
        .allowsHitTesting(!inserting && !pinPreview && exitTicket == nil)
        .task(id: pinPreview) {
            guard pinPreview else { return }
            do { try await Task.sleep(for: .milliseconds(950)) } catch { return }
            withAnimation(.easeInOut(duration: reduceMotion ? 0.12 : 0.48)) { pinPreview = false }
        }
        .overlay(Color.black.opacity(dimming).allowsHitTesting(false))
        .onChange(of: window, initial: true) {
            record.visit(window)
            if citation?.address.page != record.page { citation = nil }
        }
        .onChange(of: layout.spread) {
            showAppearance = false
            // Reopening is always immersive. Never reopen a side panel merely
            // because the previous session closed while taking notes.
            exitTicket = nil
            mode = .book
            controlsVisible = false
            choosePage = false
            // A changed display invalidates the unconfirmed selection.
            // Leave the separate note editor and its draft alone.
            panel = nil
            pendingPage = record.page
            showAtlas = false
        }
        #if targetEnvironment(simulator)
        .task(id: exitTicket) {
            guard let labStep, exitTicket != nil,
                  ProcessInfo.processInfo.arguments.contains("-foldDuringExit") else { return }
            do { try await Task.sleep(for: .milliseconds(490)) } catch { return }
            guard !Task.isCancelled, exitTicket != nil else { return }
            labStep.wrappedValue = 4
        }
        #endif
        .onChange(of: feedback, initial: true) {
            #if targetEnvironment(simulator)
            if trace { print("Reader hinge \(feedback)") }
            #endif
        }
    }

    private func leafInsets(_ layout: ReaderLayout, second: Bool, outer: EdgeInsets) -> EdgeInsets {
        let gap = layout.foldInset + 12
        return EdgeInsets(top: layout.stacked && second ? gap : outer.top,
                          leading: !layout.stacked && second ? gap : outer.leading,
                          bottom: layout.stacked && !second ? gap : outer.bottom,
                          trailing: !layout.stacked && !second ? gap : outer.trailing)
    }

    private func restoreSpread() {
        controlsVisible = false
        closeLeaves($exitTicket, reduced: reduceMotion) { mode = .book }
    }

    private func companion(_ layout: ReaderLayout, insets: EdgeInsets) -> some View {
        let companion = StarAtlas.Companion(source: source, mode: $mode, pulse: pulse) {
            writingPage = PageAddress(book: book.storageKey, page: record.page)
        } close: { restoreSpread() }
        return StarAtlas(sources: [source], graph: graph, companion: companion, paper: paper) { address, annotation in
            record.annotate(address.page, annotation)
        } open: { destination in
            // Keep the evidence on the opposite side when following a citation.
            citation = destination
            record.page = destination.address.page
            controlsVisible = false
        }
        .padding(.leading, max(0, insets.leading - 18))
        .padding(.top, layout.stacked ? 0 : max(0, insets.top - 20))
        .padding(.bottom, max(0, insets.bottom - 20))
        .clipped()
    }

    private var trace: Bool {
        #if targetEnvironment(simulator)
        return ProcessInfo.processInfo.arguments.contains("-hingeFeedback")
        #else
        return false
        #endif
    }

    private func chrome(layout: ReaderLayout, insets: EdgeInsets,
                        window: ReadingWindow, feedback: String, side: Bool) -> some View {
        VStack(spacing: 2) {
            if controlsVisible {
                header(showTitle: !layout.spread && !side, window: window, side: side)
                    .padding(.leading, side ? 0 : insets.leading)
                    .padding(.trailing, side ? 0 : insets.trailing)
                    .padding(.top, insets.top)
                    .transition(.opacity)
            }
            Spacer(minLength: 0).allowsHitTesting(false)
            if controlsVisible {
                dock(window: window, side: side).offset(x: side ? 0 : layout.controlsOffset).transition(.opacity)
            }
            Button {
                withAnimation(.easeOut(duration: 0.16)) { controlsVisible.toggle() }
            } label: {
                Image(systemName: controlsVisible ? (side ? (viewport.leadingTools ? "chevron.left" : "chevron.right") : "chevron.down") : "ellipsis")
                    .font(.system(size: 14, weight: .semibold))
                    .foregroundStyle(Color(red: 0.11, green: 0.36, blue: 0.40))
                    .frame(width: 26, height: 26)
                    .background(.teal.opacity(0.10), in: Circle())
                    .frame(width: 44, height: 44).contentShape(Rectangle())
                    .contentShape(Rectangle())
            }
            .buttonStyle(DockPressStyle())
            .accessibilityLabel(controlsVisible ? "收起控件" : "展开控件")
            .accessibilityIdentifier("controls")
            .accessibilityValue(trace ? feedback : "第 \(record.page + 1) 页")
            .overlay(alignment: .trailing) {
                if !window.spread && mode == .book && window.next == nil &&
                    !controlsVisible && !graph.passages.isEmpty {
                    Button { showAtlas = true } label: {
                        Label("卷末星图", systemImage: "sparkles")
                            .font(.system(size: 13, weight: .medium)).foregroundStyle(Color(red: 0.10, green: 0.32, blue: 0.39))
                            .frame(width: 90, height: 44).contentShape(Rectangle())
                    }
                    .accessibilityIdentifier("atlas-end")
                    .offset(x: side ? (viewport.leadingTools ? 96 : -50) : 95)
                }
            }
            .offset(x: side ? 0 : layout.controlsOffset)
        }
        .frame(width: side ? 52 : nil)
        .padding(viewport.leadingTools ? .leading : .trailing,
                 side ? (viewport.leadingTools ? insets.leading : insets.trailing) + 8 : 0)
        .frame(maxWidth: .infinity, alignment: side ? (viewport.leadingTools ? .leading : .trailing) : .center)
        .padding(.bottom, insets.bottom + (side ? 6 : 0))
    }

    var body: some View {
        ZStack {
            bookSurface
                .allowsHitTesting(lamp == nil)
                .accessibilityHidden(lamp != nil)
            if let lamp {
                ReadingLamp(section: book.address.section, text: lamp, page: record.page + 1, viewport: viewport, insets: insets) {
                    self.lamp = nil
                }
            } else if viewport.offersListening && record.continuous != true &&
                      !controlsVisible && !inserting && mode == .book {
                Button(action: openLamp) {
                    Label("听本页", systemImage: "waveform")
                        .padding(.horizontal, 16).frame(minHeight: 44)
                        .background(.regularMaterial, in: Capsule())
                }
                .frame(maxHeight: .infinity, alignment: .bottom)
                .padding(.bottom, insets.bottom + 4)
            }
        }
    }

    private func openLamp() {
        guard book.pages.indices.contains(record.page) else { return }
        let text = LampText(book.pages[record.page])
        guard !text.lines.isEmpty else { return }
        panel = nil
        controlsVisible = false
        lamp = text
    }

    @ViewBuilder private var bookSurface: some View {
        if viewport.systemTools {
            NavigationStack {
                // NavigationStack proposes the safe content rectangle. The book
                // already applies both outer insets when setting the type.
                GeometryReader { host in
                    let origin = host.frame(in: .named("reader-window")).origin
                    readerBody
                        .frame(width: viewport.layout.size.width, height: viewport.layout.size.height)
                        .offset(x: -origin.x, y: -origin.y)
                }
                .navigationBarTitleDisplayMode(.inline)
                .ignoresSafeArea(.container)
            }
            .coordinateSpace(name: "reader-window")
        } else { readerBody }
    }

    private var readerBody: some View {
        Group {
            if record.continuous == true {
                ContinuousReader(source: book, viewport: viewport, insets: insets,
                                 paper: paper, record: $record, trace: trace,
                                 inserting: inserting, reduced: reduceMotion, returnToShelf: returnToShelf)
                    .allowsHitTesting(!inserting)
                    .overlay(Color.black.opacity(dimming).allowsHitTesting(false))
            } else {
                readingArea(viewport, insets: insets)
            }
        }
        .persistentSystemOverlays(.hidden)
        // Own the handoff on the reader, not the disappearing toolbar.
        // Finishing a press animation must not gate navigation.
        .task(id: inserting) {
            guard inserting else { return }
            do { try await Task.sleep(for: .milliseconds(reduceMotion ? 200 : 1050)) }
            catch { return }
            guard !Task.isCancelled, inserting else { return }
            onClose()
        }
        .onChange(of: record, initial: true) {
            graph = KnowledgeMap([source])
            if let store { record.save(key: book.storageKey, store: store) }
        }
        .fullScreenCover(isPresented: $showAtlas) {
            StarAtlas(sources: [source], graph: graph, paper: paper) { address, annotation in
                record.annotate(address.page, annotation)
            } open: { destination in
                citation = destination
                record.page = destination.address.page
                controlsVisible = false
                showAtlas = false
            }
        }
        .sheet(item: $writingPage) { anchor in
            let index = anchor.page
            let passage = graph.passages.first { $0.address.page == index }
            ReadingNote(title: book.title, page: index,
                        passage: passage?.annotation?.quote ?? (citation?.address == anchor ? citation?.quote : nil) ?? passage?.original ?? book.pages[index],
                        lines: passage?.lines ?? [],
                        initial: passage?.note ?? "", starred: passage?.important ?? false) { text, important, quote in
                let term = passage?.annotation.flatMap { $0.quote == quote ? $0.subject : nil }
                    ?? passage?.subjects.first { quote.contains($0) } ?? passage?.subjects.first
                record.annotate(index, ReadingAnnotation(text: text, important: important, quote: quote, subject: term))
            }
        }
        .sheet(item: $panel) { panel in
            NavigationStack {
                Group {
                    switch panel {
                    case .contents: contents
                    case .progress: progress
                    }
                }
                .navigationTitle(panel.rawValue)
                .navigationBarTitleDisplayMode(.inline)
                .toolbar {
                    ToolbarItem(placement: .confirmationAction) {
                        Button("完成") {
                            if panel == .progress && self.panel == .progress { record.page = pendingPage }
                            self.panel = nil
                        }
                    }
                    if panel == .progress {
                        ToolbarItem(placement: .cancellationAction) {
                            Button("取消") { self.panel = nil }
                        }
                    }
                }
            }
            .presentationDetents(panel == .contents ? [.large] : [.medium, .large])
        }
    }

    private func returnToShelf() {
        guard !inserting else { return }
        // The movable ribbon follows the reading anchor, independent
        // of the user's collection of pinned passages.
        if let store { record.save(key: book.storageKey, store: store) }
        ArchiveAudit.record("ribbon")
        withAnimation(.easeOut(duration: 0.12)) { controlsVisible = false }
        withAnimation(.timingCurve(0.23, 0.12, 0.26, 1, duration: reduceMotion ? 0.2 : 1.05)) {
            inserting = true
        }
    }

    private func header(showTitle: Bool, window: ReadingWindow, side: Bool) -> some View {
        let marked = record.bookmarks.contains(record.page)
        let group = side ? AnyLayout(VStackLayout(spacing: 6)) : AnyLayout(HStackLayout())
        return group {
            Button {
                returnToShelf()
            } label: {
                Image(systemName: "chevron.left").frame(width: 44, height: 44).contentShape(Rectangle()).glassOrb()
                    .contentShape(Rectangle())
            }
            .accessibilityLabel("返回书架")
            if !side { Spacer() }
            if showTitle {
                Text(book.title).font(.subheadline.bold()).lineLimit(1)
                    .padding(.horizontal, 14).padding(.vertical, 8).glassPill()
                Spacer()
            }
            Button {
                if window.spread && window.base + 1 < window.count {
                    choosePage = true
                } else {
                    writingPage = PageAddress(book: book.storageKey, page: record.page)
                }
            } label: {
                let noted = record.notes[record.page] != nil
                let important = record.importantNotes.contains(record.page)
                Image(systemName: important ? "star.fill" : "square.and.pencil")
                    .foregroundColor(noted ? AtlasInk.gold : .white)
                    .frame(width: 44, height: 44).contentShape(Rectangle()).glassOrb()
            }
            .accessibilityLabel(record.notes[record.page] == nil ? "写笔记" : "编辑本页笔记")
            .accessibilityIdentifier("page-note")
            .confirmationDialog("选择笔记所在页", isPresented: $choosePage) {
                ForEach(window.base..<min(window.base + window.step, window.count), id: \.self) { index in
                    Button("第 \(index + 1) 页") {
                        writingPage = PageAddress(book: book.storageKey, page: index)
                    }
                }
            }
            Button {
                record.toggleBookmark()
                if !marked {
                    withAnimation(.easeInOut(duration: reduceMotion ? 0.12 : 0.52)) { pinPreview = true }
                }
            } label: {
                Text(marked ? "移除" : "夹签").font(.subheadline.weight(.medium))
                    .foregroundColor(marked ? AtlasInk.gold : .white)
                    .frame(width: 44, height: 44).contentShape(Rectangle()).glassOrb()
            }
            .accessibilityLabel(marked ? "移除书签" : "添加书签")
            .accessibilityIdentifier("bookmark")
        }
        .foregroundColor(.white).buttonStyle(DockPressStyle())
        .padding(.horizontal, side ? 0 : 16).padding(.top, 6)
    }

    private func enter(_ requested: ReadingMode) {
        controlsVisible = false
        mode = requested
    }

    @ToolbarContentBuilder
    private func readerBar(_ window: ReadingWindow, feedback: String) -> some ToolbarContent {
        DuoBarItem(placement: .topBarLeading) {
            Button { controlsVisible.toggle() } label: {
                Image(systemName: controlsVisible ? "xmark" : "ellipsis").frame(width: 44, height: 44).contentShape(Rectangle())
            }.accessibilityLabel(controlsVisible ? "收起控件" : "展开控件")
                .accessibilityIdentifier("controls")
                .accessibilityValue(trace ? feedback : "第 \(record.page + 1) 页")
        }
        if controlsVisible {
            DuoBarItem(placement: .topBarTrailing) {
                Button(action: returnToShelf) {
                    Image(systemName: "chevron.backward").frame(width: 44, height: 44).contentShape(Rectangle())
                }.accessibilityLabel("返回书架")
            }
            DuoBarItem(placement: .topBarTrailing) {
                Button {
                    if window.spread && window.base + 1 < window.count { choosePage = true }
                    else { writingPage = PageAddress(book: book.storageKey, page: record.page) }
                } label: {
                    Image(systemName: record.importantNotes.contains(record.page) ? "star.fill" : "square.and.pencil")
                        .frame(width: 44, height: 44).contentShape(Rectangle())
                }
                .accessibilityLabel(record.notes[record.page] == nil ? "写笔记" : "编辑本页笔记")
                .accessibilityIdentifier("page-note")
                .confirmationDialog("选择笔记所在页", isPresented: $choosePage) {
                    ForEach(window.base..<min(window.base + window.step, window.count), id: \.self) { index in
                        Button("第 \(index + 1) 页") {
                            writingPage = PageAddress(book: book.storageKey, page: index)
                        }
                    }
                }
            }
            DuoBarItem(placement: .topBarTrailing) {
                Button {
                    record.toggleBookmark()
                    if record.bookmarks.contains(record.page) {
                        withAnimation(.easeInOut(duration: reduceMotion ? 0.12 : 0.52)) { pinPreview = true }
                    }
                } label: {
                    Image(systemName: record.bookmarks.contains(record.page) ? "bookmark.fill" : "bookmark")
                        .frame(width: 44, height: 44).contentShape(Rectangle())
                }.accessibilityLabel(record.bookmarks.contains(record.page) ? "移除书签" : "添加书签")
                    .accessibilityIdentifier("bookmark")
            }
            DuoBarItem(placement: .bottomBar) {
                dockItem("list.bullet", "目录") { panel = .contents }
            }
            DuoBarItem(placement: .bottomBar) {
                Button { showAppearance = true } label: {
                    Image(systemName: "textformat.size").frame(width: 44, height: 44).contentShape(Rectangle())
                }
                .accessibilityLabel("阅读设置").accessibilityIdentifier("reading-appearance")
                .popover(isPresented: $showAppearance) {
                    appearanceControls.presentationCompactAdaptation(.popover)
                }
            }
            DuoBarItem(placement: .bottomBar) {
                dockItem("chart.bar", "进度") {
                    pendingPage = record.page
                    panel = .progress
                }
            }
            if window.spread {
                DuoBarItem(placement: .bottomBar) {
                    dockItem("note.text", "笔记") { enter(.notes) }
                        .accessibilityLabel("对照笔记").accessibilityIdentifier("compare-notes")
                }
                DuoBarItem(placement: .bottomBar) {
                    dockItem("sparkles", "星图") { enter(.atlas) }
                        .accessibilityLabel("对照星图").accessibilityIdentifier("compare-atlas")
                }
            } else if mode == .book {
                DuoBarItem(placement: .bottomBar) { dockItem("sparkles", "星图") { showAtlas = true } }
            } else {
                DuoBarItem(placement: .bottomBar) {
                    dockItem("book", "双页") { restoreSpread() }.accessibilityIdentifier("resume-spread")
                }
            }
        } else if !window.spread && mode == .book && window.next == nil && !graph.passages.isEmpty {
            DuoBarItem(placement: .bottomBar) {
                Button { showAtlas = true } label: { Image(systemName: "sparkles").frame(width: 44, height: 44).contentShape(Rectangle()) }
                    .accessibilityLabel("卷末星图").accessibilityIdentifier("atlas-end")
            }
        }
    }

    private var appearanceControls: some View {
        VStack(alignment: .leading, spacing: 3) {
            HStack {
                Text("阅读设置").font(.headline)
                Spacer()
                Button("完成") { showAppearance = false }
                    .frame(minWidth: 44, minHeight: 44).accessibilityIdentifier("appearance-done")
            }
            Divider()
            setting("字号", "textformat.size", "\(Int(fontSize))", increaseType)
            setting("纸色", "circle.lefthalf.filled", paper.rawValue, cycleStock)
            setting("亮度", "sun.max", "\(Int(((1 - dimming) * 100).rounded()))%", cycleLight)
        }
        .padding(16).frame(width: 236)
    }

    private func setting(_ title: String, _ icon: String, _ value: String, _ action: @escaping () -> Void) -> some View {
        Button(action: action) {
            HStack {
                Label(title, systemImage: icon)
                Spacer()
                Text(value).monospacedDigit()
            }
            .frame(minHeight: 44).contentShape(Rectangle())
        }
        .accessibilityLabel(title).accessibilityValue(value)
    }

    private func increaseType() { fontSize = fontSize >= 24 ? 16 : fontSize + 2 }
    private func cycleLight() { dimming = dimming >= 0.35 ? 0 : dimming + 0.12 }
    private func cycleStock() {
        switch paper {
        case .white: paper = .cream
        case .cream: paper = .green
        case .green: paper = .white
        }
    }

    @ViewBuilder private func readingActions(_ window: ReadingWindow) -> some View {
            dockItem("list.bullet", "目录") { panel = .contents }
            dockItem("textformat.size", "字号", action: increaseType)
                .accessibilityValue("\(Int(fontSize))")
            dockItem("circle.lefthalf.filled", "纸色", action: cycleStock)
            .accessibilityValue(paper.rawValue)
            dockItem("sun.max", "亮度", action: cycleLight)
                .accessibilityValue("\(Int(((1 - dimming) * 100).rounded()))%")
            dockItem("chart.bar", "进度") {
                pendingPage = record.page
                panel = .progress
            }
            if window.spread {
                dockItem("note.text", "笔记") { enter(.notes) }
                    .accessibilityLabel("对照笔记")
                    .accessibilityIdentifier("compare-notes")
                dockItem("sparkles", "星图") { enter(.atlas) }
                    .accessibilityLabel("对照星图")
                    .accessibilityIdentifier("compare-atlas")
            } else if mode == .book {
                dockItem("sparkles", "星图") { showAtlas = true }
            } else {
                dockItem("book", "双页") { restoreSpread() }
                    .accessibilityIdentifier("resume-spread")
            }
    }

    private func dock(window: ReadingWindow, side: Bool) -> some View {
        let group = side ? AnyLayout(VStackLayout(spacing: 4)) : AnyLayout(HStackLayout(spacing: 4))
        return group {
            readingActions(window)
        }
        .padding(.horizontal, side ? 4 : 10).padding(.vertical, 6).glassPill(radius: 24)
    }

    private func dockItem(_ icon: String, _ label: String, action: @escaping () -> Void) -> some View {
        Button(action: action) {
            if viewport.systemTools {
                Image(systemName: icon).frame(width: 44, height: 44).contentShape(Rectangle())
            } else { VStack(spacing: 3) {
                Image(systemName: icon).font(.system(size: 17, weight: .semibold))
                    .foregroundColor(.cyan).shadow(color: .cyan.opacity(0.55), radius: 5)
                Text(label).font(.caption2).foregroundColor(.white.opacity(0.92))
            }.frame(width: 44, height: 44).contentShape(Rectangle()) }
        }
        .buttonStyle(DockPressStyle())
        .accessibilityLabel(label)
    }

    private var contents: some View {
        List {
            Section {
                Button {
                    panel = nil
                    mode = .book
                    citation = nil
                    controlsVisible = false
                    if record.flowPoints == nil { record.flowPoints = Int(fontSize) }
                    record.continuous = true
                } label: {
                    Label("连续排版", systemImage: "text.alignleft")
                }
                .accessibilityIdentifier("flow-start")
                Button(action: openLamp) {
                    Label("灯下听读 · 本页", systemImage: "waveform")
                }.accessibilityIdentifier("lamp-open")
            } footer: {
                Text("正文随字号和屏幕重新分页。切回原版可查看原页书签、笔记和星图。")
            }
            if !record.passageBookmarks.isEmpty {
                passageIndex
            }
            if !record.bookmarks.isEmpty {
                Section("书签") {
                    ForEach(record.bookmarks.sorted(), id: \.self) { i in
                        jumpButton(i, marked: true)
                    }
                }
            }
            Section(book.title) {
                ForEach(book.pages.indices, id: \.self) { i in
                    jumpButton(i, marked: false)
                }
            }
        }
    }

    private var passageIndex: some View {
        let text = ContinuousText(book.pages)
        return Section("正文书签") {
            ForEach(record.passageBookmarks, id: \.self) { mark in
                let offset = text.locate(mark, edition: book.storageKey)
                Button {
                    guard let offset else { return }
                    var updated = record
                    guard text.resume(at: offset, edition: book.storageKey, into: &updated) else { return }
                    updated.continuous = true
                    panel = nil
                    mode = .book
                    citation = nil
                    controlsVisible = false
                    record = updated
                } label: {
                    VStack(alignment: .leading, spacing: 4) {
                        Text(mark.quote.trimmingCharacters(in: .whitespacesAndNewlines)).lineLimit(2)
                        if let offset, let original = text.sourcePage(at: offset) {
                            Text("原版第 \(original + 1) 页 · 连续排版").font(.caption)
                        } else {
                            Text("无法唯一定位，已保留摘录").font(.caption)
                        }
                    }
                }
                .disabled(offset == nil)
                .accessibilityIdentifier("contents-passage-\(mark.offset)")
            }
        }
    }

    private func jumpButton(_ i: Int, marked: Bool) -> some View {
        Button {
            record.page = i
            panel = nil
        } label: {
            HStack {
                Text("第 \(i + 1) 页")
                Spacer()
                if record.notes[i] != nil {
                    Image(systemName: record.importantNotes.contains(i) ? "star.fill" : "pencil")
                        .foregroundStyle(Color.orange)
                }
                if marked { Image(systemName: "bookmark.fill") }
                if record.page == i { Image(systemName: "checkmark") }
            }
        }
        .accessibilityIdentifier((marked ? "saved-" : "jump-") + String(i + 1))
    }

    private var progress: some View {
        VStack(spacing: 22) {
            Text(book.title).font(.headline)
            Text("第 \(pendingPage + 1) / \(book.pages.count) 页").monospacedDigit()
            Text("点“完成”跳到所选页。途经的页面不计入已翻阅。")
                .font(.footnote).foregroundStyle(.secondary)
            if book.pages.count > 1 {
                Slider(value: Binding(get: { Double(pendingPage) },
                                      set: { pendingPage = Int($0.rounded()) }),
                       in: 0...Double(book.pages.count - 1), step: 1)
                    .accessibilityLabel("阅读进度")
                #if targetEnvironment(simulator)
                if let labStep, ProcessInfo.processInfo.arguments.contains("-switchLab") {
                    // The modal sheet covers the fixture's regular pose button.
                    Button("模拟切屏") { labStep.wrappedValue = labStep.wrappedValue == 4 ? 0 : 4 }
                        .accessibilityIdentifier("switch-sheet")
                }
                #endif
            }
        }
        .tint(.teal).padding(24)
    }
}

// MARK: - 科幻玻璃控件（验收第8项）
// 借鉴：Aceternity Floating Dock（自有许可证，仅借参数原理：悬停放大在触摸屏回退为
// 按压 0.9 + spring stiffness≈170/damping≈14 的回弹感）；Uiverse 玻璃拟态（MIT，
// 半透明底+1px 高光描边+backdrop blur 的参数原理）；Anime.js stagger（MIT，逐项
// 60ms 错峰入场原理）→ SwiftUI 原生落地，未引依赖、未移植源码。
struct DockPressStyle: ButtonStyle {
    func makeBody(configuration: Configuration) -> some View {
        configuration.label
            .scaleEffect(configuration.isPressed ? 0.9 : 1)
            .animation(.spring(response: 0.3, dampingFraction: 0.55), value: configuration.isPressed)
    }
}

extension View {
    // 深海军蓝玻璃药丸：渐变底 + 青色渐变发丝描边 + 顶部镜面高光 + 青色辉光
    func glassPill(radius: CGFloat = 16) -> some View {
        background(
            RoundedRectangle(cornerRadius: radius)
                .fill(LinearGradient(colors: [Color(red: 0.05, green: 0.10, blue: 0.22).opacity(0.78),
                                              Color(red: 0.02, green: 0.05, blue: 0.12).opacity(0.72)],
                                     startPoint: .top, endPoint: .bottom))
                .overlay(RoundedRectangle(cornerRadius: radius)
                    .stroke(LinearGradient(colors: [.cyan.opacity(0.75), .cyan.opacity(0.15), .white.opacity(0.35)],
                                           startPoint: .topLeading, endPoint: .bottomTrailing), lineWidth: 1))
                .overlay(alignment: .top) {
                    Capsule().fill(.white.opacity(0.35)).frame(height: 1)
                        .padding(.horizontal, radius).padding(.top, 1)
                }
                .shadow(color: .cyan.opacity(0.35), radius: 12, y: 4)
                .shadow(color: .black.opacity(0.35), radius: 8, y: 3)
        )
    }
    func glassOrb() -> some View {
        glassPill(radius: 20)
    }
}
