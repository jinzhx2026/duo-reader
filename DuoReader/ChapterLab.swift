#if targetEnvironment(simulator)
import SwiftUI

/// A separate edition keeps the original shelf and page-indexed notes intact.
struct ChapterLab: View {
    private static let key = "simulator.sea.1"
    private static let text = ReflowLab.text
    @AppStorage("simulator.sea.resume") private var resume = Data()
    @AppStorage("simulator.sea.ribbon") private var ribbon = Data()
    @State private var points = 20
    @State private var spread = false
    @State private var inserting = false
    @Environment(\.accessibilityReduceMotion) private var reduced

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

    private func reader(_ chapter: ChapterPagination, _ page: Int, _ offset: Int, _ available: CGSize) -> some View {
        let size = spread ? CGSize(width: 951, height: 669) : CGSize(width: 446, height: 548)
        let layout = ReaderLayout(size: size, forceSpread: spread)
        let scale = min(1, min((available.width - 12) / size.width, (available.height - 104) / size.height))
        let strings = chapter.pages.map { (Self.text as NSString).substring(with: $0) }
        let book = Book(storageKey: Self.key, title: "海岸航记", author: "样书", color: .blue,
                        text: LibraryText(subjects: ["潮水", "地图", "灯塔"], pages: strings))
        let pin = place(ribbon)
        let binding = Binding<Int>(get: { page }, set: { index in
            if chapter.pages.indices.contains(index), let position = mark(chapter.pages[index].location) {
                resume = position
            }
        })
        let info = "page=\(page+1) total=\(strings.count) offset=\(offset) pin=\(pin ?? -1) font=\(points) spread=\(spread)"
        return VStack(spacing: 14) {
            SpreadReader(book: book, fontSize: CGFloat(points), page: binding, paper: .cream,
                         format: layout, hinge: .unavailable, controlsVisible: false,
                         topInset: 0, bottomInset: 0, leadingInset: 0, trailingInset: 0,
                         citation: nil, annotations: [:], chapter: chapter)
                .frame(width: size.width, height: size.height)
                .overlay {
                    ReadingRibbon(layout: layout, second: spread && !page.isMultiple(of: 2),
                                  progress: inserting ? 1 : 0, reduced: reduced)
                }
                .scaleEffect(scale).frame(width: size.width * scale, height: size.height * scale)
            Text("第 \(page+1) / \(strings.count) 页  ·  \(points) 号字" + (pin == offset ? "  ·  已夹签" : ""))
                .foregroundStyle(.white).font(.footnote.monospacedDigit())
                .accessibilityIdentifier("chapter-status").accessibilityValue(info)
            HStack {
                Button("字号") { points = points == 24 ? 16 : points + 4 }
                Button(spread ? "单页" : "双页") { spread.toggle() }
                Button("夹签") {
                    if let position = mark(offset) {
                        ribbon = position
                        withAnimation(.easeInOut(duration: 0.46)) { inserting = true }
                    }
                }
                Button("回到书签") { resume = ribbon }.disabled(pin == nil)
            }.buttonStyle(.bordered).tint(.cyan)
        }
        .frame(width: available.width, height: available.height)
        .allowsHitTesting(!inserting)
        .task(id: inserting) {
            guard inserting else { return }
            do { try await Task.sleep(for: .milliseconds(940)) } catch { return }
            withAnimation(.easeInOut(duration: 0.38)) { inserting = false }
        }
    }
}
#endif
