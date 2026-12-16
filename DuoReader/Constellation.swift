import SwiftUI

enum AtlasInk {
    static let night = Color(red: 0.015, green: 0.038, blue: 0.083)
    static let ice = Color(red: 0.48, green: 0.88, blue: 1)
    static let gold = Color(red: 1, green: 0.80, blue: 0.45)
    static let silver = Color(red: 0.71, green: 0.80, blue: 0.89)

    static func symbol(_ priority: Int) -> String {
        switch priority {
        case 3: return "star.fill"
        case 2: return "pencil"
        case 1: return "bookmark.fill"
        default: return "circle.fill"
        }
    }
    static func label(_ priority: Int) -> String {
        ["已翻阅", "书签", "笔记", "重点"][priority]
    }
}

/// The library keeps its night sky. A map inside a book uses the same
/// sheet as the facing text, with darker ink instead of additive light.
struct AtlasPalette {
    let paper: PaperTone?
    var printed: Bool { paper != nil }
    var ground: Color { paper?.color ?? AtlasInk.night }
    var text: Color { printed ? Color(red: 0.135, green: 0.12, blue: 0.099) : .white }
    var silver: Color { printed ? Color(red: 0.31, green: 0.29, blue: 0.25) : AtlasInk.silver }
    var ice: Color { printed ? Color(red: 0.08, green: 0.34, blue: 0.34) : AtlasInk.ice }
    var gold: Color { printed ? Color(red: 0.48, green: 0.26, blue: 0.075) : AtlasInk.gold }
}

/// The gas and dust are an illustration. Every point, label, citation, and
/// connection is derived from the local index and is a separate native layer.
struct Constellation: View {
    let graph: KnowledgeMap
    let active: Int
    var palette = AtlasPalette(paper: nil)
    var sentenceCount = false
    var currentPage: Int? = nil
    let select: (Int) -> Void
    @Environment(\.accessibilityReduceMotion) private var still

    private func centers(in size: CGSize) -> [CGPoint] {
        let n = graph.topics.count
        let w = min(size.width, 660)
        let h = min(size.height, 510)
        let center = CGPoint(x: size.width / 2, y: size.height / 2 - 9)
        return (0..<n).map { i in
            guard i != 0 else { return center }
            let theta = Double(i - 1) * 2 * .pi / Double(max(n - 1, 1)) - .pi / 2 - 0.17
            return CGPoint(x: center.x + (w / 2 - 55) * cos(theta),
                           y: center.y + (h / 2 - 34) * sin(theta))
        }
    }

    var body: some View {
        GeometryReader { geo in
            let positions = centers(in: geo.size)
            ZStack {
                if !palette.printed {
                    Image("GalaxyDust").resizable().scaledToFill()
                    .frame(width: geo.size.width, height: geo.size.height)
                    .clipped()
                    .overlay(Color.black.opacity(0.21))
                    .mask(LinearGradient(colors: [.clear, .white, .white, .white, .clear],
                                         startPoint: .top, endPoint: .bottom))
                    .accessibilityHidden(true)
                }
                TimelineView(.animation(minimumInterval: 1.0/24, paused: still)) { tick in
                    Canvas { context, size in
                        let t = still ? 0 : tick.date.timeIntervalSinceReferenceDate
                        draw(&context, points: positions, size: size, seconds: t)
                    }
                }
                .allowsHitTesting(false)
                ForEach(graph.topics.indices, id: \.self) { index in
                    pin(index)
                        .position(x: positions[index].x, y: positions[index].y + 10)
                }
            }
            .frame(width: geo.size.width, height: geo.size.height)
        }
    }

    private func pin(_ index: Int) -> some View {
        let topic = graph.topics[index]
        let priority = topic.priority
        let chosen = active == index
        let nearby = topic.sources.contains { $0.address.page == currentPage }
        let ink = priority >= 2 ? palette.gold : palette.ice
        return Button {
            select(index)
        } label: {
            VStack(spacing: 0) {
                ZStack {
                    if priority >= 2 && !palette.printed {
                        Circle().fill(palette.ground).frame(width: 25, height: 25)
                        Circle().stroke(ink, lineWidth: 1).frame(width: 24, height: 24)
                    }
                    Image(systemName: AtlasInk.symbol(priority))
                        .font(.system(size: priority >= 2 ? 14 : (chosen ? 11 : 8), weight: .semibold))
                        .foregroundStyle(priority >= 2 || palette.printed ? ink : Color.white)
                        .shadow(color: ink, radius: palette.printed ? 0 : 5)
                        .opacity(palette.printed && priority == 0 ? 0 : 1)
                        .offset(x: palette.printed ? 14 : 0, y: palette.printed ? -9 : 0)
                }.frame(height: 32)
                    .overlay {
                        if nearby {
                            Circle().stroke(ink.opacity(0.56), lineWidth: 1.3)
                                .frame(width: 32, height: 32).shadow(color: ink.opacity(0.4), radius: 3)
                                .allowsHitTesting(false)
                        }
                    }
                    .anchorPreference(key: TopicLocations.self, value: .center) { [topic.name: $0] }
                Text(topic.name)
                    .font(.system(size: chosen ? 16 : 14, weight: chosen ? .semibold : .medium, design: palette.printed ? .serif : .default))
                    .lineLimit(1).minimumScaleFactor(0.76)
                    .foregroundStyle(priority >= 2 ? palette.gold : palette.text)
                    .padding(.horizontal, 7).frame(height: 23)
                    .background(palette.ground.opacity(chosen ? 0.96 : 0.76), in: Capsule())
                    .overlay(Capsule().stroke(ink.opacity(chosen ? 0.72 : 0.14), lineWidth: 0.8))
            }
            .frame(width: 88, height: 58)
            .contentShape(Rectangle())
        }
        .buttonStyle(.plain)
        .accessibilityLabel("\(topic.name)，\(AtlasInk.label(priority))，\(topic.sources.count) \(sentenceCount ? "句" : "页")")
        .accessibilityIdentifier("topic-\(index)")
        .accessibilityAddTraits(chosen ? .isSelected : [])
    }

    private func draw(_ ctx: inout GraphicsContext, points: [CGPoint], size: CGSize, seconds: Double) {
        func dot(_ p: CGPoint, radius: CGFloat) -> Path {
            Path(ellipseIn: CGRect(x: p.x - radius, y: p.y - radius, width: radius * 2, height: radius * 2))
        }
        if palette.printed, let center = points.first {
            skyGrid(&ctx, center: center, size: size, seconds: seconds)
        } else { ctx.blendMode = .plusLighter }
        for i in 1...110 {
            let x = CGFloat((i * 157) % 491) / 491 * size.width
            let y = CGFloat((i * i * 37) % 331) / 331 * size.height
            let power = 0.31 + 0.28 * sin(seconds * 0.86 + Double(i * 9))
            ctx.fill(dot(CGPoint(x: x, y: y), radius: i % 9 == 0 ? 1.2 : 0.6),
                     with: .color(palette.printed ? palette.gold.opacity(0.10 + power * 0.5) : .white.opacity(power)))
        }
        for edge in graph.links {
            let connected = active == edge.a || active == edge.b
            let a = points[edge.a], b = points[edge.b]
            let gold = edge.sources.contains {
                $0.priority(for: graph.topics[edge.a].name) >= 2 ||
                $0.priority(for: graph.topics[edge.b].name) >= 2
            }
            let ink = gold ? palette.gold : palette.ice
            var path = Path()
            path.move(to: a)
            path.addLine(to: b)
            let weight = min(1.65, 0.54 + Double(edge.sources.count) * 0.21)
            ctx.stroke(path, with: .color(ink.opacity(connected ? 0.72 : 0.21)),
                       lineWidth: connected ? weight : 0.65)
            if connected && !still {
                let t = (seconds * 0.18 + Double(edge.id) * 0.32).truncatingRemainder(dividingBy: 1)
                let p = CGPoint(x: a.x + (b.x - a.x) * t, y: a.y + (b.y - a.y) * t)
                if palette.printed {
                    ctx.fill(dot(p, radius: 5), with: .radialGradient(Gradient(colors: [ink.opacity(0.65), .clear]),
                             center: p, startRadius: 0, endRadius: 5))
                }
                ctx.fill(dot(p, radius: 2), with: .color(ink))
            }
        }
        for (i, p) in points.enumerated() {
            let state = graph.topics[i].priority
            let ink = state >= 2 ? palette.gold : palette.ice
            let selected = i == active
            if palette.printed {
                planet(&ctx, at: p, priority: state, selected: selected, seconds: seconds)
                continue
            }
            let radius: CGFloat = selected || state == 3 ? 36 : 22
            ctx.fill(dot(p, radius: radius), with: .radialGradient(
                Gradient(colors: [ink.opacity(0.95), ink.opacity(0.29), .clear]),
                center: p, startRadius: 0, endRadius: radius))
            if selected || state == 3 {
                ctx.stroke(dot(p, radius: 17), with: .color(ink.opacity(0.80)), lineWidth: 0.8)
                ctx.stroke(dot(p, radius: 21), with: .color(ink.opacity(0.54)),
                           style: StrokeStyle(lineWidth: 1, dash: [1, 4], dashPhase: seconds.truncatingRemainder(dividingBy: 5)))
            }
        }
    }

    // Project a tilted circular orbit, clipping the rear arc behind the
    // sphere. Labels stay in a separate, stationary hit-testing layer.
    private func planet(_ ctx: inout GraphicsContext, at p: CGPoint, priority: Int,
                        selected: Bool, seconds: Double) {
        let ink = priority >= 2 ? palette.gold : palette.ice
        let radius: CGFloat = selected ? 13 : (priority > 0 ? 9 : 6)
        let orbit: CGFloat = radius * 2.15
        let tilt = -0.32 + 0.16 * sin(seconds * 0.39)
        let phase = (seconds * 1.12).truncatingRemainder(dividingBy: 2 * .pi)
        func project(_ a: Double) -> CGPoint {
            let depth = 0.93 * sin(a)
            let k = orbit / CGFloat(1 - depth * 0.13)
            let x = k * CGFloat(cos(a))
            let y = k * CGFloat(0.37 * sin(a))
            return CGPoint(x: p.x + x * CGFloat(cos(tilt)) - y * CGFloat(sin(tilt)),
                           y: p.y + x * CGFloat(sin(tilt)) + y * CGFloat(cos(tilt)))
        }
        func arc(_ front: Bool, context: inout GraphicsContext) {
            guard selected else { return }
            var ring = Path()
            for i in 0...40 {
                let a = (front ? 0.0 : Double.pi) + Double(i) * .pi / 40
                if i == 0 { ring.move(to: project(a)) } else { ring.addLine(to: project(a)) }
            }
            context.stroke(ring, with: .color(palette.ground.opacity(front ? 0.94 : 0.5)), lineWidth: 2.6)
            context.stroke(ring, with: .color(palette.gold.opacity(front ? 0.94 : 0.55)), lineWidth: front ? 1.3 : 0.9)
            if (sin(phase) >= 0) == front {
                let satellite = project(phase)
                let d: CGFloat = front ? 3.4 : 2.4
                let disc = Path(ellipseIn: CGRect(x: satellite.x - d, y: satellite.y - d,
                                                   width: d * 2, height: d * 2))
                context.fill(disc, with: .radialGradient(Gradient(colors: [.white, .orange, palette.gold]),
                    center: CGPoint(x: satellite.x - 1, y: satellite.y - 1), startRadius: 0, endRadius: d * 1.5))
            }
        }
        let bounds = CGRect(x: p.x - radius, y: p.y - radius, width: radius * 2, height: radius * 2)
        let shadow = Path(ellipseIn: bounds.offsetBy(dx: 2, dy: 4).insetBy(dx: -5, dy: -5))
        ctx.fill(shadow, with: .radialGradient(Gradient(colors: [ink.opacity(0.36), .clear]),
            center: CGPoint(x: p.x + 2, y: p.y + 4), startRadius: radius * 0.4, endRadius: radius + 5))
        arc(false, context: &ctx)
        let key = CGPoint(x: p.x - 0.34 * radius, y: p.y - 0.43 * radius)
        let gleam = priority >= 2 ? Color(red: 1, green: 0.78, blue: 0.40) : Color(red: 0.47, green: 0.89, blue: 0.83)
        let colors = Gradient(colors: [.white, gleam, ink, Color(red: 0.035, green: 0.11, blue: 0.15)])
        ctx.fill(Path(ellipseIn: bounds), with: .radialGradient(colors, center: key, startRadius: 0, endRadius: 1.55 * radius))
        ctx.stroke(Path(ellipseIn: bounds), with: .color(ink.opacity(0.7)), lineWidth: 0.6)
        arc(true, context: &ctx)
    }

    private func skyGrid(_ ctx: inout GraphicsContext, center: CGPoint, size: CGSize, seconds: Double) {
        let r = min(size.width * 0.45, size.height * 0.48)
        let box = CGRect(x: center.x - r, y: center.y - r, width: r * 2, height: r * 2)
        ctx.fill(Path(ellipseIn: box), with: .radialGradient(Gradient(colors: [palette.ice.opacity(0.10), .clear]),
            center: center, startRadius: 0, endRadius: r))
        ctx.stroke(Path(ellipseIn: box), with: .color(palette.gold.opacity(0.27)),
                   style: StrokeStyle(lineWidth: 1.5, dash: [1, 5]))
        for i in 0..<3 {
            let a = Double(i) * .pi / 3 + 0.055 * seconds
            var plane = ctx
            plane.translateBy(x: center.x, y: center.y)
            plane.rotate(by: .radians(a))
            let ellipse = Path(ellipseIn: CGRect(x: -r, y: -r * 0.34, width: 2 * r, height: 0.68 * r))
            plane.stroke(ellipse, with: .color(palette.ice.opacity(0.15)), lineWidth: 0.7)
        }
    }
}
