import SwiftUI

/// Flyleaves behind the right page. Integrate unit-length tangents
/// from the binding, then project the visible contour. Paper that has rolled
/// under the stack is occluded by the page in front of it.
struct FoldingLeaves<Ink: View>: View, Animatable {
    var progress: CGFloat
    let depth: CGFloat
    let stock, cover: Color
    @ViewBuilder var printed: () -> Ink
    var animatableData: CGFloat {
        get { progress }
        set { progress = newValue }
    }

    var body: some View {
        Canvas { context, size in
            let w = size.width, h = size.height
            let last = min(3, Int(ceil(depth * 3)))
            for layer in 0...last {
                let delay = last == 0 ? 0 : CGFloat(layer) / CGFloat(last) * 0.156
                let t = min(1, max(0, (progress - delay) / (last == 0 ? 1 : 0.844)))
                guard t < 1 else { continue }
                let wave = sin(.pi * t)
                func contour(_ row: CGFloat) -> [CGPoint] {
                    // The lower corner leads. The free edge bends first,
                    // then the high-curvature region travels to the spine.
                    let turn = t + (row - 0.5) * 0.16 * wave
                    var x: CGFloat = 0, z: CGFloat = 0
                    var edge = [CGPoint(x: w, y: row * h)]
                    for i in 1...64 {
                        let u = (CGFloat(i) - 0.5) / 64
                        let bend = min(1, max(0, turn * 1.54 + (u - 1) * 0.54))
                        let angle = CGFloat.pi * bend * bend * (3 - 2 * bend)
                        x += cos(angle) / 64
                        z += sin(angle) / 64
                        let scale = 1 / (1 + z * 0.32)
                        let point = CGPoint(x: w - w * x * scale, y: h * (0.5 + (row - 0.5) * scale))
                        if point.x >= edge.last!.x { break }
                        edge.append(point)
                    }
                    return edge
                }
                var paper = Path()
                let top = contour(0)
                paper.addLines(top)
                for row in 1...24 {
                    if let point = contour(CGFloat(row) / 24).last { paper.addLine(to: point) }
                }
                for point in contour(1).reversed() { paper.addLine(to: point) }
                paper.closeSubpath()
                let base = layer == 0 && last > 0 ? cover : stock
                let edge = max(1, w - (top.last?.x ?? w))
                context.fill(paper, with: .color(base))
                context.fill(paper, with: .linearGradient(
                    Gradient(colors: [.black.opacity(0.23), .clear, .white.opacity(0.1), .black.opacity(0.13)]),
                    startPoint: CGPoint(x: w - edge, y: 0), endPoint: CGPoint(x: w, y: 0)))
                // The visible sheet uses the same page layout as the spread.
                // Shade out the ink as the free edge turns away from the eye.
                if layer == last, t < 0.6, let face = context.resolveSymbol(id: 0) {
                    var surface = context
                    surface.clip(to: paper)
                    let fade = min(1, max(0, (t - 0.12) / 0.48))
                    surface.opacity = Double(1 - fade * fade * (3 - 2 * fade))
                    let width = max(1, w - (contour(0.5).last?.x ?? w))
                    surface.translateBy(x: w - width, y: 0)
                    surface.scaleBy(x: width / max(1, w), y: 1)
                    surface.draw(face, at: .zero, anchor: .topLeading)
                }
                context.stroke(paper, with: .color(cover.opacity(0.6)), lineWidth: 0.7)
            }
        } symbols: {
            printed().tag(0)
        }
    }
}

/// The far half of the sheet is hidden by the book, but the curved
/// joint remains visible outside its leading edge until it leaves the screen.
struct WrappedJoint: View, Animatable {
    var progress: CGFloat
    let depth: CGFloat
    let width: CGFloat
    let stock, cover: Color
    var limit: CGFloat = 26
    var animatableData: CGFloat {
        get { progress }
        set { progress = newValue }
    }

    var body: some View {
        Canvas { ctx, size in
            let section = WrappedSection(width: width, depth: depth, progress: progress, limit: limit)
            let r = section.radius, h = size.height, seam = size.width - 1
            guard r > 0.05, h > r * 3 else { return }
            let ink = Color.black
            let page = depth <= 0 ? cover : stock
            func edge(_ a: CGFloat, _ layer: CGFloat, _ bottom: Bool) -> CGPoint {
                let p = section.point(a, layer: layer)
                let y = 0.42 * p.z
                return CGPoint(x: seam - p.x, y: bottom ? h - y : y)
            }
            func arc(_ layer: CGFloat, _ bottom: Bool) -> Path {
                var path = Path()
                for i in 0...32 {
                    let p = edge(.pi * CGFloat(i) / 32, layer, bottom)
                    if i == 0 { path.move(to: p) } else { path.addLine(to: p) }
                }
                return path
            }
            // The head and tail turn away into the stack. The long edge
            // flexes slightly between them, projecting past the cover.
            var shell = Path()
            shell.move(to: CGPoint(x: seam + 1, y: 0))
            for i in 0...16 { shell.addLine(to: edge(.pi * CGFloat(i) / 32, 1, false)) }
            let outer = seam - r
            shell.addCurve(to: edge(.pi / 2, 1, true),
                           control1: CGPoint(x: outer - r * 0.14, y: h * 0.29),
                           control2: CGPoint(x: outer - r * 0.14, y: h * 0.71))
            for i in (0...16).reversed() { shell.addLine(to: edge(.pi * CGFloat(i) / 32, 1, true)) }
            shell.addLine(to: CGPoint(x: seam + 1, y: h))
            shell.closeSubpath()
            ctx.fill(shell, with: .color(page))
            let light = Gradient(stops: [
                .init(color: ink.opacity(0.46), location: 0),
                .init(color: ink.opacity(0.13), location: 0.24),
                .init(color: .white.opacity(0.14), location: 0.60),
                .init(color: .clear, location: 0.86),
                .init(color: ink.opacity(0.13), location: 1)
            ])
            ctx.fill(shell, with: .linearGradient(light, startPoint: CGPoint(x: outer - r * 0.11, y: 0),
                                                endPoint: CGPoint(x: seam + 1, y: 0)))
            ctx.clip(to: shell)
            ctx.stroke(shell, with: .color(cover.opacity(0.72)), lineWidth: 0.85)
            guard section.lines > 0 else { return }
            for bottom in [false, true] {
                let cap = arc(1, bottom)
                ctx.fill(cap, with: .color(ink.opacity(0.12)))
                for i in 1...section.lines {
                    let layer = 1 - CGFloat(i) / CGFloat(section.lines + 1)
                    let alpha = min(1, max(0, r * (1 - layer) - 0.32))
                    ctx.stroke(arc(layer, bottom), with: .color(page.opacity(0.84 * Double(alpha))),
                               lineWidth: min(0.7, r * 0.035))
                }
            }
            for i in 1...section.lines {
                let a = CGFloat(i) * .pi / CGFloat(2 * section.lines + 2)
                var rib = Path()
                let x = seam - r * sin(a)
                rib.move(to: CGPoint(x: x, y: r * 0.84))
                rib.addCurve(to: CGPoint(x: x, y: h - r * 0.84),
                             control1: CGPoint(x: x - r * 0.12 * sin(a), y: h * 0.28),
                             control2: CGPoint(x: x - r * 0.12 * sin(a), y: h * 0.72))
                ctx.stroke(rib, with: .color(ink.opacity(0.09)), lineWidth: 0.33)
            }
        }
        .frame(width: 34)
        .offset(x: -33)
        .allowsHitTesting(false)
        .accessibilityHidden(true)
    }
}
