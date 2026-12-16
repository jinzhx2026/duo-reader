import SwiftUI

/// Finish only the exit that still owns this display.
@MainActor
func closeLeaves(_ ticket: Binding<UUID?>, reduced: Bool, finish: @escaping () -> Void) {
    guard ticket.wrappedValue == nil else { return }
    let token = UUID()
    withAnimation(.easeInOut(duration: reduced ? 0.20 : 1.46), completionCriteria: .removed) {
        ticket.wrappedValue = token
    } completion: {
        guard ticket.wrappedValue == token else { return }
        finish()
        ticket.wrappedValue = nil
    }
}

/// Both directions use the same path. The book and the floating instrument
/// have separate clipping, shadows and touch regions.
struct ComparisonLeaves<TextLeaf: View, Partner: View>: View {
    let showing: Bool
    let closing: Bool
    let layout: ReaderLayout
    let paper: PaperTone
    let destinationSecond: Bool
    let reduced: Bool
    @ViewBuilder var reading: () -> TextLeaf
    @ViewBuilder var partner: () -> Partner
    @State private var deployed = false

    var body: some View {
        ZStack {
            Color.clear.allowsHitTesting(false)
            if showing {
                StudyStage(progress: deployed && !closing ? 1 : 0,
                           layout: layout, paper: paper, destinationSecond: destinationSecond,
                           reduced: reduced, reading: reading(), partner: partner())
                    .transition(.identity)
            }
        }
        .onChange(of: showing, initial: true) {
            if showing {
                withAnimation(.easeInOut(duration: reduced ? 0.20 : 1.46)) { deployed = true }
            } else { deployed = false }
        }
    }
}

private struct StudyStage<Leaf: View, Card: View>: View, Animatable {
    var progress: CGFloat
    let layout: ReaderLayout
    let paper: PaperTone
    let destinationSecond: Bool
    let reduced: Bool
    let reading: Leaf
    let partner: Card
    var animatableData: CGFloat {
        get { progress }
        set { progress = newValue }
    }

    private func interval(_ start: CGFloat, _ end: CGFloat) -> CGFloat {
        let x = min(1, max(0, (progress - start) / (end - start)))
        return x * x * (3 - 2 * x)
    }

    var body: some View {
        let stacked = layout.stacked
        let other = layout.leafSize(second: stacked)
        let fold = reduced ? 1 : interval(0.05, 0.68)
        let reveal = reduced ? progress : interval(0.47, 1)
        let take = reduced ? progress : interval(0, 0.16)
        let cross = destinationSecond == stacked && !reduced ? 1 - interval(0.06, 0.61) : 0
        let gap = layout.foldInset
        let w = other.width - 36 - (stacked ? 0 : gap)
        let h = other.height - 40 - (stacked ? gap : 0)
        let card = RoundedRectangle(cornerRadius: 29, style: .continuous)
        ZStack {
            LinearGradient(colors: [paper.color, Color(red: 0.48, green: 0.60, blue: 0.60),
                                    Color(red: 0.19, green: 0.28, blue: 0.32)],
                           startPoint: .topLeading, endPoint: .bottomTrailing)
                .overlay { RadialGradient(colors: [paper.color.opacity(0.54), .clear],
                                          center: .center, startRadius: 2, endRadius: 550) }
                .allowsHitTesting(false)
            if !reduced && fold < 1 {
                FoldingLeaves(progress: fold)
                    .frame(width: stacked ? other.height : other.width,
                           height: stacked ? other.width : other.height)
                    .rotationEffect(.degrees(stacked ? -90 : 0))
                    .frame(width: other.width, height: other.height)
                    .shadow(color: .black.opacity(0.27), radius: 12, y: 9)
                    .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: stacked ? .bottom : .leading)
                    .allowsHitTesting(false)
            }
            reading
                .overlay(alignment: .leading) {
                    LinearGradient(colors: [.black.opacity(0.25), .white.opacity(0.45),
                                            .brown.opacity(0.19), .clear],
                                   startPoint: .leading, endPoint: .trailing)
                        .frame(width: 14).allowsHitTesting(false)
                }
                .shadow(color: .black.opacity(0.31 * Double(fold)), radius: 11, x: -4, y: 7)
                .scaleEffect(1 - 0.028 * fold, anchor: stacked ? .top : .trailing)
                .rotation3DEffect(.degrees(reduced ? 0 : -6 * sin(Double.pi * Double(fold))),
                                  axis: (x: 0, y: 1, z: 0), anchor: .leading, perspective: 0.35)
                .offset(x: stacked ? 0 : -cross * layout.spine,
                        y: stacked ? cross * layout.spine : 0)
                .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: stacked ? .top : .trailing)
            partner
                .frame(width: max(1, w - 16), height: max(1, h - 18))
                .padding(.horizontal, 8).padding(.vertical, 9)
                .background {
                    card.fill(.ultraThinMaterial)
                    card.fill(LinearGradient(colors: [paper.color.opacity(0.94),
                               paper.color.opacity(0.73), Color.cyan.opacity(0.09)],
                               startPoint: .topLeading, endPoint: .bottomTrailing))
                }
                .clipShape(card)
                .overlay {
                    card.strokeBorder(LinearGradient(colors: [.white, .cyan.opacity(0.27),
                        .white.opacity(0.85), .orange.opacity(0.3)], startPoint: .topLeading,
                        endPoint: .bottomTrailing), lineWidth: 1.6).allowsHitTesting(false)
                }
                .shadow(color: .black.opacity(0.24), radius: 13, x: 2, y: 10)
                .shadow(color: .cyan.opacity(0.13), radius: 5, y: -2)
                .scaleEffect(reduced ? 1 : 0.87 + 0.13 * reveal)
                .offset(x: stacked ? 0 : -gap / 2, y: (stacked ? gap / 2 : 0) + (reduced ? 0 : 19 * (1 - reveal)))
                .opacity(Double(reveal))
                .frame(width: other.width, height: other.height)
                .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: stacked ? .bottom : .leading)
            if !reduced && progress > 0.30 && progress < 1 {
                GatheringLight(t: interval(0.30, 1), stacked: stacked, spine: layout.spine)
                    .allowsHitTesting(false)
            }
        }
        .opacity(Double(take))
        .allowsHitTesting(progress >= 0.99)
        .clipped()
    }
}

private struct GatheringLight: View {
    let t: CGFloat
    let stacked: Bool
    let spine: CGFloat

    var body: some View {
        Canvas { context, size in
            let center = CGPoint(x: stacked ? size.width / 2 : spine / 2,
                                 y: stacked ? (spine + size.height) / 2 : size.height / 2)
            let origin = CGPoint(x: stacked ? size.width / 2 : spine + 16,
                                 y: stacked ? spine - 16 : size.height * 0.46)
            for i in 0..<64 {
                let u = min(1, max(0, (t - CGFloat(i % 11) * 0.024) / 0.75))
                let wave = sin(.pi * u)
                let a = CGFloat(i) * 2.4 + u * 2
                let r = CGFloat(50 + (i * 29) % 118) * wave
                let x = origin.x + (center.x - origin.x) * u + cos(a) * r
                let y = origin.y + (center.y - origin.y) * u + sin(a) * r
                let color: Color = i.isMultiple(of: 4) ? .orange : .mint
                let dot = Path(ellipseIn: CGRect(x: x - 1.8, y: y - 1.8, width: 3.6, height: 3.6))
                context.fill(dot, with: .color(color.opacity(Double(max(0, wave)))))
            }
        }
    }
}
