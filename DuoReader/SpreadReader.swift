import SwiftUI
import MetalKit

// 圆柱卷曲与抓角倾斜参考 harism/android-pagecurl 的公开原理，
// 共享顶点、双面打印和深度遮挡用原生 Metal 实现。
struct SpreadReader: View {
    let book: Book
    var fontSize: CGFloat = 20
    @Binding var page: Int
    let paper: PaperTone
    let format: ReaderLayout
    let controlsVisible: Bool
    let topInset: CGFloat
    let bottomInset: CGFloat
    let citation: ReadingDestination?
    let annotations: [Int: ReadingAnnotation]
    @State private var drag: CGFloat = 0
    @State private var resumed: CGFloat = 0
    @State private var landing: PageLanding?
    @State private var grabYNorm: CGFloat = 0.85
    @Environment(\.displayScale) private var displayScale
    @State private var renderer: PaperRenderer?
    @State private var leafImages: [Int: MTLTexture] = [:]
    @State private var paperStock: MTLTexture?
    private var flipDemo: Bool { ProcessInfo.processInfo.arguments.contains("-flip") }

    private struct LeafLayout: Equatable {
        let window: ReadingWindow
        let format: ReaderLayout
        let controlsVisible: Bool
        let top: CGFloat
        let bottom: CGFloat
        let scale: CGFloat
        let fontSize: CGFloat
        let paper: PaperTone
        let citation: ReadingDestination?
        let annotations: [Int: ReadingAnnotation]
    }

    var body: some View {
        let spread = format.spread
        let window = ReadingWindow(count: book.pages.count, spread: spread, anchor: page)
        let layout = LeafLayout(window: window, format: format, controlsVisible: controlsVisible,
                                top: topInset, bottom: bottomInset, scale: displayScale, fontSize: fontSize, paper: paper, citation: citation, annotations: annotations)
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
                    reader(spread: spread, base: window.base,
                           p: amount < 0 ? 1 + amount : amount, back: amount < 0)
                }
            }
        }
        .overlay {
            if !flipDemo {
                Color.clear
                    .contentShape(Rectangle())
                    .gesture(turnGesture(window))
            }
        }
        // Committing a turn must not depend on a particular display tick.
        // A re-grab or layout change cancels this exact landing.
        .task(id: landing?.start) { @MainActor in
            guard let current = landing else { return }
            let remaining = max(0, current.duration - Date().timeIntervalSince(current.start))
            do { try await Task.sleep(for: .seconds(remaining)) } catch { return }
            guard !Task.isCancelled, landing?.start == current.start else { return }
            drag = 0
            landing = nil
            if let target = current.target { page = target }
        }
        .onChange(of: layout, initial: true) {
            drag = 0
            resumed = 0
            landing = nil
        }
        .task(id: layout) { @MainActor in
            await Task.yield()
            if !Task.isCancelled { renderLeaf(layout) }
        }
    }

    private func turnGesture(_ window: ReadingWindow) -> some Gesture {
        DragGesture(minimumDistance: 6)
            .onChanged { value in
                if let current = landing {
                    resumed = current.progress(at: Date())
                    landing = nil
                }
                let cross = format.stacked ? value.location.x : value.location.y
                grabYNorm = min(1, max(0, cross / max(format.crossLength, 1)))
                let amount = min(1, max(-1, resumed + format.dragProgress(value.translation)))
                drag = window.target(for: amount) == nil ? 0 : amount
            }
            .onEnded { value in
                let end = min(1, max(-1, resumed + format.dragProgress(value.translation)))
                let projected = resumed + format.dragProgress(value.predictedEndTranslation)
                resumed = 0
                guard window.target(for: end) != nil else { drag = 0; return }
                drag = end
                landing = PageLanding(start: Date(), from: end, projected: projected, window: window)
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
        let leaf = TurningLeaf(base: base, spread: spread, backward: back)
        let reverse = leaf.back.flatMap { leafImages[$0] } ?? (spread ? nil : paperStock)
        let active = (back || p > 0) && leafImages[leaf.front] != nil && reverse != nil
        return ZStack {
            let slots = format.stacked ? AnyLayout(VStackLayout(spacing: 0)) : AnyLayout(HStackLayout(spacing: 0))
            slots {
                if spread {
                    pageSlot(active ? leaf.underLeft : base)
                        .frame(width: format.pageSize.width, height: format.pageSize.height)
                }
                pageSlot(active ? leaf.underRight : (spread ? base + 1 : base))
                    .frame(width: format.pageSize.width, height: format.pageSize.height)
            }
            if active, let f = leafImages[leaf.front], let b = reverse {
                curlLeaf(front: f, back: b, p: p, backward: back)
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

    @ViewBuilder private func curlLeaf(front: MTLTexture, back: MTLTexture, p: CGFloat, backward: Bool) -> some View {
        if let renderer {
            let mesh = CurlMesh(progress: p, grab: flipDemo ? 0.88 : grabYNorm, layout: format, backward: backward)
            ZStack {
                Path { path in
                    path.addLines(mesh.silhouette)
                    path.closeSubpath()
                }
                .fill(.black.opacity(0.30 * sin(Double.pi * Double(p))))
                .blur(radius: 16).offset(y: 10)
                PaperSurface(renderer: renderer, mesh: mesh, front: front, back: back)
            }
            .frame(width: format.size.width, height: format.size.height)
            .clipped()
            .allowsHitTesting(false)
        }
    }

    @MainActor private func renderLeaf(_ layout: LeafLayout) {
        let size = layout.format.pageSize
        guard size.width > 10, size.height > 10 else { leafImages = [:]; return }
        guard let renderer = self.renderer ?? PaperRenderer() else {
            reportPreparation("Metal paper pipeline unavailable")
            leafImages = [:]
            return
        }
        self.renderer = renderer
        // A single visible page reveals its destination underneath. Keep
        // the arched reverse in the selected stock, shaded by the same mesh.
        paperStock = nil
        if !layout.format.spread {
            let swatch = ImageRenderer(content: paperColor.frame(width: 16, height: 16))
            swatch.isOpaque = true
            if let pixels = swatch.cgImage {
                do {
                    paperStock = try renderer.texture(pixels)
                } catch {
                    print("DuoReader: cannot create paper stock: \(error)")
                }
            }
        }
        var textures: [Int: MTLTexture] = [:]
        for i in layout.window.texturePages {
            let image = ImageRenderer(content: pageView(i).frame(width: size.width, height: size.height))
            image.isOpaque = true
            image.scale = displayScale
            guard let pixels = image.cgImage else { continue }
            do {
                textures[i] = try renderer.texture(pixels)
            } catch {
                print("DuoReader: cannot create page texture \(i): \(error)")
            }
        }
        leafImages = textures
        let ready = textures.count == layout.window.texturePages.count &&
            (layout.format.spread || paperStock != nil)
        reportPreparation("ready=\(ready) count=\(textures.count) size=\(size) GPU=\(renderer.device.name)")
    }

    private func reportPreparation(_ message: String) {
        #if targetEnvironment(simulator)
        guard flipDemo else { return }
        let output = FileManager.default.temporaryDirectory.appendingPathComponent("leaf-state")
        try? message.write(to: output, atomically: true, encoding: .utf8)
        #endif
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

    private func printedText(_ i: Int) -> Text {
        let here = citation?.address == PageAddress(book: book.storageKey, page: i)
        guard annotations[i] != nil || here else { return Text(book.pages[i]) }
        var body = AttributedString(book.pages[i])
        if here, let citation, let range = body.range(of: citation.quote) {
            body[range].backgroundColor = Color(red: 0.76, green: 0.91, blue: 0.97)
        }
        if let note = annotations[i], let range = body.range(of: note.quote) {
            body[range].backgroundColor = note.important
                ? Color(red: 1, green: 0.84, blue: 0.52)
                : Color(red: 1, green: 0.93, blue: 0.77)
            if note.important { body[range].underlineStyle = .single }
        }
        return Text(body)
    }

    func pageView(_ i: Int) -> some View {
        let vertical = format.stacked ? format.foldInset + 10 : 0
        let horizontal = format.stacked ? 22 : max(22, format.foldInset + 10)
        let compact = format.pageSize.height < 540
        return VStack(alignment: .leading, spacing: compact ? 5 : 10) {
            Text("《\(book.title)》·\(book.author)").font(.caption).foregroundStyle(Color(red: 0.10, green: 0.32, blue: 0.39))
            printedText(i).font(.system(size: fontSize, design: .serif)).lineSpacing(compact ? 3 : 6)
                .minimumScaleFactor(0.75)
            Spacer()
            HStack(spacing: 10) {
                Text("\(i + 1) / \(book.pages.count)").font(.caption).foregroundColor(.secondary)
                    .accessibilityIdentifier("page-\(i + 1)")
                if let annotation = annotations[i] {
                    Image(systemName: annotation.important ? "star.fill" : "pencil")
                        .font(.caption).foregroundStyle(Color(red: 0.56, green: 0.34, blue: 0.08))
                        .accessibilityLabel(annotation.important ? "重点笔记" : "本页有笔记")
                }
            }
        }
        .padding(.horizontal, horizontal)
        .padding(.top, max(vertical, topInset + (controlsVisible ? 60 : 14)))
        .padding(.bottom, max(vertical, bottomInset + (controlsVisible ? 110 : 14)))
        .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .topLeading)
        .background(paperColor)
        .environment(\.colorScheme, .light)
    }
}
