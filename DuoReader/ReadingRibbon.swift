import SwiftUI

/// The same leather strip is shown full length at closing and partly
/// tucked into a marked page. Translate the entire strip, never stretch it.
struct LeatherBookmark: View, Animatable {
    var progress: CGFloat
    var reduced = false
    var animatableData: CGFloat {
        get { progress }
        set { progress = newValue }
    }

    var body: some View {
        let t = min(1, max(0, progress))
        let lift = reduced ? 0 : sin(.pi * t)
        return Canvas { ctx, size in
            guard t > 0 else { return }
            let w = size.width, h = size.height
            let y = reduced ? 0 : (t - 1) * h
            let brass = Gradient(colors: [
                Color(red: 0.32, green: 0.16, blue: 0.055),
                Color(red: 0.94, green: 0.72, blue: 0.34),
                Color(red: 1, green: 0.94, blue: 0.69),
                Color(red: 0.66, green: 0.39, blue: 0.13),
                Color(red: 0.97, green: 0.77, blue: 0.43)])
            let gold = GraphicsContext.Shading.linearGradient(brass, startPoint: .zero,
                endPoint: CGPoint(x: w, y: 0))
            ctx.translateBy(x: 0, y: y)
            let rect = CGRect(x: w * 0.05, y: -w, width: w * 0.9, height: h + w * 0.88)
            let strip = Path(roundedRect: rect, cornerRadius: w * 0.16)
            var side = ctx
            side.translateBy(x: w * 0.045, y: w * 0.09)
            side.fill(strip, with: .color(Color(red: 0.19, green: 0.055, blue: 0.035)))
            let leather = Gradient(colors: [
                Color(red: 0.26, green: 0.04, blue: 0.045),
                Color(red: 0.76, green: 0.19, blue: 0.13),
                Color(red: 0.53, green: 0.07, blue: 0.065),
                Color(red: 0.39, green: 0.035, blue: 0.044),
                Color(red: 0.69, green: 0.16, blue: 0.115)])
            ctx.fill(strip, with: .linearGradient(leather, startPoint: .zero, endPoint: CGPoint(x: w, y: 0)))
            for x in [w * 0.16, w * 0.84] {
                var seam = Path()
                seam.move(to: CGPoint(x: x, y: 0))
                seam.addLine(to: CGPoint(x: x, y: h - w * 0.97))
                ctx.stroke(seam, with: .color(Color(red: 0.98, green: 0.73, blue: 0.43).opacity(0.8)),
                           style: StrokeStyle(lineWidth: w * 0.035, lineCap: .round, dash: [w * 0.13, w * 0.09]))
            }
            let cap = CGRect(x: 0, y: h - w * 1.04, width: w, height: w * 0.96)
            let ferrule = Path(roundedRect: cap, cornerRadius: w * 0.14)
            side.fill(ferrule, with: .color(Color(red: 0.32, green: 0.17, blue: 0.055)))
            ctx.fill(ferrule, with: gold)
            ctx.stroke(Path(roundedRect: cap.insetBy(dx: w * 0.08, dy: w * 0.08), cornerRadius: w * 0.09),
                       with: .color(.brown.opacity(0.78)), lineWidth: w * 0.035)
            let gem = CGRect(x: w * 0.25, y: cap.midY - w * 0.25, width: w * 0.50, height: w * 0.50)
            let stone = Path(ellipseIn: gem)
            ctx.fill(stone, with: .radialGradient(Gradient(colors: [.white, .teal,
                Color(red: 0.015, green: 0.17, blue: 0.20), .black]),
                center: CGPoint(x: gem.midX - w * 0.085, y: gem.midY - w * 0.08),
                startRadius: 0, endRadius: w * 0.36))
            ctx.stroke(stone, with: .color(.brown), lineWidth: w * 0.05)
            let shine = h * (0.24 + lift * 0.55)
            ctx.fill(strip, with: .linearGradient(Gradient(colors: [.clear, .white.opacity(0.12), .clear]),
                startPoint: CGPoint(x: 0, y: shine - w * 1.8), endPoint: CGPoint(x: w, y: shine + w * 1.8)))
        }
        .rotation3DEffect(.degrees(Double(lift) * -27), axis: (x: 0, y: 1, z: 0), anchor: .top, perspective: 0.24)
        .rotationEffect(.degrees(Double(lift) * -3.2), anchor: .top)
        .shadow(color: .black.opacity(0.42), radius: 1.3 + lift * 4, x: 1.4 + lift * 5, y: 2 + lift * 6)
        .opacity(reduced ? Double(t) : 1)
        .allowsHitTesting(false)
        .accessibilityHidden(true)
    }
}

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
        let width = min(40, max(24, size.width * 0.082))
        let left = second && !layout.stacked ? layout.spine : 0
        let top = second && layout.stacked ? layout.spine : 0
        let x = size.width * (layout.spread && !layout.stacked && !second ? 0.82 : 0.18)
        return LeatherBookmark(progress: progress, reduced: reduced)
            .frame(width: width, height: size.height * 0.46)
            .frame(width: size.width, height: size.height, alignment: .topLeading)
            .offset(x: x - width / 2)
            .frame(width: size.width, height: size.height).clipped()
            .offset(x: left, y: top)
            .frame(width: layout.size.width, height: layout.size.height, alignment: .topLeading)
            .allowsHitTesting(false)
    }
}
