import SwiftUI

/// The fixed end feeds over the head of the sheet. The loose end trails
/// sideways while the silk is moving, then settles against the paper.
struct ReadingRibbon: View, Animatable {
    let layout: ReaderLayout
    let second: Bool
    var progress: CGFloat
    let reduced: Bool

    var animatableData: CGFloat {
        get { progress }
        set { progress = newValue }
    }

    var body: some View {
        let size = layout.leafSize(second: second)
        let width = min(28, max(15, size.width * 0.053))
        let length = size.height * 0.45
        let left = second && !layout.stacked ? layout.spine : 0
        let top = second && layout.stacked ? layout.spine : 0
        let fromLeft = layout.spread && !layout.stacked && !second
        let x = size.width * (fromLeft ? 0.86 : 0.14)
        let t = min(1, max(0, progress))
        return Canvas { context, _ in
            let reach = reduced ? length : length * t
            guard reach > 0 else { return }
            let swing = reduced ? 0 : sin(t * .pi) * width * (fromLeft ? -0.58 : 0.58)
            func point(_ y: CGFloat, _ side: CGFloat) -> CGPoint {
                let u = max(0, y / length)
                let bow = swing * u * u * sin(4.7 * t - 1.5 * u)
                return CGPoint(x: x + bow + side * width, y: y)
            }
            var silk = Path()
            for i in 0...24 {
                let v = point(reach * CGFloat(i) / 24, -0.5)
                if i == 0 { silk.move(to: v) } else { silk.addLine(to: v) }
            }
            silk.addLine(to: point(reach - width * 0.56, 0))
            for i in (0...24).reversed() {
                silk.addLine(to: point(reach * CGFloat(i) / 24, 0.5))
            }
            silk.closeSubpath()
            context.fill(silk, with: .linearGradient(Gradient(colors: [
                Color(red: 0.49, green: 0.035, blue: 0.035),
                Color(red: 0.92, green: 0.18, blue: 0.12),
                Color(red: 0.68, green: 0.055, blue: 0.05)]),
                startPoint: point(0, -0.5), endPoint: point(0, 0.5)))
            var stitch = Path()
            stitch.move(to: point(reach - width, -0.5))
            stitch.addLine(to: point(reach - width, 0.5))
            context.stroke(stitch, with: .color(Color(red: 1, green: 0.78, blue: 0.36)), lineWidth: 2)
        }
        .frame(width: size.width, height: size.height)
        .shadow(color: .black.opacity(0.28), radius: 3, x: 2, y: 2)
        .clipped()
        .offset(x: left, y: top)
        .frame(width: layout.size.width, height: layout.size.height, alignment: .topLeading)
        .opacity(reduced ? Double(t) : 1)
        .accessibilityHidden(true)
        .allowsHitTesting(false)
    }
}
