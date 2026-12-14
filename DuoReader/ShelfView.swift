import SwiftUI

struct ContentView: View {
    @State private var opened: Book? = ProcessInfo.processInfo.arguments.contains("-reader") ? sampleBooks[0] : nil
    @State private var fontSize: CGFloat = 17
    @State private var paper = 0
    @State private var bright: Double = 0
    @State private var bookmarked = false
    @State private var showTOC = false
    // 控件收起为小圆点（不挡阅读）；-dockcollapsed 为 CI 取证的收起态
    @State private var controlsVisible = !ProcessInfo.processInfo.arguments.contains("-dockcollapsed")
    @State private var splash = !ProcessInfo.processInfo.arguments.contains("-nosplash")
    // 开书光影过渡（验收第4项）：选书后先播开书仪式再进阅读器；
    // -openbook 为脚本化演示模式（循环播放，供 CI 分段取帧验证动态）
    @State private var opening: Book? = ProcessInfo.processInfo.arguments.contains("-openbook") ? sampleBooks[0] : nil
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

    private func dockItem(_ index: Int, _ icon: String, _ label: String, action: @escaping () -> Void) -> some View {
        Button(action: action) {
            VStack(spacing: 3) {
                Image(systemName: icon).font(.system(size: 17, weight: .semibold))
                    .foregroundColor(.cyan)
                    .shadow(color: .cyan.opacity(0.55), radius: 5)
                Text(label).font(.caption2).foregroundColor(.white.opacity(0.92))
            }.frame(width: 52, height: 46).contentShape(Rectangle())
        }.buttonStyle(DockPressStyle())
        .opacity(controlsVisible ? 1 : 0)
        .offset(y: controlsVisible ? 0 : 14)
        .animation(.spring(response: 0.4, dampingFraction: 0.7).delay(Double(index) * 0.06), value: controlsVisible)
    }
    var body: some View {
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
    }
    private var main: some View {
        ZStack {
            if let book = opened {
                ZStack {
                    SpreadReader(book: book, fontSize: fontSize).id(fontSize)
                    VStack(spacing: 6) {
                        HStack {
                            Button { withAnimation { opened = nil } } label: {
                                Image(systemName: "chevron.left").font(.body.bold()).foregroundColor(.white)
                                    .frame(width: 40, height: 40).glassOrb()
                            }.buttonStyle(DockPressStyle())
                            Spacer()
                            Text(book.title).font(.subheadline.bold()).foregroundColor(.white)
                                .padding(.horizontal, 14).padding(.vertical, 8).glassPill()
                            Spacer()
                            Button { bookmarked.toggle() } label: {
                                Image(systemName: bookmarked ? "bookmark.fill" : "bookmark")
                                    .foregroundColor(bookmarked ? Color(red: 1, green: 0.82, blue: 0.35) : .white)
                                    .frame(width: 40, height: 40).glassOrb()
                            }.buttonStyle(DockPressStyle())
                        }.padding(.horizontal).padding(.top, 10)
                        .opacity(controlsVisible ? 1 : 0)
                        .offset(y: controlsVisible ? 0 : -18)
                        .allowsHitTesting(controlsVisible)
                        Spacer()
                        // 科幻玻璃 Dock：触摸无悬停放大，借 Floating Dock 的按压回退+spring；
                        // 展开时逐项 stagger 浮入（Anime.js stagger 原理），收起后只剩发光小圆点
                        HStack(spacing: 4) {
                            dockItem(0, "list.bullet", "目录") { showTOC = true }
                            dockItem(1, "textformat.size", "字号") { fontSize = fontSize >= 21 ? 15 : fontSize + 2 }
                            dockItem(2, "circle.lefthalf.filled", "纸色") { paper = (paper + 1) % 3 }
                            dockItem(3, "sun.max", "亮度") { bright = bright >= 0.35 ? 0 : bright + 0.12 }
                            dockItem(4, "chart.bar", "进度") { showTOC = true }
                        }
                        .padding(.horizontal, 10).padding(.vertical, 8).glassPill(radius: 24)
                        .opacity(controlsVisible ? 1 : 0)
                        .offset(y: controlsVisible ? 0 : 26)
                        .allowsHitTesting(controlsVisible)
                        Button {
                            withAnimation(.spring(response: 0.42, dampingFraction: 0.72)) { controlsVisible.toggle() }
                        } label: {
                            Circle().fill(Color.cyan)
                                .frame(width: 9, height: 9)
                                .shadow(color: .cyan.opacity(0.9), radius: 6)
                                .frame(width: 34, height: 22)
                                .contentShape(Rectangle())
                        }.buttonStyle(DockPressStyle())
                        .accessibilityLabel(controlsVisible ? "收起控件" : "展开控件")
                    }.padding(.bottom, 8)
                }.transition(.opacity)
                    .overlay(Color.black.opacity(bright).allowsHitTesting(false))
                    .sheet(isPresented:$showTOC){ VStack(spacing:16){Text(book.title).font(.title2.bold()); ForEach(1...12,id:\.self){i in Text("第\(i)页 · \(i*100/12)%").foregroundColor(.cyan)} }.padding().presentationDetents([.medium]) }
            } else {
                LibraryView { book in withAnimation(.easeInOut(duration: 0.35)) { opening = book } }
                    .transition(.opacity)
            }
        }
        .statusBarHidden(true)
        .overlay {
            if let book = opening {
                OpenBookView(book: book, looping: openDemo) {
                    withAnimation(.easeInOut(duration: 0.4)) { opened = book; opening = nil }
                }
                .transition(.opacity)
            }
        }
        .overlay {
            if splash {
                EntranceView(looping: ProcessInfo.processInfo.arguments.contains("-entrance")) { withAnimation(.easeOut(duration:0.6)) { splash=false } }
                    .transition(.opacity)
            }
        }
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

// MARK: - 开书光影：聚光锥 + 封面扫光 + 书脊金粉 + 封面 3D 翻开
// 借鉴：Aceternity Spotlight（大椭圆低透明填充约 0.21 + 重模糊 + 2s ease 入场的参数原理，
// 自有许可证，仅借原理未移植源码）；EmergeTools/Pow shine（MIT，对角扫光约 1s 的原理）；
// twostraws/Vortex magic/fireflies（MIT，中心 burst、黄光 ramp 渐隐、plusLighter 的参数原理）
// → SwiftUI TimelineView/Canvas/rotation3DEffect 原生落地，不引外部依赖。
struct OpenBookView: View {
    let book: Book
    var looping: Bool = false
    var onDone: () -> Void
    @State private var start = Date()

    private func clamp01(_ v: Double) -> Double { min(max(v, 0), 1) }
    private func ease(_ v: Double) -> Double { 1 - pow(1 - clamp01(v), 3) }
    private func rand(_ i: Int, _ salt: Double) -> Double {
        let x = sin(Double(i) * 12.9898 + salt * 78.233) * 43758.5453
        return x - floor(x)
    }

    var body: some View {
        TimelineView(.animation) { tl in
            let raw = tl.date.timeIntervalSince(start)
            let t = looping ? raw.truncatingRemainder(dividingBy: 3.4) : raw
            let appear = ease(t / 0.45)
            let shineP = clamp01((t - 0.15) / 0.9)
            let openP = ease((t - 0.55) / 0.85)
            let burstP = clamp01((t - 0.6) / 0.95)
            let fade = looping ? clamp01((t - 3.05) / 0.3) : clamp01((t - 1.5) / 0.25)
            GeometryReader { geo in
                // 展开后双页总宽≈1.93*bookW（含 158° 透视与 1.05 放大），取 0.40 屏宽使封二+内页完整入画不裁切
                let bookW = min(geo.size.width * 0.40, 250)
                let bookH = bookW * 1.42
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
                    ZStack {
                        // 内页：封面翻开后露出，带正文与中缝阴影
                        RoundedRectangle(cornerRadius: 10)
                            .fill(LinearGradient(colors: [Color(red: 0.985, green: 0.975, blue: 0.95),
                                                          Color(red: 0.94, green: 0.92, blue: 0.88)],
                                                 startPoint: .leading, endPoint: .trailing))
                            .overlay(alignment: .leading) {
                                LinearGradient(colors: [.black.opacity(0.28), .clear],
                                               startPoint: .leading, endPoint: .trailing)
                                    .frame(width: 34)
                            }
                            .overlay {
                                VStack(alignment: .leading, spacing: 12) {
                                    Text(book.title).font(.title3.bold()).foregroundColor(.black.opacity(0.82))
                                    Text(book.author).font(.caption).foregroundColor(.secondary)
                                    Text(book.pages[0]).font(.system(size: 13, design: .serif))
                                        .lineSpacing(6).foregroundColor(.black.opacity(0.75))
                                        .lineLimit(9)
                                    Spacer()
                                }.padding(22)
                            }
                            .frame(width: bookW, height: bookH)
                            .scaleEffect(0.94 + 0.06 * openP)
                        // 封面：绕书脊（左缘）3D 翻开，过半切换为封二内衬防镜像
                        cover(bookW: bookW, bookH: bookH, shineP: shineP, openP: openP)
                            .rotation3DEffect(.degrees(-158 * openP), axis: (x: 0, y: 1, z: 0),
                                              anchor: .leading, perspective: 0.55)
                            .shadow(color: .black.opacity(0.55), radius: 26, x: 14, y: 10)
                    }
                    .scaleEffect((0.82 + 0.18 * appear) * (1 + 0.05 * openP))
                    // 翻开时整体右移 0.42 书宽：158° 封二左伸≈0.93 书宽、内页右伸 1 书宽，取此值使双页整体居中
                    .offset(x: bookW * 0.42 * openP, y: 34 * (1 - appear))
                    .opacity(1 - fade)
                    // 书脊金粉 burst：放射 + 黄光 ramp 渐隐（Vortex 参数原理）
                    Canvas { ctx, size in
                        guard burstP > 0, burstP < 1 else { return }
                        let cx = size.width / 2 - bookW / 2 + bookW * 0.42 * openP, cy = size.height / 2
                        for i in 0..<64 {
                            let ang = rand(i, 11) * 2 * .pi
                            let dist = (0.25 + rand(i, 13)) * 230 * ease(burstP)
                            let x = cx + cos(ang) * dist
                            let y = cy + sin(ang) * dist * 0.82 - burstP * 46
                            let alpha = sin(burstP * .pi) * 0.9
                            let r = 1.1 + rand(i, 17) * 2.6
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
        .onAppear {
            if !looping {
                DispatchQueue.main.asyncAfter(deadline: .now() + 1.78) { onDone() }
            }
        }
    }

    private func cover(bookW: CGFloat, bookH: CGFloat, shineP: Double, openP: Double) -> some View {
        let inside = openP > 0.5
        return ZStack {
            // 封面底色必须不透明：渐变压暗用黑叠加，避免 book.color.opacity 透出内页正文
            RoundedRectangle(cornerRadius: 10)
                .fill(inside
                      ? LinearGradient(colors: [Color(red: 0.93, green: 0.89, blue: 0.80),
                                                Color(red: 0.86, green: 0.80, blue: 0.68)],
                                       startPoint: .leading, endPoint: .trailing)
                      : LinearGradient(colors: [book.color, book.color],
                                       startPoint: .topLeading, endPoint: .bottomTrailing))
            if !inside {
                LinearGradient(colors: [.clear, .black.opacity(0.28)],
                               startPoint: .topLeading, endPoint: .bottomTrailing)
            }
            if !inside {
                RoundedRectangle(cornerRadius: 8)
                    .stroke(Color(red: 1, green: 0.84, blue: 0.42).opacity(0.85), lineWidth: 1.4)
                    .padding(12)
                VStack(spacing: 10) {
                    Image(systemName: "book.closed.fill")
                        .font(.system(size: 34)).foregroundColor(Color(red: 1, green: 0.84, blue: 0.42))
                    Text(book.title).font(.system(size: 30, weight: .bold, design: .serif))
                        .foregroundColor(.white)
                    Text(book.author).font(.subheadline).foregroundColor(.white.opacity(0.8))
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
    @State private var start = Date()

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
        TimelineView(.animation) { tl in
            let rawT = tl.date.timeIntervalSince(start)
            let t = looping ? rawT.truncatingRemainder(dividingBy: 6) : rawT
            let p = min(t / 2.2, 1.0)                       // 入场进度 0→1
            let ease = 1 - pow(1 - p, 3)                    // easeOutCubic
            ZStack {
                LinearGradient(colors: [Color(red: 0.02, green: 0.05, blue: 0.14),
                                        Color(red: 0.01, green: 0.02, blue: 0.06)],
                               startPoint: .top, endPoint: .bottom).ignoresSafeArea()
                Canvas { ctx, size in
                    // 星野：闪烁 + 缓慢视差漂移（Galaxy 原理）
                    for i in 0..<130 {
                        let depth = rand(i, 3)
                        let x = (rand(i, 1) * Double(size.width) + t * (2 + depth * 6)).truncatingRemainder(dividingBy: Double(size.width))
                        let y = rand(i, 2) * Double(size.height)
                        let tw = 0.25 + 0.75 * abs(sin(t * (0.8 + depth) + Double(i)))
                        let r = 0.7 + depth * 1.9
                        ctx.fill(Path(ellipseIn: CGRect(x: x - r, y: y - r, width: r * 2, height: r * 2)),
                                 with: .color(.white.opacity(tw * (0.35 + depth * 0.6))))
                    }
                    // 金粉上升：黄光淡出 ramp + 光晕（Vortex fireflies 参数原理）
                    for i in 0..<42 {
                        let seed = rand(i, 7)
                        let life = (seed + t * 0.07 * (0.6 + seed)).truncatingRemainder(dividingBy: 1)
                        let x = rand(i, 5) * Double(size.width) + sin(t * 0.9 + Double(i) * 1.7) * 14
                        let y = Double(size.height) * (1 - life)
                        let alpha = sin(life * .pi) * 0.85
                        let r = 1.2 + seed * 2.4
                        ctx.fill(Path(ellipseIn: CGRect(x: x - r * 2.4, y: y - r * 2.4, width: r * 4.8, height: r * 4.8)),
                                 with: .radialGradient(Gradient(colors: [Color.yellow.opacity(alpha * 0.32), .clear]),
                                                       center: CGPoint(x: x, y: y), startRadius: 0, endRadius: r * 2.4))
                        ctx.fill(Path(ellipseIn: CGRect(x: x - r, y: y - r, width: r * 2, height: r * 2)),
                                 with: .color(Color(red: 1, green: 0.85, blue: 0.4).opacity(alpha)))
                    }
                }
                .blendMode(.plusLighter)
                .ignoresSafeArea()

                VStack(spacing: 16) {
                    // 书龙：九本书沿三次贝塞尔路径飞行（Anime.js createMotionPath 原理：
                    // 路径采样给位置、切线给转角、offset 错峰排成龙身；MIT，仅借原理）
                    ZStack {
                        // 金粉尾迹：沿路径向后采样、透明度按 trailFade 幂衰减
                        // （React Bits Fading Stars trailLength/trailFade 参数原理，MIT+Commons Clause，仅借原理）
                        Canvas { ctx, _ in
                            let headU = 0.30 + ease * 0.48
                            for k in 0..<42 {
                                let f = Double(k) / 41
                                let u = headU - 0.42 * f
                                guard u > 0.01 else { continue }
                                let pt = dragonPoint(u)
                                let wob = sin(t * 3.0 - f * 9) * 4 * f
                                let r = 3.2 * pow(1 - f, 1.6) + 0.4
                                let a = pow(1 - f, 1.6) * 0.75 * ease
                                ctx.fill(Path(ellipseIn: CGRect(x: pt.x - r * 2.2, y: pt.y + wob - r * 2.2,
                                                                width: r * 4.4, height: r * 4.4)),
                                         with: .radialGradient(Gradient(colors: [Color(red: 1, green: 0.82, blue: 0.35).opacity(a), .clear]),
                                                               center: CGPoint(x: pt.x, y: pt.y + wob),
                                                               startRadius: 0, endRadius: r * 2.2))
                            }
                        }
                        .blendMode(.plusLighter)
                        ForEach(0..<9, id: \.self) { i in
                            let u = min(max(0.30 + ease * 0.48 - Double(i) * 0.052, 0.0), 1.0)
                            let pt = dragonPoint(u)
                            let ang = dragonAngle(u)
                            let flap = sin(t * 6.0 - Double(i) * 0.9)
                            DragonBookView(size: 30 - CGFloat(i) * 1.7, flap: flap,
                                           warmth: Double(i) * 0.02)
                                .shadow(color: .yellow.opacity(0.65), radius: 6)
                                .rotationEffect(.degrees(ang * 0.55 + flap * 5))
                                .position(x: pt.x, y: pt.y + CGFloat(sin(t * 2.2 - Double(i) * 0.7)) * 3)
                                .opacity((0.35 + ease * 0.65) * min(1.0, u / 0.03))
                        }
                    }
                    .frame(width: 330, height: 92)

                    // 五维之门：双层光框，门内发光知树为核心
                    ZStack {
                        RoundedRectangle(cornerRadius: 22)
                            .fill(RadialGradient(colors: [Color.cyan.opacity(0.20), Color.blue.opacity(0.04)],
                                                 center: .center, startRadius: 10, endRadius: 230))
                        RoundedRectangle(cornerRadius: 22).stroke(.cyan, lineWidth: 2)
                            .shadow(color: .cyan.opacity(0.85), radius: 22)
                        RoundedRectangle(cornerRadius: 16).stroke(Color(red: 1, green: 0.82, blue: 0.35).opacity(0.75), lineWidth: 1)
                            .padding(9)
                        KnowledgeTreeView(t: t)
                            .frame(width: 228, height: 275)
                            .scaleEffect(0.82 + ease * 0.18)
                            .opacity(ease)
                        // 双扇光门滑开（Anime.js timeline 时序原理：门缝光先亮→双扇错峰滑开→露树，MIT 仅借原理）
                        let doorP = min(max((p - 0.25) / 0.6, 0), 1)
                        let doorEase = 1 - pow(1 - doorP, 3)
                        GeometryReader { g in
                            let half = g.size.width / 2
                            ForEach([-1.0, 1.0], id: \.self) { side in
                                RoundedRectangle(cornerRadius: 18)
                                    .fill(LinearGradient(colors: [Color(red: 0.03, green: 0.10, blue: 0.22).opacity(0.96),
                                                                  Color(red: 0.02, green: 0.05, blue: 0.14).opacity(0.96)],
                                                         startPoint: .top, endPoint: .bottom))
                                    .overlay(RoundedRectangle(cornerRadius: 18)
                                        .stroke(Color.cyan.opacity(0.35), lineWidth: 1))
                                    .frame(width: half, height: g.size.height)
                                    .offset(x: side < 0 ? -doorEase * half : half + doorEase * half)
                                    .opacity(1 - doorEase * 0.9)
                            }
                            // 门缝光：开启瞬间最亮，滑开后渐隐
                            Rectangle()
                                .fill(LinearGradient(colors: [.clear, Color.cyan.opacity(sin(doorP * .pi) * 0.9), .clear],
                                                     startPoint: .leading, endPoint: .trailing))
                                .frame(width: 26, height: g.size.height)
                                .position(x: half, y: g.size.height / 2)
                                .blendMode(.plusLighter)
                        }
                        .clipShape(RoundedRectangle(cornerRadius: 22))
                        .allowsHitTesting(false)
                        VStack {
                            Spacer()
                            Text("五 维 之 门").font(.caption.bold()).foregroundColor(.cyan)
                                .padding(.bottom, 16)
                        }
                    }
                    .frame(width: 150 + ease * 112, height: 225 + ease * 155)

                    Text("知树阅读").font(.system(size: 34, weight: .bold, design: .serif)).foregroundColor(.white)
                        .shadow(color: .cyan.opacity(0.6), radius: 12)
                    Text("书龙引路 · 点击进入五维图书馆").font(.footnote).foregroundColor(.white.opacity(0.75))
                }
                .frame(maxWidth: .infinity, maxHeight: .infinity)
            }
            .frame(maxWidth: .infinity, maxHeight: .infinity)
            .ignoresSafeArea()
        }
        .contentShape(Rectangle())
        .onTapGesture { onEnter() }
        .onAppear { if !looping { DispatchQueue.main.asyncAfter(deadline: .now() + 7) { onEnter() } } }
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
        return VStack(spacing: 0) {
            HStack(alignment: .bottom, spacing: 3) {
                ForEach(0..<5, id: \.self) { i in
                    decoySpine(title: decoyTitles[(row * 5 + i) % decoyTitles.count], seed: row * 7 + i)
                }
                spine(book: book)
                ForEach(5..<10, id: \.self) { i in
                    decoySpine(title: decoyTitles[(row * 5 + i) % decoyTitles.count], seed: row * 11 + i)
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
