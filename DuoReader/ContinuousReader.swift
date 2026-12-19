import SwiftUI
import CoreText

/// Paginate the selected edition, retaining the existing renderer and gestures.
/// The page index is always derived from the passage, never the other way round
/// during a change of font, safe area, or display posture.
struct ContinuousReader: View {
    let source: Book
    let viewport: BookViewport
    let insets: EdgeInsets
    let paper: PaperTone
    @Binding var record: ReadingRecord
    let trace: Bool
    let inserting: Bool
    let reduced: Bool
    let returnToShelf: () -> Void
    let openDesk: () -> Void
    let listen: () -> Void
    var onQuote: ((Int, String) -> Void)? = nil

    struct Metrics: Equatable {
        let extent: CGSize
        let points: Int
        let shift: CGFloat
    }

    struct Edition {
        let metrics: Metrics
        let body: ContinuousText
        let chapter: ChapterPagination
        let book: Book

        init?(_ source: Book, _ metrics: Metrics) {
            let body = ContinuousText(source.pages)
            let paragraph = NSMutableParagraphStyle()
            paragraph.lineSpacing = CGFloat(metrics.points) * 0.32
            paragraph.paragraphSpacing = 2
            let text = NSAttributedString(string: body.text, attributes: [
                .font: UIFont.systemFont(ofSize: CGFloat(metrics.points)),
                .foregroundColor: UIColor(white: 0.15, alpha: 1),
                .paragraphStyle: paragraph
            ])
            guard let chapter = ChapterPagination(text, size: metrics.extent) else { return nil }
            let original = body.text as NSString
            let leaves = chapter.pages.map { original.substring(with: $0) }
            self.metrics = metrics
            self.body = body
            self.chapter = chapter
            book = Book(storageKey: source.storageKey, title: source.title, author: source.author,
                        color: source.color, text: LibraryText(subjects: source.text.subjects, pages: leaves))
        }

        func offset(for record: ReadingRecord) -> Int {
            if let data = record.flowPosition,
               let mark = try? JSONDecoder().decode(PassageLocation.self, from: data),
               let match = body.locate(mark, edition: book.storageKey),
               body.sourcePage(at: match) == record.page {
                return match
            }
            return body.starts.indices.contains(record.page) ? body.starts[record.page] : 0
        }

        func start(of page: Int) -> Int {
            let range = chapter.pages[page]
            return body.firstPrintedOffset(in: range) ?? range.location
        }

        func save(_ offset: Int, into record: inout ReadingRecord) {
            body.resume(at: offset, edition: book.storageKey, into: &record)
        }
    }

    #if targetEnvironment(simulator)
    // In-memory only. A fresh test launch must observe the opening itself.
    static var openingEvidence = ""
    #endif

    struct Position {
        let edition: Edition
        let page: Int
        let offset: Int
    }

    /// The opening timeline can request the same preview on every display tick.
    /// Cache only one edition, with no observable state updates while drawing.
    @MainActor final class Cache {
        private var cached: Edition?
        private var lastRecord: ReadingRecord?
        private var position: Position?

        func resolve(_ source: Book, record: ReadingRecord, viewport: BookViewport,
                     insets: EdgeInsets) -> Position? {
            guard record.continuous == true else { return nil }
            let metrics = ContinuousReader.metrics(viewport, insets: insets, record: record)
            if cached?.metrics != metrics || cached?.book.storageKey != source.storageKey {
                cached = Edition(source, metrics)
                position = nil
            }
            guard let edition = cached else { return nil }
            if let position, lastRecord == record { return position }
            let offset = edition.offset(for: record)
            guard let page = edition.chapter.page(at: offset) else { return nil }
            let result = Position(edition: edition, page: page, offset: offset)
            lastRecord = record
            position = result
            return result
        }
    }

    @State private var cache = Cache()
    @State private var cueOffset: Int?
    @State private var showingPins = false
    @State private var focusReading = false
    @State private var pendingPin: Int?
    @State private var cueID = UUID()
    private static func metrics(_ viewport: BookViewport, insets: EdgeInsets, record: ReadingRecord) -> Metrics {
        let layout = viewport.layout
        let side = viewport.sideTools(insets)
        let a = layout.leafSize(second: false)
        let b = layout.leafSize(second: true)
        // A right-hand column consumes space only on its own side.
        // Both leaves must still share one pagination grid.
        let gutter = max(24, layout.stacked ? 0 : layout.foldInset + 14)
        let horizontal = max(gutter, insets.leading, insets.trailing)
        let left = side ? max(gutter, insets.leading + (viewport.leadingTools && !viewport.systemTools ? 64 : 0), 26) : horizontal
        let right = side ? max(gutter, insets.trailing + (viewport.leadingTools || viewport.systemTools ? 0 : 64), 26) : horizontal
        let vertical = max(16, insets.top, insets.bottom + (side ? 14 : 52), layout.stacked ? layout.foldInset + 10 : 0)
        let width = floor(min(a.width, b.width) - left - right)
        let height = floor(min(a.height, b.height) - 2 * vertical - 72)
        let points = min(28, max(16, record.flowPoints ?? 20))
        return Metrics(extent: CGSize(width: width, height: height), points: points, shift: (left - right) / 2)
    }

    var body: some View {
        ZStack {
            paper.color
            if let current = cache.resolve(source, record: record, viewport: viewport, insets: insets) {
                reader(current.edition, page: current.page, offset: current.offset)
            } else {
                fallback
            }
        }
    }

    private var fallback: some View {
        VStack(spacing: 18) {
            Text("当前空间不足，已保留阅读位置。")
            Button("回到原版") { record.continuous = nil }
        }
    }

    // Draw the cue outside the paper renderer so a temporary highlight is
    // never baked into a texture used by the next turn.
    private func cue(_ edition: Edition, page: Int, offset: Int) -> some View {
        let layout = viewport.layout
        let second = layout.spread && !page.isMultiple(of: 2)
        let leaf = layout.leafSize(second: second)
        let dx = second && !layout.stacked ? layout.spine : 0
        let dy = second && layout.stacked ? layout.spine : 0
        let chapter = edition.chapter
        return Canvas { context, _ in
            let frame = chapter.frame(page)
            let lines = CTFrameGetLines(frame) as! [CTLine]
            guard !lines.isEmpty else { return }
            var origins = [CGPoint](repeating: .zero, count: lines.count)
            CTFrameGetLineOrigins(frame, CFRange(location: 0, length: 0), &origins)
            for (i, line) in lines.enumerated() {
                let range = CTLineGetStringRange(line)
                let first = max(offset, range.location)
                let end = min(range.location + range.length, first + 12)
                guard first < end else { continue }
                let from = CTLineGetOffsetForStringIndex(line, first, nil)
                let to = CTLineGetOffsetForStringIndex(line, end, nil)
                guard to > from else { continue }
                let shift: CGFloat = layout.spread && !second ? 0 : edition.metrics.shift
                let x = dx + shift + (leaf.width - chapter.size.width) / 2 + origins[i].x + from
                let y = dy + (leaf.height + chapter.size.height) / 2 - origins[i].y
                let stroke = CGRect(x: x, y: y + 3, width: to - from, height: 2)
                context.fill(Path(stroke), with: .color(.teal.opacity(0.85)))
                break
            }
        }.allowsHitTesting(false)
    }

    private func reader(_ edition: Edition, page: Int, offset: Int) -> some View {
        let layout = viewport.layout
        let side = viewport.sideTools(insets)
        let left = side && viewport.leadingTools
        let topCorner: Alignment = left ? .topLeading : .topTrailing
        let edge: Edge.Set = left ? .leading : .trailing
        let inset = left ? insets.leading : insets.trailing
        let tools = side ? AnyLayout(VStackLayout(spacing: 6)) : AnyLayout(HStackLayout(spacing: 6))
        let points = edition.metrics.points
        let pages = edition.chapter.pages
        let window = ReadingWindow(count: pages.count, spread: layout.spread, anchor: page)
        let visible = Array(pages[window.base..<min(window.base + window.step, pages.count)])
        let selection = Binding<Int>(get: { page }, set: { target in
            guard pages.indices.contains(target) else { return }
            var updated = record
            edition.save(edition.start(of: target), into: &updated)
            record = updated
        })
        var info = "pins=\(record.passageBookmarks.count) offset=\(offset) font=\(points) page=\(page + 1) total=\(pages.count) spread=\(layout.spread) original=\(record.page + 1)"
        #if targetEnvironment(simulator)
        if trace && (ProcessInfo.processInfo.arguments.contains("-flowTest") || ProcessInfo.processInfo.arguments.contains("-shelfFlow")) {
            info += side ? " tools=side" : " tools=horizontal"
            info += " book=\(source.storageKey)"
            info += " posture=\(viewport.hinge.status.rawValue) stacked=\(layout.stacked)"
            info += Self.openingEvidence
        }
        #endif
        return SpreadReader(book: edition.book, fontSize: CGFloat(points), page: selection,
                            paper: paper, format: layout, hinge: viewport.hinge, controlsVisible: false,
                            topInset: insets.top, bottomInset: insets.bottom,
                            leadingInset: insets.leading, trailingInset: insets.trailing,
                            citation: nil, annotations: [:], chapter: edition.chapter, chapterShift: edition.metrics.shift,
                            onOffset: { offset in
            guard let original = edition.body.sourcePage(at: offset),
                  source.pages.indices.contains(original) else { return }
            var next = record
            edition.save(offset, into: &next)
            record = next
            let text = source.pages[original] as NSString
            let index = offset - edition.body.starts[original]
            guard index >= 0, index < text.length else { return }
            let range = text.paragraphRange(for: NSRange(location: index, length: 0))
            onQuote?(original, text.substring(with: range).trimmingCharacters(in: .whitespacesAndNewlines))
        })
            .frame(width: layout.size.width, height: layout.size.height)
            .overlay {
                if cueOffset == offset { cue(edition, page: page, offset: offset) }
            }
            .onChange(of: visible, initial: true) {
                var updated = record
                updated.visitPrinted(visible, in: edition.body)
                if updated.seen != record.seen { record = updated }
            }
            .onChange(of: edition.metrics, initial: true) {
                cueOffset = offset > 0 ? offset : nil
                cueID = UUID()
            }
            .task(id: cueID) {
                guard cueOffset != nil else { return }
                do { try await Task.sleep(for: .seconds(2)) } catch { return }
                guard !Task.isCancelled else { return }
                cueOffset = nil
            }
            .onChange(of: offset) {
                if cueOffset != offset { cueOffset = nil }
            }
            .overlay(alignment: topCorner) {
                if !focusReading && !viewport.systemTools {
                    pinButton(edition, window: window, offset: offset)
                        .padding(.top, side ? 52 : 0)
                }
            }
            .overlay(alignment: side ? topCorner : .topLeading) {
                if !focusReading && !viewport.systemTools {
                    Button(action: returnToShelf) {
                        Image(systemName: "chevron.left")
                            .foregroundStyle(.white).frame(width: 44, height: 44).contentShape(Rectangle()).glassOrb()
                    }
                    .buttonStyle(DockPressStyle())
                    .accessibilityLabel("返回书架")
                    .accessibilityIdentifier("flow-shelf")
                    .padding(side ? edge : .leading, (side ? inset : insets.leading) + 8)
                    .padding(.top, insets.top + 4)
                    .opacity(inserting ? 0 : 1)
                }
            }
            .overlay(alignment: side ? (left ? .bottomLeading : .bottomTrailing) : .bottom) {
                if !focusReading && !viewport.systemTools {
                    tools {
                        flowActions(window, selection, points, page, pages.count, info, side)
                    }
                    .font(.system(size: 14, weight: .medium))
                    .buttonStyle(.plain).foregroundStyle(.white)
                    .padding(.horizontal, side ? 4 : 10).padding(.vertical, side ? 6 : 0)
                    .glassPill(radius: 22)
                    .padding(edge, side ? inset + 4 : 0)
                    .padding(.bottom, insets.bottom + 4)
                    .offset(x: side ? 0 : layout.controlsOffset)
                    .opacity(inserting ? 0 : 1)
                }
            }
            .overlay(alignment: topCorner) {
                if !viewport.systemTools { Button {
                    withAnimation(reduced ? nil : .easeOut(duration: 0.16)) { focusReading.toggle() }
                } label: {
                    Image(systemName: focusReading ? "ellipsis" : "viewfinder")
                        .font(.system(size: 16, weight: .medium)).foregroundStyle(.white)
                        .frame(width: 44, height: 44).contentShape(Rectangle())
                        .glassOrb()
                }
                .buttonStyle(DockPressStyle())
                .accessibilityLabel(focusReading ? "显示阅读控件" : "收起阅读控件")
                .accessibilityIdentifier(focusReading ? "flow-restore" : "flow-focus")
                .padding(edge, inset + (side ? 8 : 60))
                .padding(.top, insets.top + (side ? 108 : 4))
                .opacity(inserting ? 0 : 1)
                }
            }
            .toolbar {
                if viewport.systemTools && !inserting {
                    DuoBarItem(placement: .bottomBar) {
                        Button(action: listen) {
                            Image(systemName: "headphones").frame(width: 44, height: 44).contentShape(Rectangle())
                        }.accessibilityLabel("听书").accessibilityIdentifier("listen-now")
                    }
                    DuoBarItem(placement: .bottomBar) {
                        Button { focusReading.toggle() } label: {
                            Image(systemName: focusReading ? "ellipsis" : "viewfinder")
                                .frame(width: 44, height: 44).contentShape(Rectangle())
                        }
                        .accessibilityLabel(focusReading ? "显示阅读控件" : "收起阅读控件")
                        .accessibilityIdentifier(focusReading ? "flow-restore" : "flow-focus")
                    }
                    if !focusReading {
                        DuoBarItem(placement: .topBarTrailing) {
                            Button(action: returnToShelf) {
                                Image(systemName: "chevron.backward").frame(width: 44, height: 44).contentShape(Rectangle())
                            }.accessibilityLabel("返回书架").accessibilityIdentifier("flow-shelf")
                        }
                        DuoBarItem(placement: .topBarTrailing) {
                            pinButton(edition, window: window, offset: offset)
                        }
                        if #available(iOS 27.1, *) {
                            DuoBarItem(placement: .bottomBar) {
                                Button { record.continuous = nil } label: {
                                    Image(systemName: "book").frame(width: 44, height: 44).contentShape(Rectangle())
                                }.accessibilityLabel("原版").accessibilityIdentifier("flow-original")
                            }
                            DuoBarItem(placement: .bottomBar) {
                                Button { if let previous = window.previous { selection.wrappedValue = previous } } label: {
                                    Image(systemName: "chevron.left").frame(width: 44, height: 44).contentShape(Rectangle())
                                }
                                .disabled(window.previous == nil)
                                .accessibilityLabel("上一页").accessibilityIdentifier("flow-previous")
                            }
                            DuoBarItem(placement: .bottomBar) {
                                Text("\(page + 1) / \(pages.count)")
                                    .font(.caption).monospacedDigit().lineLimit(1).minimumScaleFactor(0.65)
                                    .frame(width: 44, height: 36).accessibilityIdentifier("flow-position")
                                    .accessibilityValue(trace ? info : "第 \(page + 1) 页，共 \(pages.count) 页")
                            }
                            DuoBarItem(placement: .bottomBar) {
                                Button { if let next = window.next { selection.wrappedValue = next } } label: {
                                    Image(systemName: "chevron.right").frame(width: 44, height: 44).contentShape(Rectangle())
                                }
                                .disabled(window.next == nil)
                                .accessibilityLabel("下一页").accessibilityIdentifier("flow-next")
                            }
                            DuoBarItem(placement: .bottomBar) {
                                Button { openDesk() } label: {
                                    Image(systemName: "person.text.rectangle").frame(width: 44, height: 44).contentShape(Rectangle())
                                }.accessibilityLabel("读者服务台").accessibilityIdentifier("flow-settings").accessibilityValue("\(points)")
                            }
                        }
                    }
                }
            }
            .overlay {
                ReadingRibbon(layout: layout, second: window.anchor != window.base,
                              progress: inserting ? 1 : 0, reduced: reduced)
                    .allowsHitTesting(false)
            }
    }
}

private extension ContinuousReader {
    @ViewBuilder func flowActions(_ window: ReadingWindow, _ selection: Binding<Int>, _ points: Int,
                                  _ page: Int, _ total: Int, _ info: String, _ side: Bool) -> some View {
        Button { record.continuous = nil } label: {
            Text("原版").frame(width: 44, height: 44).contentShape(Rectangle())
        }
            .accessibilityIdentifier("flow-original")
        Button { if let previous = window.previous { selection.wrappedValue = previous } } label: {
            Image(systemName: "chevron.left").frame(width: 44, height: 44).contentShape(Rectangle())
        }
        .disabled(window.previous == nil)
        .accessibilityLabel("上一页").accessibilityIdentifier("flow-previous")
        Text("\(page + 1) / \(total)")
            .monospacedDigit().lineLimit(1).minimumScaleFactor(0.7)
            .frame(width: side ? 44 : nil).accessibilityIdentifier("flow-position")
            .accessibilityValue(trace ? info : "第 \(page + 1) 页，共 \(total) 页")
        Button { if let next = window.next { selection.wrappedValue = next } } label: {
            Image(systemName: "chevron.right").frame(width: 44, height: 44).contentShape(Rectangle())
        }
        .disabled(window.next == nil)
        .accessibilityLabel("下一页").accessibilityIdentifier("flow-next")
        Button { openDesk() } label: {
            Text("设置").frame(width: 44, height: 44).contentShape(Rectangle())
        }
            .accessibilityIdentifier("flow-settings").accessibilityValue("\(points)")

    }

    func pinButton(_ edition: Edition, window: ReadingWindow, offset: Int) -> some View {
        let pins = record.passageBookmarks
        return Button { showingPins = true } label: {
            Image(systemName: "list.bullet")
                .foregroundStyle(.white).frame(width: 44, height: 44).contentShape(Rectangle()).glassOrb()
        }
        .buttonStyle(DockPressStyle())
        .accessibilityLabel("阅读目录与历史标记")
        .accessibilityValue("共 \(pins.count) 枚")
        .accessibilityIdentifier("flow-pins")
        .padding(viewport.leadingTools ? .leading : .trailing,
                 viewport.systemTools ? 0 : (viewport.leadingTools ? insets.leading : insets.trailing) + 8)
        .padding(.top, viewport.systemTools ? 0 : insets.top + 4)
        .opacity(inserting ? 0 : 1)
        .sheet(isPresented: $showingPins, onDismiss: {
            guard let target = pendingPin else { return }
            pendingPin = nil
            var updated = record
            guard edition.body.resume(at: target, edition: source.storageKey, into: &updated) else { return }
            record = updated
            cueOffset = target
            cueID = UUID()
        }) {
            NavigationStack {
                List {
                    Section("当前正文 · 合书时自动记住读到的位置") {
                        ForEach(window.base..<min(window.count, window.base + window.step), id: \.self) { index in
                            let start = index == window.anchor ? offset : edition.start(of: index)
                            if let mark = edition.body.mark(at: start, edition: source.storageKey) {
                                pinChoice(mark, start: start, page: index, edition: edition)
                            }
                        }
                    }
                    if !record.passageBookmarks.isEmpty {
                        Section("摘录") {
                            ForEach(record.passageBookmarks, id: \.self) { mark in
                                savedPin(mark, edition: edition)
                            }
                        }
                    }
                    if !record.bookmarks.isEmpty {
                        Section("原版书签") {
                            ForEach(record.bookmarks.sorted(), id: \.self) { index in
                                if edition.body.starts.indices.contains(index) {
                                    Button("原版第 \(index + 1) 页") {
                                        pendingPin = edition.body.starts[index]
                                        showingPins = false
                                    }
                                }
                            }
                        }
                    }
                }
                .navigationTitle("目录与摘录")
                .navigationBarTitleDisplayMode(.inline)
                .toolbar {
                    ToolbarItem(placement: .confirmationAction) {
                        Button("完成") { showingPins = false }.accessibilityIdentifier("flow-pins-done")
                    }
                }
            }
        }
    }

    func pinChoice(_ mark: PassageLocation, start: Int, page: Int, edition: Edition) -> some View {
        let existing = record.passageBookmarks.first {
            edition.body.locate($0, edition: source.storageKey) == start
        }
        return Button {
            if let existing { record.removePassage(existing) }
            else { record.addPassage(mark) }
        } label: {
            VStack(alignment: .leading, spacing: 6) {
                Label(existing == nil ? "摘录第 \(page + 1) 页" : "移除第 \(page + 1) 页摘录",
                      systemImage: existing == nil ? "text.quote" : "checkmark.circle.fill")
                Text(mark.quote.trimmingCharacters(in: .whitespacesAndNewlines))
                    .foregroundStyle(.secondary).font(.subheadline).lineLimit(2)
            }
        }
        .accessibilityIdentifier("flow-pin-\(page + 1)")
    }

    func savedPin(_ mark: PassageLocation, edition: Edition) -> some View {
        let location = edition.body.locate(mark, edition: source.storageKey)
        return Button {
            guard let location else { return }
            pendingPin = location
            showingPins = false
        } label: {
            VStack(alignment: .leading, spacing: 5) {
                Text(mark.quote.trimmingCharacters(in: .whitespacesAndNewlines))
                    .foregroundStyle(.primary).lineLimit(3)
                if let location, let page = edition.chapter.page(at: location),
                   let original = edition.body.sourcePage(at: location) {
                    Text("重排第 \(page + 1) 页 · 原版第 \(original + 1) 页")
                        .font(.caption).foregroundStyle(.secondary)
                } else {
                    Text("无法唯一定位，已保留摘录").font(.caption).foregroundStyle(.secondary)
                }
            }
        }
        .accessibilityIdentifier("flow-jump-\(mark.offset)")
        .disabled(location == nil)
        .swipeActions(allowsFullSwipe: false) {
            Button("移除", role: .destructive) { record.removePassage(mark) }
        }
    }
}
