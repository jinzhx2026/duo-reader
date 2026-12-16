#if targetEnvironment(simulator)
import SwiftUI
import CoreText

/// Standalone layout proof. No changes to the real shelf, notes or fixed editions.
struct ReflowLab: View {
    @State private var points = 20
    @State private var spread = false
    @AppStorage("simulator.reflow.location") private var stored = Data()
    private static let sentence = "潮水退去以后，石阶上的字才显出来。"
    private static let text = (1...64).map { n in
        let body = [
            "清早，雾罩着码头。船夫把缆绳从木桩上解下来，隔着水面向我招了招手。岸边那条石路一年只有几天露出水面，路的尽头是旧邮局。",
            "渡船靠岸的时候，邮差正把木箱一个个搬到廊下。他说最后一封信落了水，收信人的名字已经看不清了，只有邮戳上的月份依然清楚。",
            "我把抄下的地名同旧地图逐一比对。几条街道已经改了名字，海堤外的那座灯塔还在原处。夜里，窗边传来短促的汽笛声。",
            "回到旅店，我翻开随身带来的本子。纸角沾着细沙，夹在里面的车票已经褪色。窗外下起了雨，远处的灯光在屋顶上轻轻移动。"
        ][n % 4]
        let note = n == 5 || n == 42 ? sentence : ""
        return "　　航记第\(n)日。\(note)\(body)"
    }.joined(separator: "\n")
    private static let target = (text as NSString).range(of: sentence, options: .backwards)

    private var layout: some View {
        let size = spread ? CGSize(width: 396, height: 485) : CGSize(width: 380, height: 430)
        let style = NSMutableParagraphStyle()
        style.lineSpacing = 7
        let font = UIFont.systemFont(ofSize: CGFloat(points))
        let paper = NSMutableAttributedString(string: Self.text,
            attributes: [.font: font, .paragraphStyle: style, .foregroundColor: UIColor(white: 0.16, alpha: 1)])
        paper.addAttribute(.foregroundColor, value: UIColor.systemTeal, range: Self.target)
        let location = PassageLocation(edition: "demo", chapter: "sea", revision: "1", text: Self.text, selection: Self.target)
        let data = stored.isEmpty ? (try? JSONEncoder().encode(location)) : stored
        let saved = data.flatMap { try? JSONDecoder().decode(PassageLocation.self, from: $0) }
        let resolved = saved?.resolve(edition: "demo", chapter: "sea", revision: "1", text: Self.text)
        let edited = "增订序言。🛶" + Self.text
        let shifted = saved?.resolve(edition: "demo", chapter: "sea", revision: "2", text: edited)
        let ambiguous = saved?.resolve(edition: "demo", chapter: "sea", revision: "2", text: Self.text + Self.text)
        let foreign = saved?.resolve(edition: "other", chapter: "sea", revision: "1", text: Self.text)
        return Group {
            if let edition = ChapterPagination(paper, size: size), let resolved, resolved == Self.target,
               shifted == (edited as NSString).range(of: Self.sentence, options: .backwards),
               ambiguous == nil, foreign == nil,
               edition.pages.map({ (Self.text as NSString).substring(with: $0) }).joined() == Self.text,
               let index = edition.page(at: resolved.location) {
                let window = ReadingWindow(count: edition.pages.count, spread: spread, anchor: index)
                let info = "字号 \(points) · 第 \(index+1) / \(edition.pages.count) 页 · 位置 \(resolved.location)"
                VStack(spacing: 16) {
                    HStack(spacing: 1) {
                        ForEach(window.base..<min(window.base + window.step, window.count), id: \.self) { page in
                            VStack(spacing: 14) {
                                Text("海岸航记　·　潮汐").font(.caption)
                                Canvas { context, _ in
                                    context.withCGContext { cg in
                                        cg.textMatrix = .identity
                                        cg.translateBy(x: 0, y: size.height)
                                        cg.scaleBy(x: 1, y: -1)
                                        CTFrameDraw(edition.frame(page), cg)
                                    }
                                }.frame(width: size.width, height: size.height)
                                Text("\(page+1)").font(.footnote)
                            }.padding(18).background { BookPaper(tone: .cream) }
                        }
                    }
                    .scaleEffect(spread ? 0.50 : 1)
                    .frame(width: 430, height: spread ? 300 : 535).allowsHitTesting(false)
                    Text(info + (stored.isEmpty ? "" : " · 已存")).font(.footnote.monospacedDigit()).accessibilityIdentifier("reflow-status")
                    HStack {
                        Button("保存原句") { if let data { stored = data } }
                        Button("字号") { points = points == 24 ? 16 : points + 4 }
                        Button(spread ? "单页" : "双页") { spread.toggle() }
                    }.buttonStyle(.bordered)
                }
            } else { Text("无法唯一定位原句") }
        }
    }
    var body: some View {
        GeometryReader { proxy in
            // Duo reserves a side strip for status items. Fit the complete
            // proof sheet inside the remaining safe area without repaginating.
            let scale = min(1, min(proxy.size.width / 454, proxy.size.height / 656))
            layout.frame(width: 430, height: 632)
                .scaleEffect(scale)
                .position(x: proxy.size.width / 2, y: proxy.size.height / 2)
        }.preferredColorScheme(.light)
    }
}
#endif
