import SwiftUI

struct ContentView: View {
    private static var openingLab: Bool {
        #if targetEnvironment(simulator)
        return ProcessInfo.processInfo.arguments.contains("-openingLab")
        #else
        return false
        #endif
    }
    @State private var opened: Book? = ProcessInfo.processInfo.arguments.contains("-reader") && !ContentView.openingLab ? sampleBooks[0] : nil
    @State private var closing: Book?
    @State private var returning: Book?
    @State private var destination: ReadingDestination?
    @State private var shelfMounted = !ProcessInfo.processInfo.arguments.contains("-reader")
    @State private var hallReady: Date?
    @State private var entranceStarted = ProcessInfo.processInfo.arguments.contains("-entrance")
    @State private var splash = !ProcessInfo.processInfo.arguments.contains("-nosplash")
    // 开书光影过渡（验收第4项）：选书后先播开书仪式再进阅读器；
    // -openbook 为脚本化演示模式（循环播放，供 CI 分段取帧验证动态）
    @State private var opening: Book? = ContentView.openingLab || ProcessInfo.processInfo.arguments.contains("-openbook") ? sampleBooks[0] : nil
    private var openDemo: Bool { ProcessInfo.processInfo.arguments.contains("-openbook") }
    // 内屏取证探针（验收第9/10项）：CI 无头模拟器默认闭合、内屏未激活，
    // simctl 无折叠命令（Xcode 27.1），display=3 只回黑帧。-innerprobe 把
    // 整个界面按内屏几何 951×669pt 布局（GeometryReader 读到真实内屏尺寸、
    // 双页判定走真实路径），旋转 90° 缩放贴合外屏取帧，本地旋回核查。
    // 这只证明内屏几何下的布局，不冒充真内屏渲染（真机/展开态仍待证）。
    private var innerProbe: Bool { ProcessInfo.processInfo.arguments.contains("-innerprobe") }
    // 第13轮发现：旋转探针下 RealityKit 书架透空（只剩照片底图），
    // 疑为 RealityView 在 rotationEffect/超窗 frame 下不渲染的取证伪影，
    // 也可能是宽幅下书架真不可见。两种对照变体区分：
    // -innerprobeflat 同为 951×669 逻辑几何但只缩放不旋转；
    // -wideprobe 同宽高比 466×328 无任何变换（书架判定不依赖宽度）。
    private var innerProbeFlat: Bool { ProcessInfo.processInfo.arguments.contains("-innerprobeflat") }
    private var wideProbe: Bool { ProcessInfo.processInfo.arguments.contains("-wideprobe") }

    var body: some View {
        Group {
            #if targetEnvironment(simulator)
            if ProcessInfo.processInfo.arguments.contains("-chapterLab") {
                ChapterLab()
            } else if ProcessInfo.processInfo.arguments.contains("-reflowLab") {
                ReflowLab()
            } else {
                standardSurface
            }
            #else
            standardSurface
            #endif
        }
    }


    private var standardSurface: some View {
        Group {
            if innerProbe {
                main.frame(width: 951, height: 669)
                    .rotationEffect(.degrees(90))
                    .scaleEffect(0.697)
            } else if innerProbeFlat {
                main.frame(width: 951, height: 669)
                    .scaleEffect(466.0 / 951.0)
            } else if wideProbe {
                main.frame(width: 466, height: 328)
            } else {
                main
            }
        }.frame(maxWidth: .infinity, maxHeight: .infinity)
        .background(Color.black)
        .modifier(BookHingeObserver())
    }
    private var main: some View {
        ZStack {
            if splash && !entranceStarted {
                // Build the physical library only after the title screen is tapped.
                Color(red: 0.008, green: 0.016, blue: 0.065).ignoresSafeArea()
            } else {
                if ContentView.openingLab { Color.black.ignoresSafeArea() }
                if !ContentView.openingLab && (shelfMounted || opened == nil) {
                    LibraryView(arriving: splash, hallReady: $hallReady, reading: opened != nil, returning: $returning) { book, target in
                        destination = target
                        withAnimation(.easeInOut(duration: 0.26)) { opening = book }
                    }
                    .onAppear { shelfMounted = true }
                    .accessibilityHidden(splash || opened != nil || opening != nil || closing != nil)
                    .allowsHitTesting(!splash && opened == nil && opening == nil && closing == nil)
                }
                // Preserve the sensor subscription when the preview becomes interactive.
                if let book = opening ?? opened {
                    HingeBookWindow { viewport, insets in
                        if opening != nil {
                            OpenBookView(book: book, destination: destination,
                                         viewport: viewport, insets: insets, looping: openDemo) {
                                var handoff = Transaction(animation: nil)
                                handoff.disablesAnimations = true
                                withTransaction(handoff) {
                                    opened = book
                                    opening = nil
                                }
                            }
                            .transition(.identity)
                        } else if let volume = book.owned {
                            VolumeText(close: {
                                guard closing == nil else { return }
                                closing = book
                            }, volume: volume, viewport: viewport, insets: insets, prepared: book.preparedImport ? book.pages : nil)
                            .allowsHitTesting(closing == nil)
                        } else {
                            ReaderScreen(book: book, destination: destination,
                                         viewport: viewport, insets: insets) {
                                guard closing == nil else { return }
                                ArchiveAudit.record("closing")
                                closing = book
                            }
                            .allowsHitTesting(closing == nil)
                            .accessibilityHidden(closing != nil)
                            .transition(.identity)
                        }
                    }
                    .id(book.id)
                    .transition(.asymmetric(insertion: .opacity, removal: .identity))
                }
            }
        }
        .statusBarHidden(true)
        .overlay {
            if let book = closing {
                ClosingJacket(book: book) {
                    // Reveal the held volume only behind a fully opaque board.
                    ArchiveAudit.record("covered")
                    opened = nil
                } onSeated: {
                    returning = book
                    closing = nil
                }
                .transition(.identity)
            }
        }
        .overlay {
            if splash {
                if entranceStarted && hallReady != nil {
                    EntranceView(looping: ProcessInfo.processInfo.arguments.contains("-entrance")) {
                        withAnimation(.easeOut(duration: 0.6)) { splash = false }
                    }
                    .transition(.opacity)
                } else {
                    LibraryThreshold {
                        entranceStarted = true
                    }
                    .allowsHitTesting(!entranceStarted)
                    .overlay(alignment: .bottom) {
                        if entranceStarted {
                            ProgressView().tint(.white).padding(.bottom, 30)
                        }
                    }
                    .transition(.opacity)
                }
            }
        }
    }
}

// MARK: - 开书光影：聚光锥 + 封面扫光 + 书脊金粉 + 封面 3D 翻开
// 借鉴：Aceternity Spotlight（大椭圆低透明填充约 0.21 + 重模糊 + 2s ease 入场的参数原理，
// 自有许可证，仅借原理未移植源码）；EmergeTools/Pow shine（MIT，对角扫光约 1s 的原理）；
// twostraws/Vortex magic/fireflies（MIT，中心 burst、黄光 ramp 渐隐、plusLighter 的参数原理）
// → SwiftUI TimelineView/Canvas/rotation3DEffect 原生落地，不引外部依赖。
struct OpenBookView: View {
    let book: Book
    let destination: ReadingDestination?
    let viewport: BookViewport
    let insets: EdgeInsets
    @AppStorage("desk.points") private var deskPoints = 20
    @AppStorage("desk.stock") private var deskPaper = PaperTone.white
    @State private var record = ReadingRecord()
    @State private var flowCache = ContinuousReader.Cache()
    @State private var withdrawing = false
    @State private var markedPage: Int?
    @State private var folding = false
    @State private var expanded = false
    @Environment(\.accessibilityReduceMotion) private var deviceReduced
    @AppStorage("desk.quiet") private var quietDesk = false
    private var reduceMotion: Bool { deviceReduced || quietDesk }
    var looping: Bool = false
    var onDone: () -> Void
    @State private var coverImage: UIImage?

    private func clamp01(_ v: Double) -> Double { min(max(v, 0), 1) }
    private func ease(_ v: Double) -> Double { 1 - pow(1 - clamp01(v), 3) }
    private func rand(_ i: Int, _ salt: Double) -> Double {
        let x = sin(Double(i) * 12.9898 + salt * 78.233) * 43758.5453
        return x - floor(x)
    }

    var body: some View {
        ceremony(viewport, insets)
        .accessibilityHidden(true)
        .allowsHitTesting(false)
        .onAppear {
            #if targetEnvironment(simulator)
            ContinuousReader.openingEvidence = ""
            #endif
            coverImage = BoundEdition.jacket(book)
            var defaults = UserDefaults.standard
            #if targetEnvironment(simulator)
            let args = ProcessInfo.processInfo.arguments
            if args.contains("-flowTest"), let suite = UserDefaults(suiteName: "DuoReader.FlowUITest") {
                defaults = suite
            }
            #endif
            var saved = ReadingRecord.load(key: book.storageKey, count: book.pages.count, store: defaults)
            if book.preparedImport {
                saved.page = min(max(0, defaults.integer(forKey: book.storageKey + ".paragraph")), book.pages.count - 1)
                saved.continuous = nil
            }
            if book.owned == nil && saved.shelfMark == .unopened && saved.continuous == nil &&
                UserDefaults.standard.bool(forKey: "desk.flowDefault") { saved.continuous = true }
            let configured = UserDefaults.standard.integer(forKey: "desk.flowPoints")
            if configured > 0 { saved.flowPoints = configured }
            if saved.shelfMark != .unopened || (book.owned != nil && defaults.object(forKey: book.storageKey + ".paragraph") != nil) {
                markedPage = saved.page
            }
            if let destination, destination.address.book == book.storageKey,
               book.pages.indices.contains(destination.address.page) {
                saved.continuous = nil
                saved.page = destination.address.page
            }
            #if targetEnvironment(simulator)
            if args.contains("-openingLab") && !args.contains("-flowTest") { saved = ReadingRecord(page: 1) }
            #endif
            record = saved
        }
    }

    private func ceremony(_ viewport: BookViewport, _ insets: EdgeInsets) -> some View {
        let layout = viewport.layout
        return DemoTimeline { raw in
            let t = looping ? raw.truncatingRemainder(dividingBy: 3.4) : raw
            let appear = ease(t / 0.45)
            let shineP = clamp01((t - 0.15) / 0.9)
            let openP = ease((t - 0.55) / 0.85)
            let burstP = clamp01((t - 0.6) / 0.95)
            let fade = looping ? clamp01((t - 3.05) / 0.3) : 0
            GeometryReader { geo in
                // 展开后双页总宽≈1.93*bookW（含 158° 透视与 1.05 放大），取 0.40 屏宽使封二+内页完整入画不裁切
                let bookW = min(geo.size.width * 0.425, geo.size.height * 0.52, 284)
                let bookH = bookW * 1.60
                ZStack {
                    Color.black.opacity(appear * (1 - fade)).ignoresSafeArea()
                    // 双侧聚光锥：大椭圆重模糊（Spotlight 参数原理）
                    Ellipse().fill(Color.white.opacity(0.20 * appear * (1 - fade)))
                        .frame(width: geo.size.width * 1.15, height: 250)
                        .blur(radius: 48).rotationEffect(.degrees(-32))
                        .offset(x: -geo.size.width * 0.22, y: -geo.size.height * 0.34)
                    Ellipse().fill(Color.cyan.opacity(0.16 * appear * (1 - fade)))
                        .frame(width: geo.size.width * 1.15, height: 250)
                        .blur(radius: 48).rotationEffect(.degrees(32))
                        .offset(x: geo.size.width * 0.22, y: -geo.size.height * 0.34)
                    // 书下光池
                    Ellipse().fill(Color(red: 1, green: 0.85, blue: 0.45).opacity(0.28 * appear * (1 - fade)))
                        .frame(width: bookW * 1.5, height: 90).blur(radius: 34)
                        .offset(y: bookH * 0.56)
                    // 开书光束：Aceternity Background Beams 参数原理（约20条细曲线、stroke 0.5–1、
                    // 逐条 stagger 延迟、pathLength 生长、径向 mask 渐隐；自有许可证仅借原理未移植源码）
                    // → Canvas 原生：14 条三次贝塞尔自书脊扇形向上生长，进度随 openP 错峰
                    Canvas { ctx, size in
                        let cx = size.width / 2 - bookW / 2 + bookW * 0.42 * openP
                        let cy = size.height / 2
                        for i in 0..<14 {
                            let f = Double(i) / 13.0            // 0 左 … 1 右
                            let grow = clamp01(openP * 1.35 - f * 0.35)   // stagger 生长
                            guard grow > 0 else { continue }
                            let spread = (f - 0.5) * 2          // -1 … 1
                            let endX = cx + spread * size.width * 0.46
                            let endY = cy - size.height * (0.34 + 0.10 * (1 - abs(spread)))
                            var path = Path()
                            path.move(to: CGPoint(x: cx, y: cy))
                            path.addCurve(to: CGPoint(x: endX, y: endY),
                                          control1: CGPoint(x: cx + spread * size.width * 0.10, y: cy - size.height * 0.22),
                                          control2: CGPoint(x: cx + spread * size.width * 0.34, y: cy - size.height * 0.30))
                            let trimmed = path.trimmedPath(from: 0, to: grow)
                            let alpha = (1 - fade) * 0.9 * sin(grow * .pi / 2)
                            // 辉光底层 + 亮芯双描：Beams 细线在深底上靠 plusLighter 叠亮（第29轮增亮）
                            ctx.stroke(trimmed,
                                       with: .linearGradient(
                                           Gradient(colors: [Color(red: 1, green: 0.86, blue: 0.42).opacity(alpha * 0.22),
                                                             Color.cyan.opacity(alpha * 0.12), .clear]),
                                           startPoint: CGPoint(x: cx, y: cy),
                                           endPoint: CGPoint(x: endX, y: endY)),
                                       style: StrokeStyle(lineWidth: 4.2, lineCap: .round))
                            ctx.stroke(trimmed,
                                       with: .linearGradient(
                                           Gradient(colors: [Color(red: 1, green: 0.86, blue: 0.42).opacity(alpha),
                                                             Color.cyan.opacity(alpha * 0.5), .clear]),
                                           startPoint: CGPoint(x: cx, y: cy),
                                           endPoint: CGPoint(x: endX, y: endY)),
                                       style: StrokeStyle(lineWidth: 1.7, lineCap: .round))
                        }
                    }
                    .blendMode(.plusLighter).ignoresSafeArea().allowsHitTesting(false)
                    leaves(viewport, insets, width: bookW, height: bookH,
                           open: openP, shine: shineP, appear: appear)
                        .opacity(1 - fade)
                        .onChange(of: t >= 1.45, initial: true) {
                            if t >= 1.45 && !looping && !folding && !withdrawing {
                                beginReading(spread: layout.spread)
                            }
                        }
                    // 书脊金粉 burst：放射 + 黄光 ramp 渐隐（Vortex 参数原理）
                    Canvas { ctx, size in
                        guard burstP > 0, burstP < 1 else { return }
                        let cx = size.width / 2 - bookW / 2 + bookW * 0.42 * openP, cy = size.height / 2
                        for i in 0..<64 {
                            let ang = rand(i, 11) * 2 * .pi
                            let dist = (0.25 + rand(i, 13)) * 230 * ease(burstP)
                            let x = cx + cos(ang) * dist
                            let y = cy + sin(ang) * dist * 0.82 - burstP * 46
                            let alpha = sin(burstP * .pi) * 0.74
                            let r = 0.35 + rand(i, 17) * 1.25
                            ctx.fill(Path(ellipseIn: CGRect(x: x - r * 2.4, y: y - r * 2.4, width: r * 4.8, height: r * 4.8)),
                                     with: .radialGradient(Gradient(colors: [Color.yellow.opacity(alpha * 0.30), .clear]),
                                                           center: CGPoint(x: x, y: y), startRadius: 0, endRadius: r * 2.4))
                            ctx.fill(Path(ellipseIn: CGRect(x: x - r, y: y - r, width: r * 2, height: r * 2)),
                                     with: .color(Color(red: 1, green: 0.86, blue: 0.42).opacity(alpha)))
                        }
                    }
                    .blendMode(.plusLighter).ignoresSafeArea().allowsHitTesting(false)
                }
                .frame(maxWidth: .infinity, maxHeight: .infinity)
            }
            .ignoresSafeArea()
        }
    }

    // A link to another page must not inherit the previous page's marker.
    private var hasRibbon: Bool { markedPage == record.page && !looping }

    private func beginReading(spread: Bool) {
        guard hasRibbon else { focus(spread: spread); return }
        ArchiveAudit.record("withdraw")
        withAnimation(.easeInOut(duration: reduceMotion ? 0.16 : 0.88).delay(reduceMotion ? 0 : 0.32), completionCriteria: .removed) {
            withdrawing = true
        } completion: {
            focus(spread: viewport.layout.spread)
        }
    }

    private func focus(spread: Bool) {
        ArchiveAudit.record(spread ? "spread-fit" : "fold-back")
        withAnimation(.easeInOut(duration: reduceMotion ? 0.12 : (spread ? 0.32 : 0.84)),
                      completionCriteria: .removed) {
            folding = true
        } completion: {
            ArchiveAudit.record("expanding")
            let settle = spread || reduceMotion ? 0.0 : 0.19
            withAnimation(.easeInOut(duration: reduceMotion ? 0.16 : 0.78).delay(settle), completionCriteria: .removed) {
                expanded = true
            } completion: {
                onDone()
            }
        }
    }

    private func leaves(_ viewport: BookViewport, _ insets: EdgeInsets, width w: CGFloat, height h: CGFloat,
                        open: Double, shine: Double, appear: Double) -> some View {
        let layout = viewport.layout
        let size = layout.size
        let spread = layout.spread
        let fullWidth = spread ? 2 * w : w
        let rest = (0.82 + 0.18 * appear) * (1 + 0.05 * open)
        let origin = spread ? -w * (1 - open) * 0.5 : (folding ? 0 : w * 0.5 * open)
        let flow = flowCache.resolve(book, record: record, viewport: viewport, insets: insets)
        let printedBook = flow?.edition.book ?? book
        let anchor = flow?.page ?? record.page
        let window = ReadingWindow(count: printedBook.pages.count, spread: spread, anchor: anchor)
        let paper = SpreadReader(book: printedBook, fontSize: CGFloat(flow?.edition.metrics.points ?? deskPoints),
                                 page: .constant(anchor), paper: deskPaper,
                                 format: layout, hinge: viewport.hinge, controlsVisible: false,
                                 topInset: insets.top, bottomInset: insets.bottom,
                                 leadingInset: insets.leading, trailingInset: insets.trailing,
                                 citation: destination, annotations: flow == nil ? record.notes : [:],
                                 previewOnly: true, chapter: flow?.edition.chapter,
                                 chapterShift: flow?.edition.metrics.shift ?? 0)
        return ZStack {
            if !spread && !reduceMotion {
                FoldingLeaves(progress: folding ? 1 : 0, depth: window.foldedDepth(),
                              stock: PaperTone.white.color, cover: book.color) { EmptyView() }
                    .frame(width: w, height: h).offset(x: -w)
                    .opacity(open >= 0.999 ? 1 : 0)
            }
            paper
                .environment(\.bindingFold, folding || reduceMotion ? 1 : 0)
                .frame(width: size.width, height: size.height)
                #if targetEnvironment(simulator)
                .onChange(of: expanded) {
                    if expanded, ProcessInfo.processInfo.arguments.contains(where: { $0 == "-flowTest" || $0 == "-shelfFlow" }), let flow {
                        ContinuousReader.openingEvidence = " previewOffset=\(flow.offset) previewPage=\(anchor + 1) previewTotal=\(window.count)"
                    }
                }
                #endif
                .overlay {
                    if hasRibbon {
                        ReadingRibbon(layout: layout, second: window.anchor != window.base,
                                      progress: withdrawing ? 0 : 1, reduced: reduceMotion)
                    }
                }
                .clipped()
                .scaleEffect(x: fullWidth / max(1, size.width), y: h / max(1, size.height))
                .frame(width: fullWidth, height: h)
                .mask(alignment: .trailing) {
                    Rectangle().frame(width: spread && !folding && !withdrawing ? w : fullWidth)
                }
                .background(alignment: .leading) {
                    if !spread && !reduceMotion {
                        WrappedJoint(progress: folding ? 1 : 0,
                                     depth: window.foldedDepth(), width: w,
                                     stock: PaperTone.white.color, cover: book.color)
                            .shadow(color: .black.opacity(0.36), radius: 3, x: -1, y: 3)
                    }
                }
            cover(bookW: w, bookH: h, shineP: shine, openP: open)
                .rotation3DEffect(.degrees(-180 * open), axis: (x: 0, y: 1, z: 0),
                                  anchor: .leading, perspective: 0.42)
                .shadow(color: .black.opacity(0.38), radius: 16, x: 7, y: 6)
                .offset(x: spread ? w * 0.5 : 0)
                .opacity(!spread && !reduceMotion && open >= 0.999 ? 0 : (folding || (spread && withdrawing) ? 0 : 1))
        }
        .frame(width: fullWidth, height: h)
        .scaleEffect(x: expanded ? size.width / fullWidth : rest,
                     y: expanded ? size.height / h : rest)
        .offset(x: origin, y: 34 * (1 - appear))
    }

    private func cover(bookW: CGFloat, bookH: CGFloat, shineP: Double, openP: Double) -> some View {
        let inside = openP > 0.5
        return ZStack {
            // 封面底色必须不透明：渐变压暗用黑叠加，避免 book.color.opacity 透出内页正文
            RoundedRectangle(cornerRadius: 10)
                .fill(inside
                      ? LinearGradient(colors: [PaperTone.white.color, PaperTone.white.color],
                                       startPoint: .leading, endPoint: .trailing)
                      : LinearGradient(colors: [book.color, book.color],
                                       startPoint: .topLeading, endPoint: .bottomTrailing))
            if !inside {
                LinearGradient(colors: [.clear, .black.opacity(0.28)],
                               startPoint: .topLeading, endPoint: .bottomTrailing)
            }
            if !inside {
                if let coverImage {
                    Image(uiImage: coverImage).resizable().scaledToFill()
                        .frame(width: bookW, height: bookH)
                }
                // 对角扫光（Pow shine 原理：左上→右下，约 1s）
                LinearGradient(colors: [.clear, .white.opacity(0.42), .clear],
                               startPoint: .topLeading, endPoint: .bottomTrailing)
                    .frame(width: bookW * 0.55, height: bookH * 1.5)
                    .rotationEffect(.degrees(24))
                    .offset(x: -bookW * 0.85 + CGFloat(shineP) * bookW * 1.7)
                    .blendMode(.plusLighter)
            }
            // 书脊高光带
            LinearGradient(colors: [.white.opacity(0.22), .clear],
                           startPoint: .leading, endPoint: .trailing)
                .frame(width: 16).frame(maxWidth: .infinity, alignment: .leading)
        }
        .frame(width: bookW, height: bookH)
        .clipShape(RoundedRectangle(cornerRadius: 10))
        .scaleEffect(x: inside ? -1 : 1, y: 1)
    }
}

// MARK: - 入场仪式：书龙横飞 + 五维之门 + 门内发光知树
// 借鉴：React Bits Galaxy/Particles（闪烁星野/视差漂移，仅借原理，其许可证禁公开再分发移植源码）、
// Aceternity Sparkles（粒子密度/闪烁，仅借参数原理）、twostraws/Vortex fireflies 预设
// （MIT；黄光 color ramp 淡出、plusLighter 叠加、blur 光晕的参数原理）→ SwiftUI Canvas 原生落地，不引外部依赖。
struct EntranceView: View {
    // -entrance 脚本化演示：循环播放且不自动进入，供 CI 分段取帧（静态帧不证动态，须多帧对照）
    var looping: Bool = false
    var onEnter: () -> Void

    private func rand(_ i: Int, _ salt: Double) -> Double {
        let x = sin(Double(i) * 12.9898 + salt * 78.233) * 43758.5453
        return x - floor(x)
    }

    // 书龙飞行路径：三次贝塞尔（左下入画→上拱→下沉→右上收尾，终点停在门上方）
    private func dragonPoint(_ u: Double) -> CGPoint {
        let p0 = CGPoint(x: 8, y: 74), p1 = CGPoint(x: 105, y: -6)
        let p2 = CGPoint(x: 215, y: 88), p3 = CGPoint(x: 322, y: 30)
        let v = 1 - u
        let x = v * v * v * p0.x + 3 * v * v * u * p1.x + 3 * v * u * u * p2.x + u * u * u * p3.x
        let y = v * v * v * p0.y + 3 * v * v * u * p1.y + 3 * v * u * u * p2.y + u * u * u * p3.y
        return CGPoint(x: x, y: y)
    }

    // 路径切线角（度），钳制避免书体翻转过头
    private func dragonAngle(_ u: Double) -> Double {
        let a = dragonPoint(max(u - 0.01, 0)), b = dragonPoint(min(u + 0.01, 1))
        let deg = atan2(Double(b.y - a.y), Double(b.x - a.x)) * 180 / .pi
        return min(max(deg, -42), 42)
    }

    var body: some View {
        DemoTimeline { rawT in
            let t = looping ? rawT.truncatingRemainder(dividingBy: 6) : rawT
            let u = min(1.0, max(0.0, (t - 0.64) / 1.76))
            let gap = CGFloat(u * u * (3 - 2 * u))
            let flight = min(1.0, t / 2.1)
            GeometryReader { geo in
                let w = geo.size.width, h = geo.size.height
                ZStack {
                    sky(t: t)
                        .overlay {
                            gate(size: geo.size, time: t)
                        }
                        .mask {
                            HStack(spacing: 0) {
                                Rectangle()
                                Color.clear.frame(width: gap * w)
                                Rectangle()
                            }
                        }
                    ForEach([-1, 1], id: \.self) { side in
                        let x = w * (1 + CGFloat(side) * gap) / 2
                        let brightness = sin(u * Double.pi)
                        Rectangle().fill(Color.white)
                            .frame(width: 1.2, height: h)
                            .shadow(color: .cyan, radius: 5)
                            .shadow(color: .cyan, radius: 15)
                            .position(x: x, y: h / 2)
                            .opacity(0.88 * brightness)
                        LinearGradient(colors: [.clear, .cyan.opacity(0.28), .clear],
                                       startPoint: .leading, endPoint: .trailing)
                            .frame(width: 42, height: h)
                            .position(x: x, y: h / 2)
                            .blendMode(.plusLighter)
                            .opacity(brightness)
                    }
                    procession(t: t, phase: flight, in: geo.size)
                }
                .clipped()
            }
        }
        .ignoresSafeArea()
        .contentShape(Rectangle())
        .onTapGesture { onEnter() }
        .task {
            guard !looping else { return }
            do { try await Task.sleep(for: .seconds(3.1)) } catch { return }
            onEnter()
        }
    }

    private func sky(t: Double) -> some View {
        ZStack {
            RadialGradient(colors: [Color(red: 0.025, green: 0.17, blue: 0.24),
                                    Color(red: 0.004, green: 0.016, blue: 0.05), .black],
                           center: .center, startRadius: 5, endRadius: 510)
            Canvas { ctx, size in
                for i in 0..<290 {
                    let depth = rand(i, 3)
                    let width = Double(size.width)
                    let x = (rand(i, 1) * width + t * (1 + depth * 4)).truncatingRemainder(dividingBy: max(1, width))
                    let y = rand(i, 2) * Double(size.height)
                    let r = 0.28 + depth * depth * 0.95
                    let tw = 0.36 + 0.5 * abs(sin(t * (0.8 + depth) + Double(i)))
                    ctx.fill(Path(ellipseIn: CGRect(x: x - r, y: y - r, width: r * 2, height: r * 2)),
                             with: .color(.white.opacity(tw)))
                }
            }
        }
    }

    // Receding structural ribs converge on the illuminated access seal.
    // The aperture exposes the actual moving RealityKit stack behind it.
    private func gate(size: CGSize, time: Double) -> some View {
        let side = min(size.width, size.height)
        let gold = Color(red: 1, green: 0.82, blue: 0.52)
        return ZStack {
            ForEach(0..<10, id: \.self) { i in
                let scale = CGFloat(pow(1.135, Double(i)))
                let edge = i.isMultiple(of: 3) ? gold : Color.cyan
                RoundedRectangle(cornerRadius: 3)
                    .stroke(LinearGradient(colors: [edge.opacity(0.57), .white.opacity(0.07),
                                                    .black, edge.opacity(0.52)],
                                           startPoint: .topLeading, endPoint: .bottomTrailing),
                            lineWidth: i.isMultiple(of: 3) ? 1.6 : 0.55)
                    .frame(width: side * 0.49 * scale, height: side * 0.66 * scale)
            }
            Circle().stroke(gold.opacity(0.72), style: StrokeStyle(lineWidth: 1.2, dash: [22, 7, 1, 7]))
                .frame(width: side * 0.45, height: side * 0.45)
                .rotationEffect(.degrees(time * 30))
            Circle().stroke(.cyan.opacity(0.39), style: StrokeStyle(lineWidth: 5, dash: [1, 6]))
                .frame(width: side * 0.413, height: side * 0.413)
                .rotationEffect(.degrees(-time * 23))
            KnowledgeTreeView(t: time)
                .frame(width: 228, height: 275)
                .scaleEffect(side * 0.37 / 275)
                .blendMode(.plusLighter)
        }
        .frame(width: size.width, height: size.height)
        .clipped()
    }

    private func procession(t: Double, phase: Double, in size: CGSize) -> some View {
        let reach = min(size.width * 0.145, size.height * 0.12)
        return ZStack {
            ForEach(Array((0..<11).reversed()), id: \.self) { i in
                let u = phase * 1.7 + 0.04 - Double(i) * 0.069
                let pt = dragonPoint(max(0, min(u, 1)))
                let lift = sin(t * 5.4 - Double(i) * 0.68)
                let scale = 0.50 + 0.50 * max(0, sin(u * Double.pi))
                let extent = reach * CGFloat(scale * (1 - Double(i) * 0.051))
                DragonBookView(size: extent, flap: lift, warmth: Double(i) * 0.013)
                    .rotation3DEffect(.degrees(21 + 20 * lift), axis: (x: 1, y: 0.25, z: 0))
                    .rotationEffect(.degrees(dragonAngle(u) * 0.65 + 4 * lift))
                    .shadow(color: .orange.opacity(0.42), radius: 6)
                    .position(x: size.width * CGFloat(u),
                              y: size.height * 0.205 + (pt.y - 40) * 1.25)
            }
        }
        .frame(width: size.width, height: size.height)
        .opacity(phase >= 1 ? 0 : 1)
        .allowsHitTesting(false)
    }
}

// 书龙单体：自绘展开书（金色封皮+奶油双页+页纹），双翼随 flap 上下扇动，
// 不再用 SF Symbol 图标拼凑；页翼为二次曲线翼面，迎光面亮、背光面暗。
struct DragonBookView: View {
    var size: CGFloat
    var flap: Double          // -1…1，扇翅相位
    var warmth: Double        // 龙身向后渐橙

    var body: some View {
        Canvas { ctx, sz in
            let w = sz.width, h = sz.height
            let cx = w / 2, cy = h * 0.56
            let lift = CGFloat(flap) * h * 0.34
            let cover = Color(red: 0.92, green: 0.62 - warmth, blue: 0.16)
            let coverDark = Color(red: 0.62, green: 0.38 - warmth, blue: 0.08)
            for side in [-1.0, 1.0] {
                let tipX = cx + CGFloat(side) * w * 0.5
                let tipY = cy - h * 0.16 - lift
                // 封皮（页翼下方错位露出）
                var cov = Path()
                cov.move(to: CGPoint(x: cx, y: cy + h * 0.10))
                cov.addQuadCurve(to: CGPoint(x: tipX, y: tipY + h * 0.14),
                                 control: CGPoint(x: cx + CGFloat(side) * w * 0.28, y: cy - h * 0.10 - lift * 0.6))
                cov.addLine(to: CGPoint(x: tipX - CGFloat(side) * w * 0.03, y: tipY + h * 0.34))
                cov.addQuadCurve(to: CGPoint(x: cx, y: cy + h * 0.30),
                                 control: CGPoint(x: cx + CGFloat(side) * w * 0.26, y: cy + h * 0.16 - lift * 0.4))
                cov.closeSubpath()
                ctx.fill(cov, with: .linearGradient(Gradient(colors: [cover, coverDark]),
                                                    startPoint: CGPoint(x: cx, y: cy),
                                                    endPoint: CGPoint(x: tipX, y: tipY + h * 0.3)))
                // 页翼
                var page = Path()
                page.move(to: CGPoint(x: cx, y: cy))
                page.addQuadCurve(to: CGPoint(x: tipX, y: tipY),
                                  control: CGPoint(x: cx + CGFloat(side) * w * 0.27, y: cy - h * 0.22 - lift * 0.65))
                page.addLine(to: CGPoint(x: tipX - CGFloat(side) * w * 0.04, y: tipY + h * 0.20))
                page.addQuadCurve(to: CGPoint(x: cx, y: cy + h * 0.20),
                                  control: CGPoint(x: cx + CGFloat(side) * w * 0.25, y: cy + h * 0.04 - lift * 0.45))
                page.closeSubpath()
                let lit = side > 0
                ctx.fill(page, with: .linearGradient(
                    Gradient(colors: [Color(red: 1, green: 0.97, blue: 0.88).opacity(lit ? 1 : 0.88),
                                      Color(red: 0.93, green: 0.84, blue: 0.62).opacity(lit ? 1 : 0.9)]),
                    startPoint: CGPoint(x: cx, y: cy), endPoint: CGPoint(x: tipX, y: tipY)))
                // 页纹：两道随翼弯曲的淡线
                for j in 0..<2 {
                    let off = h * (0.05 + CGFloat(j) * 0.07)
                    var line = Path()
                    line.move(to: CGPoint(x: cx + CGFloat(side) * w * 0.07, y: cy + off * 0.6))
                    line.addQuadCurve(to: CGPoint(x: tipX - CGFloat(side) * w * 0.10, y: tipY + off + h * 0.04),
                                      control: CGPoint(x: cx + CGFloat(side) * w * 0.28, y: cy - h * 0.10 - lift * 0.55 + off))
                    ctx.stroke(line, with: .color(Color(red: 0.55, green: 0.42, blue: 0.22).opacity(0.45)),
                               lineWidth: max(0.7, size * 0.03))
                }
            }
            // 书脊
            var spine = Path()
            spine.move(to: CGPoint(x: cx, y: cy - h * 0.04))
            spine.addLine(to: CGPoint(x: cx, y: cy + h * 0.30))
            ctx.stroke(spine, with: .color(coverDark), lineWidth: max(1.2, size * 0.07))
        }
        .frame(width: size * 1.55, height: size)
    }
}

// 发光知树：展开的书作根，递归分形枝干（深度驱动线宽/颜色、末梢叶书、风摆随深度），
// 借分形树生成原理（p5 fractal tree / SwiftUI recursion 教程，仅借原理未移植源码）原生 Canvas 落地；
// 知识图谱节点退为枝间呼吸光点，不再用直线连线冒充树形。
struct KnowledgeTreeView: View {
    var t: Double

    private struct Seg { var a: CGPoint; var b: CGPoint; var depth: Int; var t0: Double; var t1: Double }
    private func hash(_ n: Int) -> Double {
        let x = sin(Double(n) * 12.9898) * 43758.5453
        return x - floor(x)
    }
    // 预生成枝段与末梢（确定性抖动破对称，风摆角度随深度放大）
    private func grow(w: Double, h: Double) -> ([Seg], [CGPoint]) {
        var segs: [Seg] = []; var tips: [CGPoint] = []
        func branch(_ from: CGPoint, _ angle: Double, _ len: Double, _ depth: Int, _ seed: Int) {
            let sway = sin(t * 0.9 + Double(depth) * 0.7 + Double(seed % 7)) * 0.012 * Double(8 - depth)
            // 主干/主枝分两段弯曲（角度漂移），非一根直杆；细枝单段
            let bend = depth >= 5 ? (hash(seed + 505) - 0.5) * 0.22 : 0
            let a1 = angle + sway
            let mid = CGPoint(x: Double(from.x) + cos(a1) * len * 0.52,
                              y: Double(from.y) + sin(a1) * len * 0.52)
            let a = a1 + bend
            let to = CGPoint(x: Double(mid.x) + cos(a) * len * 0.48,
                             y: Double(mid.y) + sin(a) * len * 0.48)
if depth >= 5 { segs.append(Seg(a: from, b: mid, depth: depth, t0: 0, t1: 0.52)) }
            segs.append(Seg(a: depth >= 5 ? mid : from, b: to, depth: depth,
                            t0: depth >= 5 ? 0.52 : 0, t1: 1))
            if depth == 0 { tips.append(to); return }
            let spread = 0.33 + hash(seed) * 0.13
            // 顶端优势+向重力性（程序化树木公开原理，仅借原理）：越朝上的子枝越长、
            // 横向侧枝受抑，枝角再向竖直微拉——树冠由伞形平顶变中央隆起的穹顶；
            // 本地仿真包围盒 x 41–201、顶 y≈31（画布 228×275），不裁切
            let aL = a - spread
            let aR = a + spread * (0.82 + hash(seed + 303) * 0.3)
            let shrinkL = (0.70 + hash(seed + 101) * 0.07) * (0.84 + 0.24 * max(0, -sin(aL)))
            let shrinkR = (0.70 + hash(seed + 202) * 0.07) * (0.84 + 0.24 * max(0, -sin(aR)))
            let up = -Double.pi / 2
            branch(to, aL + (up - aL) * 0.06, len * shrinkL, depth - 1, seed * 2 + 1)
            branch(to, aR + (up - aR) * 0.06, len * shrinkR, depth - 1, seed * 2 + 2)
            if depth >= 5 { // 主枝偶发第三分叉，树冠更丰满
                branch(to, a + (hash(seed + 404) - 0.5) * 0.3, len * 0.60, depth - 2, seed * 3 + 5)
            }
        }
        // 画布加宽至 228 并减小初始倾角：本地仿真树冠右缘约 212pt < 228，
        // 左右各留约 16pt 余量，不再被 Canvas 矩形直边裁切（#72/#73 帧证右侧裁切）
        branch(CGPoint(x: 0.5 * w, y: 0.84 * h), -Double.pi / 2 + 0.02, 0.185 * h, 7, 1)
        return (segs, tips)
    }

    var body: some View {
        Canvas { ctx, size in
            let w = Double(size.width), h = Double(size.height)
            // 树冠柔光垫底（Spotlight 径向衰减原理）
            let glowR = 0.62 * w
            ctx.fill(Path(ellipseIn: CGRect(x: 0.5 * w - glowR, y: 0.32 * h - glowR, width: glowR * 2, height: glowR * 2)),
                     with: .radialGradient(Gradient(colors: [Color.cyan.opacity(0.20), Color(red: 1, green: 0.85, blue: 0.4).opacity(0.07), .clear]),
                                           center: CGPoint(x: 0.5 * w, y: 0.32 * h), startRadius: 0, endRadius: glowR))
            // 根：展开的书（左右两页 + 页纹）
            var book = Path()
            book.move(to: CGPoint(x: 0.50 * w, y: 0.80 * h))
            book.addQuadCurve(to: CGPoint(x: 0.18 * w, y: 0.72 * h), control: CGPoint(x: 0.35 * w, y: 0.75 * h))
            book.addLine(to: CGPoint(x: 0.18 * w, y: 0.88 * h))
            book.addQuadCurve(to: CGPoint(x: 0.50 * w, y: 0.96 * h), control: CGPoint(x: 0.35 * w, y: 0.92 * h))
            book.addQuadCurve(to: CGPoint(x: 0.82 * w, y: 0.88 * h), control: CGPoint(x: 0.65 * w, y: 0.92 * h))
            book.addLine(to: CGPoint(x: 0.82 * w, y: 0.72 * h))
            book.addQuadCurve(to: CGPoint(x: 0.50 * w, y: 0.80 * h), control: CGPoint(x: 0.65 * w, y: 0.75 * h))
            ctx.fill(book, with: .linearGradient(
                Gradient(colors: [Color(red: 0.98, green: 0.90, blue: 0.72), Color(red: 0.82, green: 0.66, blue: 0.38)]),
                startPoint: CGPoint(x: 0, y: 0.7 * h), endPoint: CGPoint(x: 0, y: h)))
            for i in 0..<3 {
                let yy = (0.79 + Double(i) * 0.045) * h
                var lp = Path(); lp.move(to: CGPoint(x: 0.25 * w, y: yy))
                lp.addQuadCurve(to: CGPoint(x: 0.46 * w, y: yy + 0.012 * h), control: CGPoint(x: 0.36 * w, y: yy - 0.008 * h))
                ctx.stroke(lp, with: .color(Color(red: 0.55, green: 0.42, blue: 0.24).opacity(0.55)), lineWidth: 1)
                var rp = Path(); rp.move(to: CGPoint(x: 0.54 * w, y: yy + 0.012 * h))
                rp.addQuadCurve(to: CGPoint(x: 0.75 * w, y: yy), control: CGPoint(x: 0.64 * w, y: yy - 0.008 * h))
                ctx.stroke(rp, with: .color(Color(red: 0.55, green: 0.42, blue: 0.24).opacity(0.55)), lineWidth: 1)
            }
            // 根须：自主干基部弯入书页（树从书中长出，非立在书上）
            for i in 0..<5 {
                let fx = 0.30 + Double(i) * 0.10
                var root = Path()
                root.move(to: CGPoint(x: 0.5 * w, y: 0.83 * h))
                root.addQuadCurve(to: CGPoint(x: fx * w, y: (0.90 + abs(Double(i) - 2) * 0.012) * h),
                                  control: CGPoint(x: (0.5 + (fx - 0.5) * 0.45) * w, y: 0.875 * h))
                ctx.stroke(root, with: .color(Color(red: 0.40, green: 0.27, blue: 0.14).opacity(0.85)),
                           style: StrokeStyle(lineWidth: 2.6 - abs(Double(i) - 2) * 0.5, lineCap: .round))
            }
            // 分形枝干：体积光影三层描边（暗底衬宽→本色→迎光侧高光细线偏移），
            // 借程序化树木 lerpColor 深度插值+锥度原理（p5 fractal tree 公开原理，仅借原理）；
            // 配色由青绿扁平改为深棕→暖绿金，末梢叶簇半透明团块造体积感
            let (segs, tips) = grow(w: w, h: h)
            for s in segs {
                let f = Double(7 - s.depth) / 7.0
                let col = Color(red: 0.30 + (0.45 - 0.30) * f,
                                green: 0.18 + (0.62 - 0.18) * f,
                                blue: 0.08 + (0.22 - 0.08) * f)
                // 连续锥度四边形代替等宽圆头描边：段宽沿 t0→t1 在本级与下级
                // 管道模型宽度间插值，关节处宽度连续，消除竹节感（#86 帧证主干节段明显）
                func widthAt(_ tt: Double) -> Double {
                    let wHere = 0.55 + pow(Double(s.depth), 1.45) * 0.42
                    let wNext = s.depth > 0 ? 0.55 + pow(Double(s.depth - 1), 1.45) * 0.42 : 0.3
                    return wHere + (wNext - wHere) * tt
                }
                let dx = Double(s.b.x - s.a.x), dy = Double(s.b.y - s.a.y)
                let segLen = max(sqrt(dx * dx + dy * dy), 0.001)
                let nx = -dy / segLen, ny = dx / segLen
                func quad(_ grow: Double, _ shift: Double) -> Path {
                    let r0 = widthAt(s.t0) / 2 + grow, r1 = widthAt(s.t1) / 2 + grow
                    var q = Path()
                    q.move(to: CGPoint(x: Double(s.a.x) + nx * (r0 + shift), y: Double(s.a.y) + ny * (r0 + shift)))
                    q.addLine(to: CGPoint(x: Double(s.b.x) + nx * (r1 + shift), y: Double(s.b.y) + ny * (r1 + shift)))
                    q.addLine(to: CGPoint(x: Double(s.b.x) - nx * (r1 - shift), y: Double(s.b.y) - ny * (r1 - shift)))
                    q.addLine(to: CGPoint(x: Double(s.a.x) - nx * (r0 - shift), y: Double(s.a.y) - ny * (r0 - shift)))
                    q.closeSubpath()
                    return q
                }
                ctx.fill(quad(0.8, 0), with: .color(Color(red: 0.08, green: 0.05, blue: 0.02).opacity(0.55)))
                ctx.fill(quad(0, 0), with: .color(col.opacity(0.95)))
                if s.depth >= 3 {
                    ctx.fill(quad(-widthAt(0.5) * 0.34, widthAt(0.5) * 0.20),
                             with: .color(Color(red: 1, green: 0.88, blue: 0.55).opacity(0.30)))
                }
            }
            // 叶簇体积团：每三末梢一团暖绿金半透明径向团，先于叶光点垫底
            for (i, c) in tips.enumerated() where i % 3 == 0 {
                let cr = 9.0 + hash(i + 77) * 7.0
                ctx.fill(Path(ellipseIn: CGRect(x: Double(c.x) - cr, y: Double(c.y) - cr * 0.8, width: cr * 2, height: cr * 1.6)),
                         with: .radialGradient(Gradient(colors: [Color(red: 0.35, green: 0.72, blue: 0.30).opacity(0.28),
                                                                 Color(red: 1, green: 0.85, blue: 0.40).opacity(0.08), .clear]),
                                               center: c, startRadius: 0, endRadius: cr))
            }
            // 末梢：叶光点全布，叶书每九取一（呼吸脉动）
            for (i, c) in tips.enumerated() {
                let pulse = 0.75 + 0.25 * sin(t * 2 + Double(i) * 1.3)
                if i % 9 == 0 {
                    // 叶书去方块化：微型展开书（金封皮+奶油双页+书脊+页纹），
                    // 朝向按叶序黄金角 137.5° 递进取模散布（phyllotaxis 公开原理，
                    // 仅借原理未移植源码），加微风摆，不再是青色方块图标
                    let ang = (Double(i) * 2.39996).truncatingRemainder(dividingBy: 1.6) - 0.8
                        + sin(t * 1.4 + Double(i)) * 0.06
                    let s = pulse
                    func rp(_ dx: Double, _ dy: Double) -> CGPoint {
                        let ca = cos(ang), sa = sin(ang)
                        return CGPoint(x: Double(c.x) + (dx * ca - dy * sa) * s,
                                       y: Double(c.y) + (dx * sa + dy * ca) * s)
                    }
                    func poly(_ pts: [(Double, Double)]) -> Path {
                        var p = Path(); p.move(to: rp(pts[0].0, pts[0].1))
                        for q in pts.dropFirst() { p.addLine(to: rp(q.0, q.1)) }
                        p.closeSubpath(); return p
                    }
                    ctx.fill(poly([(-7, -4.5), (0, -2.8), (7, -4.5), (7, 4.8), (0, 6.2), (-7, 4.8)]),
                             with: .color(Color(red: 0.72, green: 0.46, blue: 0.12).opacity(0.97)))
                    ctx.fill(poly([(-6.2, -4), (0, -2.2), (0, 5.2), (-6.2, 3.8)]),
                             with: .color(Color(red: 0.94, green: 0.86, blue: 0.66).opacity(0.97)))
                    ctx.fill(poly([(6.2, -4), (0, -2.2), (0, 5.2), (6.2, 3.8)]),
                             with: .color(Color(red: 1, green: 0.96, blue: 0.84).opacity(0.97)))
                    var spine = Path(); spine.move(to: rp(0, -2.2)); spine.addLine(to: rp(0, 5.2))
                    ctx.stroke(spine, with: .color(Color(red: 0.45, green: 0.28, blue: 0.08).opacity(0.9)), lineWidth: 1)
                    for side in [-1.0, 1.0] {
                        var line = Path()
                        line.move(to: rp(side * 1.4, 0.6)); line.addLine(to: rp(side * 5.0, -0.4))
                        ctx.stroke(line, with: .color(Color(red: 0.55, green: 0.42, blue: 0.22).opacity(0.55)), lineWidth: 0.7)
                    }
                }
                let r = 2.4 * pulse
                ctx.fill(Path(ellipseIn: CGRect(x: Double(c.x) - r * 2.6, y: Double(c.y) - r * 2.6, width: r * 5.2, height: r * 5.2)),
                         with: .radialGradient(Gradient(colors: [Color.yellow.opacity(0.30 * pulse), .clear]),
                                               center: c, startRadius: 0, endRadius: r * 2.6))
                ctx.fill(Path(ellipseIn: CGRect(x: Double(c.x) - r, y: Double(c.y) - r, width: r * 2, height: r * 2)),
                         with: .color(Color(red: 1, green: 0.88, blue: 0.50)))
            }
        }
        .blendMode(.plusLighter)
    }
}

// MARK: - 书架墙：原墙缩放找书
struct ShelfView: View {
    var onPick: (Book) -> Void
    @State private var scale: CGFloat = 1
    @State private var lastScale: CGFloat = 1
    @State private var offset: CGSize = .zero
    @State private var lastOffset: CGSize = .zero
    @State private var picked: UUID? = nil

    var body: some View {
        GeometryReader { geo in
            ZStack {
                LinearGradient(colors: [Color(red: 0.23, green: 0.16, blue: 0.10),
                                        Color(red: 0.13, green: 0.09, blue: 0.06)],
                               startPoint: .top, endPoint: .bottom)
                    .ignoresSafeArea()
                VStack(spacing: 0) {
                    ForEach(0..<4, id: \.self) { row in
                        shelfRow(row: row, width: geo.size.width, height: geo.size.height/4)
                    }
                }
                .scaleEffect(scale)
                .offset(offset)
                .gesture(
                    MagnificationGesture()
                        .onChanged { v in scale = min(3, max(1, lastScale * v)) }
                        .onEnded { _ in lastScale = scale }
                )
                .simultaneousGesture(
                    DragGesture()
                        .onChanged { v in
                            offset = CGSize(width: lastOffset.width + v.translation.width,
                                            height: lastOffset.height + v.translation.height)
                        }
                        .onEnded { _ in lastOffset = offset }
                )
                VStack {
                    Spacer()
                    Text("双指缩放找书 · 点书抽出打开")
                        .font(.footnote).foregroundColor(.white.opacity(0.75))
                        .padding(8).background(Color.black.opacity(0.35)).cornerRadius(12)
                        .padding(.bottom, 18)
                }
            }
        }
    }

    func shelfRow(row: Int, width: CGFloat, height: CGFloat) -> some View {
        let book = sampleBooks[row]
        let titles = book.address.section.neighbors
        return VStack(spacing: 0) {
            HStack(alignment: .bottom, spacing: 3) {
                ForEach(0..<5, id: \.self) { i in
                    decoySpine(title: titles[i % titles.count], seed: row * 7 + i)
                }
                spine(book: book)
                ForEach(5..<10, id: \.self) { i in
                    decoySpine(title: titles[i % titles.count], seed: row * 11 + i)
                }
            }
            .frame(width: width, height: height-14)
            Rectangle()
                .fill(LinearGradient(colors: [Color(red: 0.42, green: 0.29, blue: 0.17),
                                              Color(red: 0.25, green: 0.16, blue: 0.09)],
                                     startPoint: .top, endPoint: .bottom))
                .frame(height: 14)
                .shadow(color: .black.opacity(0.6), radius: 6, y: 4)
        }
    }

    func spine(book: Book) -> some View {
        let isPicked = picked == book.id
        return ZStack {
            RoundedRectangle(cornerRadius: 3)
                .fill(LinearGradient(colors: [book.color, book.color, book.color],
                                     startPoint: .leading, endPoint: .trailing))
            VStack(spacing: 6) {
                Text(book.title).font(.system(size: 15, weight: .bold, design: .serif))
                    .foregroundColor(.white)
                Text(book.author).font(.system(size: 10)).foregroundColor(.white.opacity(0.8))
            }
            .rotationEffect(.degrees(90)).fixedSize()
        }
        .frame(width: 44, height: 150)
        .offset(y: isPicked ? -26 : 0)
        .shadow(color: .black.opacity(0.55), radius: isPicked ? 14 : 4, x: 3, y: 2)
        .onTapGesture {
            withAnimation(.spring(response: 0.45, dampingFraction: 0.8)) { picked = book.id }
            DispatchQueue.main.asyncAfter(deadline: .now() + 0.55) { onPick(book) }
        }
    }

    func decoySpine(title: String, seed: Int) -> some View {
        let palette: [Color] = [Color(red: 0.45, green: 0.32, blue: 0.22),
                                Color(red: 0.30, green: 0.36, blue: 0.34),
                                Color(red: 0.38, green: 0.26, blue: 0.30),
                                Color(red: 0.50, green: 0.44, blue: 0.32),
                                Color(red: 0.26, green: 0.30, blue: 0.42)]
        let c = palette[seed % palette.count]
        let h = CGFloat(138 + (seed * 13) % 26)
        let w = CGFloat(26 + (seed * 7) % 16)
        return ZStack {
            RoundedRectangle(cornerRadius: 2)
                .fill(LinearGradient(colors: [c, c, c],
                                     startPoint: .leading, endPoint: .trailing))
            Text(title).font(.system(size: 11, design: .serif)).foregroundColor(.white.opacity(0.85))
                .rotationEffect(.degrees(90)).fixedSize()
        }
        .frame(width: w, height: h)
        .shadow(color: .black.opacity(0.45), radius: 3, x: 2, y: 1)
    }
}
