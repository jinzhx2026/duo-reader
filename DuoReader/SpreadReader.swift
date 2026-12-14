import SwiftUI

// 软纸翻页（验收第7项）：解析圆柱卷曲网格，替代整页 rotation3DEffect 硬纸板旋转。
// 借鉴原理（不移植源码）：harism/android-pagecurl 的圆柱模型+scan-line 细分
// （curl 区 x=r·sinθ, z=r−r·cosθ，三区：平坦/卷曲/已翻转）、PARC 锥面变形
// （抓角处折线倾斜、角部先弧起）；Apple LowLevelMesh 官方示例的平面网格逐顶点
// 变形思路，本轮以 Canvas 网格切片原生落地（文字页预渲染为纹理图后逐格采样）。
// iOS 27 ClothBodyComponent 需 Reality Composer Pro authored 仿真网格并绘制
// motion types，跟手确定性与双面文字不可控，A/B 后不选（见台账第9轮）。
struct SpreadReader: View {
    let book: Book
    var fontSize: CGFloat = 17
    @Binding var page: Int
    let paper: PaperTone
    let format: ReaderLayout
    let controlsVisible: Bool
    @State private var drag: CGFloat = 0
    @State private var landing: PageLanding?
    @State private var grabYNorm: CGFloat = 0.85
    @State private var leafImages: [Int: UIImage] = [:]
    private var flipDemo: Bool { ProcessInfo.processInfo.arguments.contains("-flip") }

    private struct LeafLayout: Equatable {
        let window: ReadingWindow
        let format: ReaderLayout
        let controlsVisible: Bool
        let fontSize: CGFloat
        let paper: PaperTone
    }

    var body: some View {
        let spread = format.spread
        let window = ReadingWindow(count: book.pages.count, spread: spread, anchor: page)
        let layout = LeafLayout(window: window, format: format, controlsVisible: controlsVisible,
                                fontSize: fontSize, paper: paper)
        ZStack {
            if flipDemo {
                DemoTimeline { elapsed in
                    let d = demoState(at: elapsed, spread: spread)
                    reader(spread: spread,
                           base: d.base, p: d.p, back: d.back)
                }
            } else {
                TimelineView(.animation(paused: landing == nil)) { tick in
                    let amount = landing?.progress(at: tick.date) ?? drag
                    let done = landing.map { tick.date.timeIntervalSince($0.start) >= $0.duration } ?? false
                    reader(spread: spread, base: window.base,
                           p: amount < 0 ? 1 + amount : amount, back: amount < 0)
                        .onChange(of: done) {
                            if done, let landing {
                                drag = 0
                                self.landing = nil
                                if let target = landing.target { page = target }
                            }
                        }
                }
            }
        }
        .contentShape(Rectangle())
        .gesture(DragGesture(minimumDistance: 6)
            .onChanged { v in
                guard !flipDemo, landing == nil else { return }
                grabYNorm = min(1, max(0, (format.stacked ? v.startLocation.x : v.startLocation.y) / max(format.crossLength, 1)))
                let amount = min(1, max(-1, -(format.stacked ? v.translation.height : v.translation.width) / max(format.turnLength, 1)))
                drag = window.target(for: amount) == nil ? 0 : amount
            }
            .onEnded { v in
                guard landing == nil, drag != 0 else { return }
                landing = PageLanding(start: Date(), from: drag,
                                      projected: -(format.stacked ? v.predictedEndTranslation.height : v.predictedEndTranslation.width) / max(format.turnLength, 1),
                                      window: window)
            })
        .onChange(of: layout, initial: true) {
            drag = 0
            landing = nil
            renderLeaf(layout)
        }
    }

    // 脚本化演示：4 秒循环，前翻（抓右下角）→ 停留 → 后翻回 → 复位，供 CI 分段取帧
    func demoState(at elapsed: TimeInterval, spread: Bool) -> (base: Int, p: CGFloat, back: Bool) {
        let t = elapsed.truncatingRemainder(dividingBy: 4)
        func smooth(_ x: Double) -> CGFloat { let u = min(1, max(0, x)); return CGFloat(u * u * (3 - 2 * u)) }
        if t < 1.6 { return (2, smooth(t / 1.6), false) }
        if t < 2.0 { return (2, 1, false) }
        if t < 3.6 { return (spread ? 4 : 3, 1 - smooth((t - 2.0) / 1.6), true) }
        return (2, 0, false)
    }

    // p 为卷曲进度（0 平坦在右 → 1 翻完贴左）；back 表示后翻（叶为上一张）
    func reader(spread: Bool, base: Int, p: CGFloat, back: Bool) -> some View {
        let front = back ? base - 1 : (spread ? base + 1 : base)
        let leafBack = front + 1
        let active = (back || p > 0) && leafImages[front] != nil && leafImages[leafBack] != nil
        let underLeft = back ? base - 2 : base
        let underRight = spread ? (back ? base + 1 : base + 3) : (back ? base : base + 1)
        return ZStack {
            let slots = format.stacked ? AnyLayout(VStackLayout(spacing: 0)) : AnyLayout(HStackLayout(spacing: 0))
            slots {
                if spread {
                    pageSlot(active ? underLeft : base)
                        .frame(width: format.pageSize.width, height: format.pageSize.height)
                }
                pageSlot(active ? underRight : (spread ? base + 1 : base))
                    .frame(width: format.pageSize.width, height: format.pageSize.height)
            }
            if active, let f = leafImages[front], let b = leafImages[leafBack] {
                curlLeaf(front: f, back: b, spineX: spread ? format.turnLength : 0,
                         pageW: format.turnLength, height: format.crossLength, p: p)
            }
            if spread {
                let band = Gradient(colors: [.clear, .black.opacity(0.14), .black.opacity(0.28),
                                             .black.opacity(0.14), .clear])
                Rectangle()
                    .fill(LinearGradient(gradient: band, startPoint: format.stacked ? .top : .leading,
                                         endPoint: format.stacked ? .bottom : .trailing))
                    .frame(width: format.stacked ? format.size.width : 28,
                           height: format.stacked ? 28 : format.size.height)
                    .allowsHitTesting(false)
            }
        }
    }

    // 圆柱卷曲网格：材料坐标 s∈[0,W]（0=书脊），θ(s) 由平坦 0 经卷曲区升至 π，
    // 投影 X(s)=∫cosθ ds（书脊钉住 X(0)=0），抓角侧折线提前（对角扭转）。
    func curlLeaf(front: UIImage, back: UIImage, spineX: CGFloat,
                  pageW W: CGFloat, height H: CGFloat, p: CGFloat) -> some View {
        Canvas { ctx, _ in
            let transpose = CGAffineTransform(a: 0, b: 1, c: 1, d: 0, tx: 0, ty: 0)
            if format.stacked { ctx.concatenate(transpose) }
            // 列数 48：压缩区单格更窄，减轻 θ≈π/2 灰带与文字重影（第11轮帧证）
            let cols = 48, rows = 36
            let grab = flipDemo ? 0.88 : grabYNorm
            let radius = W * 0.17 * pow(sin(.pi * min(p * 1.15, 1)), 0.7)
            let curlLen = max(.pi * radius, 1)
            // 每行列边界投影位置
            var xs: [[CGFloat]] = [], thetas: [[CGFloat]] = []
            for r in 0..<rows {
                let yNorm = (CGFloat(r) + 0.5) / CGFloat(rows)
                let lead = W * 0.20 * sin(.pi * p) * (grab - yNorm)  // 抓角侧先弧起
                let a = W * (1 - p) - curlLen / 2 + lead
                var rowX: [CGFloat] = [0], rowT: [CGFloat] = []
                var x: CGFloat = 0
                for c in 0..<cols {
                    let sMid = W * (CGFloat(c) + 0.5) / CGFloat(cols)
                    let u = min(1, max(0, (sMid - a) / curlLen))
                    let theta = .pi * u * u * (3 - 2 * u)
                    rowT.append(theta)
                    x += cos(theta) * W / CGFloat(cols)
                    rowX.append(x)
                }
                xs.append(rowX); thetas.append(rowT)
            }
            // 卷起页的投影阴影（轮廓偏移+模糊）
            var outline = Path()
            outline.move(to: CGPoint(x: spineX + xs[0][0], y: 14))
            for c in 0...cols { outline.addLine(to: CGPoint(x: spineX + xs[0][c], y: 14)) }
            for c in stride(from: cols, through: 0, by: -1) {
                outline.addLine(to: CGPoint(x: spineX + xs[rows - 1][c], y: H + 6))
            }
            outline.closeSubpath()
            ctx.drawLayer { layer in
                layer.addFilter(.blur(radius: 16))
                layer.fill(outline, with: .color(.black.opacity(0.30 * sin(.pi * p))))
            }
            // 逐格采样正/背面纹理；θ>π/2 显示背面（镜像采样）
            let ds = W / CGFloat(cols), rowH = H / CGFloat(rows)
            for r in 0..<rows {
                for c in 0..<cols {
                    let theta = thetas[r][c]
                    let x0 = spineX + xs[r][c], x1 = spineX + xs[r][c + 1]
                    // 窄格不跳过：θ≈π/2 处投影宽≈0，跳过会留白缝（第10轮帧证）；
                    // 给最小宽 1.2 居中绘制。外扩只留 0.3/侧封发丝缝，过大外扩
                    // 会让相邻格不同缩放的文字互相叠印成压缩区重影。
                    let projW = abs(x1 - x0)
                    let drawW = max(projW + 0.6, 1.2)
                    let dest = CGRect(x: (x0 + x1) / 2 - drawW / 2,
                                      y: CGFloat(r) * rowH - 0.3,
                                      width: drawW, height: rowH + 0.6)
                    let isBack = theta > .pi / 2
                    let srcX = isBack ? W - ds * CGFloat(c + 1) : ds * CGFloat(c)
                    // 采样缩放按真实投影宽算（窄格下限只补覆盖、不放大采样，
                    // 避免 θ≈π/2 处把整格文字硬撑成糊带）
                    let scaleX = max(projW, 0.35) / ds
                    var cell = ctx
                    cell.clip(to: Path(dest))
                    let bounds = CGRect(x: dest.midX - (srcX + ds / 2) * scaleX, y: 0,
                                        width: W * scaleX, height: H)
                    if format.stacked { cell.concatenate(transpose) }
                    cell.draw(Image(uiImage: isBack ? back : front).interpolation(.high),
                              in: format.stacked ? bounds.applying(transpose) : bounds)
                    if format.stacked { cell.concatenate(transpose) }
                    // 法线光影：侧对光源最暗，正/背面朝向读者最亮
                    let shade = 0.18 * pow(sin(theta), 2.5)
                    if shade > 0.01 { cell.fill(Path(dest), with: .color(.black.opacity(shade))) }
                }
            }
        }
        .allowsHitTesting(false)
    }

    @MainActor private func renderLeaf(_ layout: LeafLayout) {
        let size = layout.format.pageSize
        guard size.width > 10, size.height > 10 else { leafImages = [:]; return }
        var images: [Int: UIImage] = [:]
        for i in layout.window.texturePages {
            let renderer = ImageRenderer(content: pageView(i).frame(width: size.width, height: size.height))
            renderer.scale = 2
            images[i] = renderer.uiImage
        }
        leafImages = images
    }

    @ViewBuilder private func pageSlot(_ index: Int) -> some View {
        if book.pages.indices.contains(index) {
            pageView(index)
        } else {
            // The unmatched right leaf of an odd-length book has no duplicate text.
            paperColor
        }
    }

    private var paperColor: Color { paper.color }

    func pageView(_ i: Int) -> some View {
        let vertical = format.stacked ? format.foldInset + 10 : 0
        let horizontal = format.stacked ? 28 : max(28, format.foldInset + 10)
        let compact = format.pageSize.height < 540
        return VStack(alignment: .leading, spacing: compact ? 6 : 14) {
            Text("《\(book.title)》·\(book.author)").font(.caption).foregroundColor(.cyan.opacity(0.8))
            Text(book.pages[i]).font(.system(size: fontSize, design: .serif)).lineSpacing(compact ? 4 : 8)
                .minimumScaleFactor(0.75)
            Spacer()
            Text("\(i + 1) / \(book.pages.count)").font(.caption).foregroundColor(.secondary)
                .accessibilityIdentifier("page-\(i + 1)")
        }
        .padding(.horizontal, horizontal)
        .padding(.top, max(vertical, controlsVisible ? 60 : 20))
        .padding(.bottom, max(vertical, controlsVisible ? 110 : 46))
        .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .topLeading)
        .background(paperColor)
        .environment(\.colorScheme, .light)
    }
}
