#if targetEnvironment(simulator)
import SwiftUI
import CoreText

/// A separate edition keeps the original shelf and page-indexed notes intact.
struct ChapterLab: View {
    private static let key = "simulator.sea.1"
    private static let text = ReflowLab.text
    @AppStorage("simulator.sea.resume") private var resume = Data()
    @AppStorage("simulator.sea.ribbon") private var ribbon = Data()
    @AppStorage("simulator.sea.shown.1") private var shownData = Data()
    @State private var atlas: ChapterEvidence?
    @State private var inline: ChapterEvidence?
    @State private var exitTicket: UUID?
    @State private var quotation: NSRange?
    @State private var cue: Int?
    // Launch synchronization can outlast the visible cue. Observe the
    // mounted overlay without extending its lifetime for automation.
    @State private var lastCue: Int?
    @State private var points = 20
    @State private var spread = false
    @State private var inserting = false
    @State private var resumed = false
    @Environment(\.accessibilityReduceMotion) private var reduced

    private var shown: IndexSet {
        (try? JSONDecoder().decode(IndexSet.self, from: shownData)) ?? IndexSet()
    }

    private func place(_ data: Data) -> Int? {
        let saved = try? JSONDecoder().decode(PassageLocation.self, from: data)
        return saved?.resolve(edition: Self.key, chapter: "sea", revision: "1", text: Self.text)?.location
    }

    private func mark(_ offset: Int) -> Data? {
        guard let start = Range(NSRange(location: offset, length: 0), in: Self.text)?.lowerBound else { return nil }
        let quote = Self.text[start...].prefix(24)
        let range = NSRange(location: offset, length: quote.utf16.count)
        guard let saved = PassageLocation(edition: Self.key, chapter: "sea", revision: "1",
                                          text: Self.text, selection: range) else { return nil }
        return try? JSONEncoder().encode(saved)
    }

    private static func paginate(_ points: Int, _ spread: Bool) -> ChapterPagination? {
        let style = NSMutableParagraphStyle()
        style.lineSpacing = 7
        let body = NSAttributedString(string: text, attributes: [.font: UIFont.systemFont(ofSize: CGFloat(points)),
            .paragraphStyle: style, .foregroundColor: UIColor(white: 0.15, alpha: 1)])
        return ChapterPagination(body, size: spread ? CGSize(width: 396, height: 485) : CGSize(width: 380, height: 430))
    }

    var body: some View {
        GeometryReader { proxy in
            if let chapter = Self.paginate(points, spread), let offset = resume.isEmpty ? 0 : place(resume),
               let page = chapter.page(at: offset) {
                reader(chapter, page, offset, proxy.size)
            } else {
                Text("无法定位原文，已保留原记录")
            }
        }.preferredColorScheme(.light).background(Color(white: 0.12))
    }

    // Read the actual line coordinates. The cue never changes line breaking
    // or becomes part of a printed texture when the next sheet is lifted.
    private func cueView(_ chapter: ChapterPagination, _ page: Int, _ offset: Int, _ layout: ReaderLayout) -> some View {
        let second = inline != nil ? layout.readingSecond : layout.spread && !page.isMultiple(of: 2)
        let leaf = layout.leafSize(second: second)
        let left = (second ? layout.spine : 0) + (leaf.width - chapter.size.width) / 2
        let top = (leaf.height - chapter.size.height) / 2
        return Canvas { context, _ in
            let frame = chapter.frame(page)
            let lines = CTFrameGetLines(frame) as! [CTLine]
            var origins = [CGPoint](repeating: .zero, count: lines.count)
            guard !origins.isEmpty else { return }
            CTFrameGetLineOrigins(frame, CFRange(location: 0, length: 0), &origins)
            for (i, line) in lines.enumerated() {
                let range = CTLineGetStringRange(line)
                let begin = max(offset, range.location)
                let limit = quotation.map { NSMaxRange($0) } ?? offset + 12
                let end = min(range.location + range.length, limit)
                guard begin < end else { continue }
                let x = left + CTLineGetOffsetForStringIndex(line, begin, nil)
                let width = max(5, left + CTLineGetOffsetForStringIndex(line, end, nil) - x)
                let y = top + chapter.size.height - origins[i].y
                let rect = CGRect(x: x, y: y - CGFloat(points) * 0.85, width: width, height: CGFloat(points) * 1.1)
                context.fill(Path(roundedRect: rect, cornerRadius: 3), with: .color(.orange.opacity(0.29)))
                context.fill(Path(CGRect(x: x, y: y + 4, width: width, height: 2)), with: .color(.brown))
                if quotation == nil { break }
            }
        }
        .allowsHitTesting(false)
    }

    private func restoreSpread() {
        closeLeaves($exitTicket, reduced: reduced) { inline = nil }
    }

    private func map(_ index: ChapterEvidence, embedded: Bool) -> some View {
        var close: (() -> Void)?
        if embedded { close = { restoreSpread() } }
        return StarAtlas(sources: [index.source], graph: index.graph, evidence: index,
                         paper: .cream, closeLeaf: close, save: { _, _ in }) { destination in
            guard let location = index.location(for: destination),
                  let range = location.resolve(edition: Self.key, chapter: "sea", revision: "1", text: Self.text),
                  let data = try? JSONEncoder().encode(location) else { return }
            quotation = range
            resume = data
            cue = range.location
            if !embedded { atlas = nil }
        }
    }

    private func reader(_ chapter: ChapterPagination, _ page: Int, _ offset: Int, _ available: CGSize) -> some View {
        let size = spread ? CGSize(width: 951, height: 669) : CGSize(width: 446, height: 548)
        let layout = ReaderLayout(size: size, forceSpread: spread)
        let scale = min(1, min((available.width - 12) / size.width, (available.height - 104) / size.height))
        let strings = chapter.pages.map { (Self.text as NSString).substring(with: $0) }
        let book = Book(storageKey: Self.key, title: "海岸航记", author: "样书", color: .blue,
                        text: LibraryText(subjects: ["潮水", "地图", "灯塔", "缆绳", "邮戳", "邮局", "木桩", "海堤"], pages: strings))
        let pin = place(ribbon)
        let window = ReadingWindow(count: strings.count, spread: spread && inline == nil, anchor: page)
        let visible = Array(chapter.pages[window.base..<min(window.base + window.step, strings.count)])
        let binding = Binding<Int>(get: { page }, set: { index in
            guard chapter.pages.indices.contains(index) else { return }
            let target = chapter.pages[index]
            let section = quotation.map { NSIntersectionRange($0, target) }
            let continues = (section?.length ?? 0) > 0
            let start = continues ? (section?.location ?? target.location) : target.location
            guard let position = mark(start) else { return }
            if !continues { quotation = nil }
            cue = continues ? start : nil
            resume = position
        })
        let info = "page=\(page+1) total=\(strings.count) offset=\(offset) pin=\(pin ?? -1) font=\(points) spread=\(spread) lastCue=\(lastCue ?? -1)"
        return VStack(spacing: 14) {
            ZStack {
                let resting = SpreadReader(book: book, fontSize: CGFloat(points), page: binding, paper: .cream,
                             format: layout, hinge: .unavailable, controlsVisible: false,
                             topInset: 0, bottomInset: 0, leadingInset: 0, trailingInset: 0,
                             citation: nil, annotations: [:], previewOnly: inline != nil,
                             chapter: chapter, bindingLayout: inline == nil ? nil : layout)
                resting
                    .accessibilityHidden(inline != nil).allowsHitTesting(inline == nil)
                ComparisonLeaves(showing: inline != nil, closing: exitTicket != nil, layout: layout, paper: .cream,
                                 destinationSecond: !page.isMultiple(of: 2), reduced: reduced,
                                 depth: window.leftFraction(turn: 0)) {
                    SpreadReader(book: book, fontSize: CGFloat(points), page: binding, paper: .cream,
                                 format: layout.pages(for: .atlas),
                                 hinge: .unavailable, controlsVisible: false,
                                 topInset: 0, bottomInset: 0, leadingInset: 0, trailingInset: 0,
                                 citation: nil, annotations: [:], chapter: chapter,
                                 bindingLayout: layout, boundSecond: layout.readingSecond)
                        .frame(width: size.width / 2, height: size.height).clipped()
                        .overlay {
                            if let cue, cue == offset {
                                cueView(chapter, page, offset, layout.pages(for: .atlas))
                                    .onChange(of: cue, initial: true) { lastCue = cue }
                            }
                        }
                } partner: {
                    if let inline {
                        map(inline, embedded: true)
                    }
                } printed: {
                    resting.pageSlot(page - page % 2 + (layout.stacked ? 1 : 0))
                }
            }
            .frame(width: size.width, height: size.height)
                .overlay {
                    if inline == nil, let cue, cue == offset {
                        cueView(chapter, page, offset, layout)
                            .onChange(of: cue, initial: true) { lastCue = cue }
                        if let quotation, window.spread, page == window.base, page + 1 < strings.count,
                           NSMaxRange(quotation) > NSMaxRange(chapter.pages[page]) {
                            cueView(chapter, page + 1, offset, layout)
                        }
                    }
                    ReadingRibbon(layout: layout, second: inline != nil ? layout.readingSecond : spread && !page.isMultiple(of: 2),
                                  progress: (inserting || (!resumed && !resume.isEmpty)) ? 1 : 0, reduced: reduced)
                }
                .scaleEffect(scale).frame(width: size.width * scale, height: size.height * scale)
            Text("第 \(page+1) / \(strings.count) 页  ·  \(points) 号字" + (pin == offset ? "  ·  已夹签" : ""))
                .foregroundStyle(.white).font(.footnote.monospacedDigit())
                .accessibilityIdentifier("chapter-status").accessibilityValue(info)
            HStack {
                Button("字号") { inline = nil; points = points == 24 ? 16 : points + 4 }
                Button(spread ? "单页" : "双页") { inline = nil; spread.toggle() }
                Button("夹签") {
                    if let position = mark(offset) {
                        ribbon = position
                        withAnimation(.easeInOut(duration: 0.46)) { inserting = true }
                    }
                }
                Button("回到书签") { quotation = nil; resume = ribbon; cue = pin }.disabled(pin == nil)
                Button(inline == nil ? "星图" : "收起") {
                    if inline != nil { restoreSpread(); return }
                    let index = ChapterEvidence(key: Self.key, title: book.title, text: Self.text,
                                                subjects: book.text.subjects, pages: chapter.pages, shown: shown)
                    if spread { inline = index }
                    else { atlas = index }
                }.accessibilityIdentifier("chapter-atlas")
            }.font(.subheadline).controlSize(.small).buttonStyle(.bordered).tint(.cyan)
        }
        .frame(width: available.width, height: available.height)
        .allowsHitTesting(exitTicket == nil)
        .onChange(of: visible, initial: true) {
            var ranges = shown
            for range in visible { ranges.insert(integersIn: range.location..<NSMaxRange(range)) }
            if ranges != shown, let data = try? JSONEncoder().encode(ranges) { shownData = data }
        }
        .fullScreenCover(item: $atlas) { index in map(index, embedded: false) }
        .allowsHitTesting(!inserting && resumed)
        .task {
            guard !resumed else { return }
            guard !resume.isEmpty else { resumed = true; return }
            do { try await Task.sleep(for: .milliseconds(reduced ? 50 : 450)) } catch { return }
            withAnimation(.easeInOut(duration: reduced ? 0.12 : 0.85), completionCriteria: .removed) {
                resumed = true
            } completion: { cue = offset }
        }
        .task(id: cue) {
            guard cue != nil else { return }
            do { try await Task.sleep(for: .seconds(4)) } catch { return }
            withAnimation(.easeOut(duration: 0.32)) { cue = nil }
        }
        .task(id: inserting) {
            guard inserting else { return }
            do { try await Task.sleep(for: .milliseconds(940)) } catch { return }
            withAnimation(.easeInOut(duration: 0.38)) { inserting = false }
        }
    }
}
#endif
