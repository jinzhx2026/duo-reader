import SwiftUI

// 软纸翻页（验收第7项）：解析圆柱卷曲网格，替代整页 rotation3DEffect 硬纸板旋转。
// 借鉴原理（不移植源码）：harism/android-pagecurl 的圆柱模型+scan-line 细分
// （curl 区 x=r·sinθ, z=r−r·cosθ，三区：平坦/卷曲/已翻转）、PARC 锥面变形
// （抓角处折线倾斜、角部先弧起）；Apple LowLevelMesh 官方示例的平面网格逐顶点
// 变形思路，本轮以 Canvas 网格切片原生落地（文字页预渲染为纹理图后逐格采样）。
// iOS 27 ClothBodyComponent 需 Reality Composer Pro authored 仿真网格并绘制
// motion types，跟手确定性与双面文字不可控，A/B 后不选（见台账第9轮）。
struct SpreadReader: View {
    let book: Book; var fontSize: CGFloat = 17
    @State private var page = ProcessInfo.processInfo.arguments.contains("-flip") ? 2 : 0
    @State private var progress: CGFloat = 0        // 0 平坦 → 1 翻完（前翻）
    @State private var backProgress: CGFloat = 0    // 0 未动 → 1 后翻完成
    @State private var grabYNorm: CGFloat = 0.85    // 抓取点纵向位置（0 顶 1 底）
    @State private var leafImages: [Int: UIImage] = [:]
    @State private var renderedSize: CGSize = .zero
    private var flipDemo: Bool { ProcessInfo.processInfo.arguments.contains("-flip") }

    var body: some View {
        GeometryReader { geo in
            let spread = geo.size.width > 600 || ProcessInfo.processInfo.arguments.contains("-spread")
            let pageW = spread ? geo.size.width / 2 : geo.size.width
            ZStack {
                Color(red: 0.08, green: 0.06, blue: 0.04).ignoresSafeArea()
                if flipDemo {
                    DemoTimeline { elapsed in
                        let d = demoState(at: elapsed, spread: spread)
                        reader(spread: spread, pageW: pageW, size: geo.size,
                               base: d.base, p: d.p, back: d.back)
                    }
                } else {
                    reader(spread: spread, pageW: pageW, size: geo.size, base: page,
                           p: backProgress > 0.001 ? 1 - backProgress : progress,
                           back: backProgress > 0.001)
                }
            }
            .gesture(DragGesture(minimumDistance: 6)
                .onChanged { v in
                    grabYNorm = min(1, max(0, v.startLocation.y / max(geo.size.height, 1)))
                    if v.translation.width > 0 && page > 0 {
                        backProgress = min(1, v.translation.width / max(pageW, 1))
                        progress = 0
                    } else {
                        progress = min(1, max(0, -v.translation.width / max(pageW, 1)))
                        backProgress = 0
                    }
                }
                .onEnded { _ in
                    let step = spread ? 2 : 1
                    if backProgress > 0.001 {
                        finishBack(go: backProgress > 0.35, step: step)
                    } else {
                        finishFlip(go: progress > 0.35, step: step)
                    }
                })
            .onAppear { renderLeaf(spread: spread, pageW: pageW, height: geo.size.height) }
            .onChange(of: page) { renderLeaf(spread: spread, pageW: pageW, height: geo.size.height) }
            .onChange(of: geo.size) { renderLeaf(spread: spread, pageW: pageW, height: geo.size.height) }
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

    func finishBack(go: Bool, step: Int) {
        let from = backProgress, to: CGFloat = go ? 1 : 0
        Task { @MainActor in
            for i in 1...24 {
                let x = CGFloat(i) / 24
                backProgress = from + (to - from) * (x * x * (3 - 2 * x))
                try? await Task.sleep(nanoseconds: 16_000_000)
            }
            if go { page = max(page - step, 0) }
            backProgress = 0
        }
    }

    func finishFlip(go: Bool, step: Int) {
        let from = progress, to: CGFloat = go ? 1 : 0
        Task { @MainActor in
            for i in 1...24 {
                let x = CGFloat(i) / 24
                progress = from + (to - from) * (x * x * (3 - 2 * x))
                try? await Task.sleep(nanoseconds: 16_000_000)
            }
            if go { page = min(page + step, book.pages.count - 1) }
            progress = 0
        }
    }

    // p 为卷曲进度（0 平坦在右 → 1 翻完贴左）；back 表示后翻（叶为上一张）
    func reader(spread: Bool, pageW: CGFloat, size: CGSize, base: Int, p: CGFloat, back: Bool) -> some View {
        let front = back ? base - 1 : (spread ? base + 1 : base)
        let leafBack = front + 1
        let active = p > 0.001
        let underLeft = back ? base - 2 : base
        let underRight = spread ? (back ? base + 1 : base + 3) : (back ? base : base + 1)
        let last = book.pages.count - 1
        return ZStack {
            HStack(spacing: 0) {
                if spread { pageView(min(max(active ? underLeft : base, 0), last)).frame(width: pageW) }
                pageView(min(max(active ? underRight : (spread ? base + 1 : base), 0), last))
                    .frame(width: pageW)
            }
            if active, let f = leafImages[front], let b = leafImages[leafBack] {
                curlLeaf(front: f, back: b, spineX: spread ? pageW : 0,
                         pageW: pageW, height: size.height, p: p)
            }
            if spread {
                // 中缝只作浅凹提示：过宽过暗会在翻页时读成灰带（第10轮帧证）；
                // 纵向裁至页区内并两端渐隐，不纵贯全高压过上下控件（第11轮帧证）
                Rectangle().fill(LinearGradient(colors: [.clear, .black.opacity(0.14), .black.opacity(0.28), .black.opacity(0.14), .clear], startPoint: .leading, endPoint: .trailing))
                    .frame(width: 28, height: size.height * 0.88)
                    .mask(LinearGradient(stops: [.init(color: .clear, location: 0),
                                                 .init(color: .black, location: 0.08),
                                                 .init(color: .black, location: 0.92),
                                                 .init(color: .clear, location: 1)],
                                         startPoint: .top, endPoint: .bottom))
                    .allowsHitTesting(false)
            }
        }
    }

    // 圆柱卷曲网格：材料坐标 s∈[0,W]（0=书脊），θ(s) 由平坦 0 经卷曲区升至 π，
    // 投影 X(s)=∫cosθ ds（书脊钉住 X(0)=0），抓角侧折线提前（对角扭转）。
    func curlLeaf(front: UIImage, back: UIImage, spineX: CGFloat,
                  pageW W: CGFloat, height H: CGFloat, p: CGFloat) -> some View {
        Canvas { ctx, _ in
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
                    cell.draw(Image(uiImage: isBack ? back : front).interpolation(.high),
                              in: CGRect(x: dest.midX - (srcX + ds / 2) * scaleX, y: 0,
                                         width: W * scaleX, height: H))
                    // 法线光影：侧对光源最暗，正/背面朝向读者最亮
                    let shade = 0.18 * pow(sin(theta), 2.5)
                    if shade > 0.01 { cell.fill(Path(dest), with: .color(.black.opacity(shade))) }
                }
            }
        }
        .allowsHitTesting(false)
    }

    @MainActor func renderLeaf(spread: Bool, pageW: CGFloat, height: CGFloat) {
        let size = CGSize(width: pageW, height: height)
        guard pageW > 10, height > 10 else { return }
        let front = spread ? page + 1 : page
        if renderedSize != size { leafImages = [:]; renderedSize = size }
        for i in [front, front + 1, page - 1, page] where i >= 0 && leafImages[i] == nil {
            let renderer = ImageRenderer(content:
                pageView(min(i, book.pages.count - 1)).frame(width: pageW, height: height))
            renderer.scale = 2
            if let img = renderer.uiImage { leafImages[i] = img }
        }
    }

    func pageView(_ i: Int) -> some View {
        // 浮动控件避让（验收第8项）：借 Aceternity Floating Dock 固定底栏 +
        // Apple HIG 浮动 chrome 原理——纸面背景满屏，内容内缩避开悬浮控件，
        // 使末行与页码在 Dock 之上完整可读（第12轮帧证 Dock 压末行/页码、
        // 顶栏压页眉）。顶栏占顶部约 50pt、Dock+圆点占底部约 98pt，
        // 故内容上缩 64、下缩 110；翻页纹理同走 pageView，正/背面一致。
        VStack(alignment: .leading, spacing: 14) {
            Text("《\(book.title)》·\(book.author)").font(.caption).foregroundColor(.cyan.opacity(0.8))
            Text(book.pages[i]).font(.system(size: fontSize, design: .serif)).lineSpacing(8)
            Spacer()
            Text("\(i + 1) / \(book.pages.count)").font(.caption).foregroundColor(.secondary)
                .accessibilityIdentifier("page-\(i + 1)")
        }.padding(.horizontal, 28).padding(.top, 64).padding(.bottom, 110)
        .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .topLeading)
        .background(Color(red: 0.985, green: 0.98, blue: 0.965))
    }
}
