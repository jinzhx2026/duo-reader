import SwiftUI

/// Flyleaves behind the right page. Integrate unit-length tangents
/// from the binding, then project the visible contour. Paper that has rolled
/// under the stack is occluded by the page in front of it.
struct FoldingLeaves<Ink: View>: View, Animatable {
    var progress: CGFloat
    @ViewBuilder var printed: () -> Ink
    var animatableData: CGFloat {
        get { progress }
        set { progress = newValue }
    }

    var body: some View {
        Canvas { context, size in
            let w = size.width, h = size.height
            for layer in 0...3 {
                let delay = CGFloat(layer) * 0.052
                let t = min(1, max(0, (progress - delay) / 0.844))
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
                let tint = 0.97 - 0.055 * Double(layer)
                let edge = max(1, w - (top.last?.x ?? w))
                context.fill(paper, with: .linearGradient(
                    Gradient(colors: [.black.opacity(0.85), Color(white: tint),
                                      Color(red: 0.97, green: 0.94, blue: 0.86),
                                      Color(red: 0.68, green: 0.60, blue: 0.50)]),
                    startPoint: CGPoint(x: w - edge * 1.14, y: 0), endPoint: CGPoint(x: w, y: 0)))
                // The visible sheet uses the same page layout as the spread.
                // Shade out the ink as the free edge turns away from the eye.
                if layer == 3, t < 0.6, let face = context.resolveSymbol(id: 0) {
                    var surface = context
                    surface.clip(to: paper)
                    let fade = min(1, max(0, (t - 0.12) / 0.48))
                    surface.opacity = Double(1 - fade * fade * (3 - 2 * fade))
                    let width = max(1, w - (contour(0.5).last?.x ?? w))
                    surface.translateBy(x: w - width, y: 0)
                    surface.scaleBy(x: width / max(1, w), y: 1)
                    surface.draw(face, at: .zero, anchor: .topLeading)
                }
                context.stroke(paper, with: .color(.brown.opacity(0.4)), lineWidth: 0.7)
            }
        } symbols: {
            printed().tag(0)
        }
    }
}
