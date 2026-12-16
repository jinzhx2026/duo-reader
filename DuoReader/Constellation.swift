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
                TimelineView(.animation(minimumInterval: 1.0/24, paused: still || palette.printed)) { tick in
                    Canvas { context, size in
                        let t = still || palette.printed ? 0 : tick.date.timeIntervalSinceReferenceDate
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
        let ink = priority >= 2 ? palette.gold : palette.ice
        return Button {
            select(index)
        } label: {
            VStack(spacing: 0) {
                ZStack {
                    if priority >= 2 {
                        Circle().fill(palette.ground).frame(width: 25, height: 25)
                        Circle().stroke(ink, lineWidth: 1).frame(width: 24, height: 24)
                    }
                    Image(systemName: AtlasInk.symbol(priority))
                        .font(.system(size: priority >= 2 ? 14 : (chosen ? 11 : 8), weight: .semibold))
                        .foregroundStyle(priority >= 2 || palette.printed ? ink : Color.white)
                        .shadow(color: ink, radius: palette.printed ? 0 : 5)
                }.frame(height: 32)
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
        if !palette.printed { ctx.blendMode = .plusLighter }
        for i in 1...110 {
            let x = CGFloat((i * 157) % 491) / 491 * size.width
            let y = CGFloat((i * i * 37) % 331) / 331 * size.height
            let power = 0.31 + 0.28 * sin(seconds * 0.86 + Double(i * 9))
            ctx.fill(dot(CGPoint(x: x, y: y), radius: i % 9 == 0 ? 1.2 : 0.6),
                     with: .color(palette.printed ? palette.gold.opacity(0.22) : .white.opacity(power)))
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
            if connected && !still && !palette.printed {
                let t = (seconds * 0.18 + Double(edge.id) * 0.32).truncatingRemainder(dividingBy: 1)
                let p = CGPoint(x: a.x + (b.x - a.x) * t, y: a.y + (b.y - a.y) * t)
                ctx.fill(dot(p, radius: 2), with: .color(ink))
            }
        }
        for (i, p) in points.enumerated() {
            let state = graph.topics[i].priority
            let ink = state >= 2 ? palette.gold : palette.ice
            let selected = i == active
            let radius: CGFloat = selected || state == 3 ? 36 : 22
            ctx.fill(dot(p, radius: radius), with: .radialGradient(
                Gradient(colors: [ink.opacity(palette.printed ? 0.16 : 0.95), ink.opacity(palette.printed ? 0.07 : 0.29), .clear]),
                center: p, startRadius: 0, endRadius: radius))
            if selected || state == 3 {
                ctx.stroke(dot(p, radius: 17), with: .color(ink.opacity(0.80)), lineWidth: 0.8)
                ctx.stroke(dot(p, radius: 21), with: .color(ink.opacity(0.54)),
                           style: StrokeStyle(lineWidth: 1, dash: [1, 4], dashPhase: seconds.truncatingRemainder(dividingBy: 5)))
            }
        }
    }
}

