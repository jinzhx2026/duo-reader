import SwiftUI
import MetalKit
import CoreText

// 圆柱卷曲与抓角倾斜参考 harism/android-pagecurl 的公开原理，
// 共享顶点、双面打印和深度遮挡用原生 Metal 实现。
struct SpreadReader: View {
    let book: Book
    var fontSize: CGFloat = 20
    @Binding var page: Int
    let paper: PaperTone
    let format: ReaderLayout
    let hinge: ReaderHinge
    let controlsVisible: Bool
    let topInset: CGFloat
    let bottomInset: CGFloat
    let leadingInset: CGFloat
    let trailingInset: CGFloat
    let citation: ReadingDestination?
    let annotations: [Int: ReadingAnnotation]
    @Environment(\.bindingFold) private var bindingFold
    @State private var drag: CGFloat = 0
    @State private var pickup: TurnPickup?
    @State private var landing: PageLanding?
    @State private var pageImpact = 0
    @State private var landingStrength = 0.3
    @Environment(\.accessibilityReduceMotion) private var motionOff
    @AppStorage("desk.quiet") private var silentDesk = false
    @State private var grabYNorm: CGFloat = 0.85
    @Environment(\.displayScale) private var displayScale
    @State private var renderer: PaperRenderer?
    @State private var leafImages: [Int: MTLTexture] = [:]
    @State private var paperStock: MTLTexture?
    private var flipDemo: Bool { ProcessInfo.processInfo.arguments.contains("-flip") }

    private var turnInterval: TimeInterval? {
        #if targetEnvironment(simulator)
        if ProcessInfo.processInfo.arguments.contains("-slowTurnFrames") { return 1.0 / 12 }
        #endif
        return nil
    }

    private struct LeafLayout: Equatable {
        let window: ReadingWindow
        let format: ReaderLayout
        let controlsVisible: Bool
        let top: CGFloat
        let bottom: CGFloat
        let leading: CGFloat
        let trailing: CGFloat
        let scale: CGFloat
        let fontSize: CGFloat
        let paper: PaperTone
        let citation: ReadingDestination?
        let annotations: [Int: ReadingAnnotation]
        let bindingLayout: ReaderLayout?
        let boundSecond: Bool
        let studyTerms: [String]
    }

    // The opening ceremony prints the same resting page but never allocates
    // a second set of Metal textures, installs gestures or starts a turn.
    var previewOnly = false
    var chapter: ChapterPagination? = nil
    var chapterShift: CGFloat = 0
    var bindingLayout: ReaderLayout? = nil
    var boundSecond = false
    var studyTerms: [String] = []
    var onQuote: ((Int, String) -> Void)? = nil
    var onOffset: ((Int) -> Void)? = nil

    var body: some View {
        if previewOnly {
            let window = ReadingWindow(count: book.pages.count, spread: format.spread, anchor: page)
            // The resting spread underneath an atlas is decorative. Collapse
            // both children here, before SwiftUI flattens the two page slots.
            reader(spread: format.spread, base: window.base, p: 0, back: false)
                .accessibilityElement(children: .ignore)
                .accessibilityHidden(true)
        } else {
            interactive
        }
    }

    private var interactive: some View {
        let spread = format.spread
        let window = ReadingWindow(count: book.pages.count, spread: spread, anchor: page)
        let layout = LeafLayout(window: window, format: format, controlsVisible: controlsVisible,
                                top: topInset, bottom: bottomInset, leading: leadingInset, trailing: trailingInset, scale: displayScale, fontSize: fontSize, paper: paper, citation: citation, annotations: annotations, bindingLayout: bindingLayout, boundSecond: boundSecond, studyTerms: studyTerms)
        return ZStack {
            if flipDemo {
                DemoTimeline { elapsed in
                    let d = demoState(at: elapsed, spread: spread)
                    reader(spread: spread,
                           base: d.base, p: d.p, back: d.back)
                }
            } else {
                TimelineView(.animation(minimumInterval: turnInterval, paused: landing == nil)) { tick in
                    let amount = landing?.progress(at: tick.date) ?? drag
                    reader(spread: spread, base: window.base,
                           p: amount < 0 ? 1 + amount : amount, back: amount < 0)
                }
            }
        }
        .contentShape(Rectangle())
        .simultaneousGesture(turnGesture(window), including: flipDemo ? .none : .all)
        .sensoryFeedback(.impact(weight: .light, intensity: landingStrength), trigger: pageImpact)
        // Committing a turn must not depend on a particular display tick.
        // A re-grab or layout change cancels this exact landing.
        .task(id: landing?.start) { @MainActor in
            guard let current = landing else { return }
            let remaining = max(0, current.duration - Date().timeIntervalSince(current.start))
            do { try await Task.sleep(for: .seconds(remaining)) } catch { return }
            guard !Task.isCancelled, landing?.start == current.start else { return }
            drag = 0
            landing = nil
            if let target = current.target {
                if !motionOff && !silentDesk {
                    landingStrength = current.landingIntensity(grip: grabYNorm)
                    pageImpact += 1
                }
                page = target
            }
        }
        .onChange(of: layout, initial: true) {
            drag = 0
            pickup = nil
            landing = nil
        }
        .task(id: layout) { @MainActor in
            await Task.yield()
            if !Task.isCancelled { renderLeaf(layout) }
        }
    }

    private func turnAmount(_ translation: CGSize) -> CGFloat {
        pickup?.progress(translation, in: format) ?? format.dragProgress(translation)
    }

    private func canStartTurn(_ value: DragGesture.Value) -> Bool {
        let start = format.stacked ? value.startLocation.y : value.startLocation.x
        let amount = format.dragProgress(value.translation)
        return format.acceptsTurn(start: start, forward: amount > 0,
                                  before: format.stacked ? topInset : leadingInset,
                                  after: format.stacked ? bottomInset : trailingInset,
                                  resuming: landing != nil || pickup != nil)
    }

    private func turnGesture(_ window: ReadingWindow) -> some Gesture {
        DragGesture(minimumDistance: 6)
            .onChanged { value in
                guard canStartTurn(value) else { drag = 0; return }
                if let current = landing {
                    pickup = current.pickup(at: value.time, translation: value.translation, corner: grabYNorm)
                    landing = nil
                }
                let initial = format.stacked ? value.startLocation.x : value.startLocation.y
                let travel = format.stacked ? value.translation.width : value.translation.height
                let cross = initial + min(64, max(-64, travel)) * 0.38
                let location = min(1, max(0, cross / max(format.crossLength, 1)))
                grabYNorm = pickup?.grip(location, translation: value.translation) ?? location
                let amount = min(1, max(-1, turnAmount(value.translation)))
                drag = window.target(for: amount) == nil ? 0 : amount
            }
            .onEnded { value in
                guard canStartTurn(value) else { drag = 0; return }
                let end = min(1, max(-1, turnAmount(value.translation)))
                let projected = turnAmount(value.predictedEndTranslation)
                pickup = nil
                guard window.target(for: end) != nil else { drag = 0; return }
                drag = end
                let release = PageLanding(start: Date(), from: end, projected: projected, window: window,
                                          speed: format.turnSpeed(value.velocity, at: end))
                landing = release
                #if targetEnvironment(simulator)
                if ProcessInfo.processInfo.arguments.contains("-turnAudit") {
                    logTurn(window, release)
                }
                #endif
            }
    }

    #if targetEnvironment(simulator)
    private func logTurn(_ window: ReadingWindow, _ release: PageLanding) {
        let leaf = TurningLeaf(base: window.base, spread: window.spread, backward: release.from < 0)
        let reverse = leaf.back.flatMap { leafImages[$0] } ?? (window.spread ? nil : paperStock)
        let row: [String: Any] = [
            "base": window.base, "spread": window.spread, "drag": Double(release.from),
            "target": release.target.map { $0 as Any } ?? NSNull(), "grab": Double(grabYNorm),
            "printed": leafImages[leaf.front] != nil && reverse != nil,
            "duration": release.duration, "initialSlope": Double(release.initialSlope),
            "time": Date().timeIntervalSince1970
        ]
        guard var data = try? JSONSerialization.data(withJSONObject: row) else { return }
        data.append(10)
        let file = FileManager.default.temporaryDirectory.appendingPathComponent("turns.jsonl")
        if let handle = try? FileHandle(forWritingTo: file) {
            defer { try? handle.close() }
            _ = try? handle.seekToEnd()
            try? handle.write(contentsOf: data)
        } else { try? data.write(to: file, options: .atomic) }
    }
    #endif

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
            let second = format.leafSize(second: true)
            let slots = format.stacked ? AnyLayout(VStackLayout(spacing: 0)) : AnyLayout(HStackLayout(spacing: 0))
            slots {
                if spread {
                    pageSlot(active ? leaf.underLeft : base)
                        .frame(width: format.pageSize.width, height: format.pageSize.height)
                }
                pageSlot(active ? leaf.underRight : (spread ? base + 1 : base))
                    .frame(width: second.width, height: second.height)
            }
            // The gutter lies on the resting paper. A raised sheet occludes
            // it when crossing the spine, including during a cancelled turn.
            let window = ReadingWindow(count: book.pages.count, spread: spread, anchor: base)
            let turn: CGFloat = active ? (back ? p - 1 : p) : 0
            if bindingLayout == nil || !spread {
                OpenBinding(layout: format, hinge: hinge, depth: format.spread ? window.leftFraction(turn: turn) : window.foldedDepth(turn: turn), fold: bindingFold)
            }
            if active, let f = leafImages[leaf.front], let b = reverse {
                curlLeaf(front: f, back: b, p: p, backward: back)
            }
        }
    }

    @ViewBuilder private func curlLeaf(front: MTLTexture, back: MTLTexture, p: CGFloat, backward: Bool) -> some View {
        if let renderer {
            let mesh = CurlMesh(progress: p, grab: flipDemo ? 0.88 : grabYNorm, layout: format, backward: backward)
            let raised = min(1, mesh.lift * 4)
            let penumbra = min(14, format.turnLength * mesh.lift * 0.095)
            ZStack {
                Path { path in
                    path.addLines(mesh.shadow)
                    path.closeSubpath()
                }
                .fill(.black.opacity(Double(raised) * 0.22))
                .blur(radius: 1 + penumbra)
                Path { path in
                    path.addLines(mesh.silhouette)
                    path.closeSubpath()
                }
                .fill(.black.opacity(Double(raised) * 0.28))
                .blur(radius: 2.5)
                // Soft shadow below the free lip separates overlapping white leaves.
                Path { path in
                    path.addLines(mesh.silhouette)
                    path.closeSubpath()
                }
                .stroke(.black.opacity(Double(raised) * 0.20), lineWidth: max(1.5, penumbra * 0.7))
                .blur(radius: max(1, penumbra * 0.44))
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
        let pages = layout.window.texturePages(replayingReturn: flipDemo)
        #if targetEnvironment(simulator)
        let audit = ProcessInfo.processInfo.arguments.contains("-paperAudit")
        func sample(_ phase: String, _ uploaded: [Int: MTLTexture]) {
            guard audit else { return }
            let url = FileManager.default.temporaryDirectory.appendingPathComponent("paper-audit.jsonl")
            let row: [String: Any] = [
                "phase": phase, "page": layout.window.anchor + 1,
                "controls": layout.controlsVisible, "font": Double(layout.fontSize),
                "tone": layout.paper.rawValue, "target": pages.sorted().map { $0 + 1 },
                "previousBytes": leafImages.values.reduce(0) { $0 + $1.allocatedSize },
                "uploadedBytes": uploaded.values.reduce(0) { $0 + $1.allocatedSize },
                "uploaded": uploaded.keys.sorted().map { $0 + 1 },
                "deviceBytes": renderer.device.currentAllocatedSize,
                "time": ProcessInfo.processInfo.systemUptime
            ]
            guard var data = try? JSONSerialization.data(withJSONObject: row) else { return }
            data.append(10)
            if !FileManager.default.fileExists(atPath: url.path) {
                try? data.write(to: url)
            } else if let file = try? FileHandle(forWritingTo: url) {
                defer { try? file.close() }
                _ = try? file.seekToEnd()
                try? file.write(contentsOf: data)
            }
        }
        sample("start", [:])
        #endif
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
        for i in pages.sorted() {
            let size = layout.format.leafSize(second: !i.isMultiple(of: 2))
            let image = ImageRenderer(content: pageView(i).frame(width: size.width, height: size.height))
            image.isOpaque = true
            image.scale = displayScale
            guard let pixels = image.cgImage else { continue }
            do {
                #if targetEnvironment(simulator)
                sample("before-\(i+1)-\(pixels.width)x\(pixels.height)", textures)
                #endif
                textures[i] = try renderer.texture(pixels)
            } catch {
                print("DuoReader: cannot create page texture \(i): \(error)")
            }
        }
        #if targetEnvironment(simulator)
        sample("complete", textures)
        #endif
        leafImages = textures
        let ready = textures.count == pages.count &&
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

    @ViewBuilder func pageSlot(_ index: Int) -> some View {
        if book.pages.indices.contains(index) {
            pageView(index)
        } else {
            // The unmatched right leaf of an odd-length book has no duplicate text.
            paperColor
        }
    }

    private var paperColor: Color { paper.color }

    private func printedText(_ i: Int, body text: String) -> Text {
        let here = citation?.address == PageAddress(book: book.storageKey, page: i)
        guard annotations[i] != nil || here || !studyTerms.isEmpty else { return Text(text) }
        var body = AttributedString(text)
        for (index, term) in studyTerms.enumerated() where !term.isEmpty {
            var rest = body.startIndex..<body.endIndex
            while let range = body[rest].range(of: term) {
                body[range].link = URL(string: "duoreader-topic://select/\(index)")
                body[range].foregroundColor = Color(red: 0.08, green: 0.34, blue: 0.34)
                rest = range.upperBound..<body.endIndex
            }
        }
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

    @ViewBuilder func pageView(_ i: Int) -> some View {
        if let chapter {
            VStack(spacing: 12) {
                Text(book.title).font(.caption).tracking(3)
                Canvas { context, _ in
                    context.withCGContext { cg in
                        cg.textMatrix = .identity
                        cg.translateBy(x: 0, y: chapter.size.height)
                        cg.scaleBy(x: 1, y: -1)
                        CTFrameDraw(chapter.frame(i), cg)
                    }
                }.frame(width: chapter.size.width, height: chapter.size.height)
                .contentShape(Rectangle())
                .onTapGesture(count: 2) { point in
                    guard !previewOnly, landing == nil, drag == 0, let onOffset else { return }
                    let frame = chapter.frame(i)
                    let lines = CTFrameGetLines(frame) as! [CTLine]
                    guard !lines.isEmpty else { return }
                    var origins = [CGPoint](repeating: .zero, count: lines.count)
                    CTFrameGetLineOrigins(frame, CFRange(location: 0, length: 0), &origins)
                    for (j, line) in lines.enumerated() {
                        var up: CGFloat = 0, down: CGFloat = 0
                        let width = CGFloat(CTLineGetTypographicBounds(line, &up, &down, nil))
                        let x = point.x - origins[j].x
                        let y = chapter.size.height - point.y - origins[j].y
                        guard x >= 0, x < width, y >= -down - 2, y <= up + 2 else { continue }
                        let offset = CTLineGetStringIndexForPosition(line, CGPoint(x: x, y: 0))
                        let range = CTLineGetStringRange(line)
                        if offset != kCFNotFound, range.length > 0 {
                            onOffset(min(offset, range.location + range.length - 1))
                        }
                        break
                    }
                }
                Text("\(i+1) / \(book.pages.count)").font(.footnote.monospacedDigit())
                    .accessibilityIdentifier(previewOnly ? "" : "page-\(i+1)")
                    .accessibilityHidden(previewOnly)
            }
            .foregroundStyle(Color.brown)
            .offset(x: format.spread && i.isMultiple(of: 2) ? 0 : chapterShift)
            .frame(maxWidth: .infinity, maxHeight: .infinity)
            .background { BookPaper(tone: paper) }
        } else {
            fixedPage(i)
        }
    }

    // Draw only inside surplus space. Larger text must never yield a line
    // to the chapter ornament or change the pagination of a printed leaf.
    private func readingTrail(_ page: Int, accent: Color) -> some View {
        let marks = annotations.filter { $0.key <= page }.count
        let names = book.text.subjects.filter { book.pages[page].contains($0) }.prefix(3)
        return VStack(alignment: .leading, spacing: 8) {
            Text(names.joined(separator: "   ·   ")).font(.caption).tracking(1).lineLimit(1)
            Canvas { ctx, size in
                let count = min(36, book.pages.count)
                guard count > 1 else { return }
                let step = (size.width - 12) / CGFloat(count - 1)
                var line = Path()
                for i in 0..<count {
                    let index = i * (book.pages.count - 1) / (count - 1)
                    let x = CGFloat(i) * step + 6
                    let y = size.height / 2 - 6 * sin(CGFloat(i) * 1.7)
                    let p = CGPoint(x: x, y: y)
                    if i == 0 { line.move(to: p) } else { line.addLine(to: p) }
                    let r: CGFloat = index == page ? 4 : (annotations[index] != nil ? 3 : 1.8)
                    let dot = CGRect(x: x-r, y: y-r, width: 2*r, height: 2*r)
                    let color = annotations[index]?.important == true ? Color.orange : accent
                    ctx.fill(Path(ellipseIn: dot), with: .color(color.opacity(index <= page ? 0.85 : 0.24)))
                }
                ctx.stroke(line, with: .color(accent.opacity(0.3)), lineWidth: 0.8)
            }.frame(height: 24)
            Text("本书进度 \(100 * (page + 1) / max(1, book.pages.count))%   ·   已标记 \(marks) 处")
                .font(.caption2.monospacedDigit())
        }
        .foregroundStyle(accent.opacity(0.78))
    }

    private func fixedPage(_ i: Int) -> some View {
        let format = bindingLayout ?? self.format
        let second = (bindingLayout == nil || self.format.spread) ? !i.isMultiple(of: 2) : boundSecond
        let size = format.leafSize(second: second)
        let compact = size.height < 540
        let open = format.spread
        let text = book.pages[i].components(separatedBy: "\n\n")
        let heading = text.count > 1 ? text[0] : ""
        let paragraphs = heading.isEmpty ? book.pages[i] : text.dropFirst().joined(separator: compact ? "\n" : "\n\n")
        let scale = open && !compact && size.width >= 400 ? 1.15 : 1.0
        let margin = min(36, max(18, size.width * 0.068))
        let gutter = max(margin + 5, format.foldInset + 14)
        let sideBySide = open && !format.stacked
        let inside = format.foldInset + 15
        let above = format.stacked && second ? inside : topInset + (controlsVisible ? 58 : 17)
        let below = format.stacked && !second ? inside : bottomInset + (controlsVisible ? 110 : 14)
        let accent = Color(red: 0.37, green: 0.28, blue: 0.16)
        return VStack(alignment: .leading, spacing: compact ? 7 : 13) {
            HStack {
                if sideBySide && second { Spacer(minLength: 0) }
                Text("《\(book.title)》·\(book.author)")
                    .font(.system(size: 12, design: .serif)).tracking(1)
                    .foregroundStyle(accent)
                if !sideBySide || !second { Spacer(minLength: 0) }
            }
            if !heading.isEmpty {
                if !compact {
                    Rectangle().fill(accent.opacity(0.35)).frame(height: 0.6)
                        .padding(.bottom, open ? 11 : 4)
                }
                Text(heading).font(.system(size: compact ? fontSize : fontSize * 1.28,
                                           weight: .medium, design: .serif))
                    .tracking(2).lineLimit(1).minimumScaleFactor(0.76)
            }
            let blocks = Array(paragraphs.components(separatedBy: compact ? "\n" : "\n\n").enumerated())
            VStack(alignment: .leading, spacing: compact ? 3 : 14) {
                ForEach(blocks, id: \.offset) { number, block in
                    printedText(i, body: block)
                        .font(.system(size: fontSize * scale, design: .serif))
                        .lineSpacing(compact ? 3 : 7)
                        .minimumScaleFactor(0.66)
                        .accessibilityIdentifier("ink-\(i)-\(number)")
                        .simultaneousGesture(SpatialTapGesture(count: 2).onEnded { _ in
                            guard !previewOnly, landing == nil, drag == 0 else { return }
                            onQuote?(i, block)
                        })
                }
            }
            Spacer(minLength: 0)
                .frame(maxWidth: .infinity)
                .overlay(alignment: .bottomLeading) {
                    if sideBySide && !second && !compact {
                        GeometryReader { available in
                            if available.size.height > 90 {
                                readingTrail(i, accent: accent)
                                    .frame(maxHeight: .infinity, alignment: .bottomLeading)
                            }
                        }.allowsHitTesting(false)
                    }
                }
            HStack(spacing: 9) {
                if sideBySide && second { Spacer(minLength: 0) }
                Text("\(i + 1) / \(book.pages.count)").font(.system(size: 13, design: .serif))
                    .foregroundColor(accent).monospacedDigit()
                    .accessibilityIdentifier(previewOnly ? "" : "page-\(i + 1)")
                    .accessibilityHidden(previewOnly)
                if let annotation = annotations[i] {
                    Image(systemName: annotation.important ? "star.fill" : "pencil")
                        .font(.caption).foregroundStyle(Color(red: 0.56, green: 0.34, blue: 0.08))
                        .accessibilityLabel(annotation.important ? "重点笔记" : "本页有笔记")
                }
            }
            .padding(.trailing, sideBySide && second && !controlsVisible ? 52 : 0)
        }
        .foregroundStyle(Color(red: 0.135, green: 0.12, blue: 0.099))
        .padding(.leading, sideBySide && second ? gutter : max(margin, leadingInset + 6))
        .padding(.trailing, sideBySide && !second ? gutter : max(margin, trailingInset + 6))
        .padding(.top, above).padding(.bottom, below)
        .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .topLeading)
        .background { BookPaper(tone: paper) }
        .environment(\.colorScheme, .light)
    }
}
