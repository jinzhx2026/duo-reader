import SwiftUI

/// Finish only the exit that still owns this display.
@MainActor
func closeLeaves(_ ticket: Binding<UUID?>, reduced: Bool, finish: @escaping () -> Void) {
    guard ticket.wrappedValue == nil else { return }
    // A crossfade shows two differently scaled copies of the same text.
    // Swap the entire layout at once when motion is reduced.
    if reduced {
        var transaction = Transaction(animation: nil)
        transaction.disablesAnimations = true
        withTransaction(transaction) { finish() }
        return
    }
    let token = UUID()
    withAnimation(.easeInOut(duration: 0.78), completionCriteria: .removed) {
        ticket.wrappedValue = token
    } completion: {
        guard ticket.wrappedValue == token else { return }
        finish()
        ticket.wrappedValue = nil
    }
}

/// Both directions use the same path. The book and the floating instrument
/// have separate clipping, shadows and touch regions.
struct ComparisonLeaves<TextLeaf: View, Partner: View, Ink: View>: View {
    let showing: Bool
    let closing: Bool
    let layout: ReaderLayout
    let paper: PaperTone
    let destinationSecond: Bool
    let reduced: Bool
    let depth: CGFloat
    var readingSecond: Bool = false
    @ViewBuilder var reading: () -> TextLeaf
    @ViewBuilder var partner: () -> Partner
    @ViewBuilder var printed: () -> Ink
    @State private var deployed = false

    var body: some View {
        ZStack {
            Color.clear.allowsHitTesting(false)
            if showing {
                StudyStage(progress: deployed && !closing ? 1 : 0,
                           layout: layout, paper: paper, destinationSecond: destinationSecond,
                           reduced: reduced, depth: depth, readingSecond: readingSecond,
                           reading: reading(), partner: partner(), printed: printed())
                    .transition(.identity)
            }
        }
        .onChange(of: showing, initial: true) {
            if showing && !reduced {
                withAnimation(.easeInOut(duration: 0.78)) { deployed = true }
            } else { deployed = showing }
        }
    }
}

private struct StudyStage<Leaf: View, Card: View, Ink: View>: View, Animatable {
    var progress: CGFloat
    let layout: ReaderLayout
    let paper: PaperTone
    let destinationSecond: Bool
    let reduced: Bool
    let depth: CGFloat
    let readingSecond: Bool
    let reading: Leaf
    let partner: Card
    let printed: Ink
    var animatableData: CGFloat {
        get { progress }
        set { progress = newValue }
    }

    var body: some View {
        let stacked = layout.stacked
        let other = layout.leafSize(second: !readingSecond)
        let page = layout.leafSize(second: readingSecond)
        let side: Alignment = stacked ? .bottom : (readingSecond ? .leading : .trailing)
        let pivot: UnitPoint = stacked ? .top : (readingSecond ? .trailing : .leading)
        let phase = ComparisonPhase(progress: progress, reduced: reduced)
        let reveal = reduced ? 1 : phase.interval(0.08, 1)
        let gap = layout.foldInset
        let shift: CGFloat = stacked ? 0 : (readingSecond ? -gap : gap) / 2
        let w = other.width - 24 - (stacked ? 0 : gap)
        let h = other.height - 24 - (stacked ? gap : 0)
        let card = RoundedRectangle(cornerRadius: 22, style: .continuous)
        ZStack {
            // One continuous sheet remains opaque beneath both panes, including
            // during a reversal. Never expose a rotated back face at the fold.
            paper.color.allowsHitTesting(false)
            reading.frame(width: page.width, height: page.height).clipped()
                .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: readingSecond ? .topTrailing : .topLeading)
            if !reduced && reveal < 1 && destinationSecond == readingSecond {
                printed.frame(width: other.width, height: other.height).clipped()
                    .opacity(Double(1 - reveal))
                    .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: readingSecond ? .topLeading : .bottomTrailing)
                    .allowsHitTesting(false).accessibilityHidden(true)
            }
            partner
                .frame(width: max(1, w - 16), height: max(1, h - 18))
                .padding(.horizontal, 8).padding(.vertical, 9)
                .background {
                    card.fill(paper.color)
                    card.fill(LinearGradient(colors: [paper.color.opacity(0.94),
                               paper.color.opacity(0.73), Color.cyan.opacity(0.09)],
                               startPoint: .topLeading, endPoint: .bottomTrailing))
                }
                .clipShape(card)
                .contentShape(card)
                .overlay {
                    card.strokeBorder(LinearGradient(colors: [.white, .cyan.opacity(0.27),
                        .white.opacity(0.85), .orange.opacity(0.3)], startPoint: .topLeading,
                        endPoint: .bottomTrailing), lineWidth: 1.6).allowsHitTesting(false)
                }
                .rotation3DEffect(.degrees(Double(1 - reveal) * ((stacked || readingSecond) ? -18 : 18)),
                                  axis: (x: stacked ? 1 : 0, y: stacked ? 0 : 1, z: 0),
                                  anchor: pivot, perspective: 0.22)
                .shadow(color: .cyan.opacity(0.13), radius: 5, y: -2)
                .scaleEffect(reduced ? 1 : 0.87 + 0.13 * reveal)
                .offset(x: shift, y: (stacked ? gap / 2 : 0) + (reduced ? 0 : 19 * (1 - reveal)))
                .opacity(Double(reveal))
                .frame(width: other.width, height: other.height)
                .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: side)
            if !reduced && reveal > 0 && reveal < 1 {
                GatheringLight(t: reveal, stacked: stacked, onLeft: readingSecond)
                    .frame(width: max(1, w), height: max(1, h))
                    .clipped()
                    .offset(x: shift, y: stacked ? gap / 2 : 0)
                    .frame(width: other.width, height: other.height)
                    .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: side)
                    .allowsHitTesting(false)
            }
        }
        .opacity(Double(phase.stageOpacity))
        .allowsHitTesting(reduced || progress >= 0.99)
        .clipped()
    }
}

private struct GatheringLight: View {
    let t: CGFloat
    let stacked: Bool
    let onLeft: Bool

    var body: some View {
        Canvas { context, size in
            let center = CGPoint(x: size.width / 2, y: size.height / 2)
            let origin = CGPoint(x: stacked ? center.x : size.width * (onLeft ? 0.19 : 0.81),
                                 y: stacked ? size.height * 0.19 : size.height * 0.46)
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

struct StudyPulse {
    let term: String
    let id = UUID()
}

struct TopicLocations: PreferenceKey {
    static let defaultValue: [String: Anchor<CGPoint>] = [:]
    static func reduce(value: inout [String: Anchor<CGPoint>], nextValue: () -> [String: Anchor<CGPoint>]) {
        value.merge(nextValue(), uniquingKeysWith: { _, new in new })
    }
}

struct TopicFlight: View {
    let from: CGPoint
    let to: CGPoint
    @State private var travel: CGFloat = 0

    var body: some View {
        FlightMarks(from: from, to: to, progress: travel)
            .onAppear { withAnimation(.easeInOut(duration: 0.87)) { travel = 1 } }
            .accessibilityHidden(true)
    }
}

private struct FlightMarks: View, Animatable {
    let from: CGPoint
    let to: CGPoint
    var progress: CGFloat
    var animatableData: CGFloat {
        get { progress }
        set { progress = newValue }
    }

    var body: some View {
        Canvas { context, _ in
            guard progress < 1 else { return }
            for n in 0..<19 {
                let u = (progress - CGFloat(n) * 0.013) / 0.76
                guard u > 0, u < 1 else { continue }
                let arc = sin(.pi * u)
                let x = from.x + (to.x - from.x) * u + arc * CGFloat(n % 3 - 1) * 5
                let y = from.y + (to.y - from.y) * u - arc * CGFloat(38 + n % 4 * 5)
                let color: Color = n.isMultiple(of: 3) ? .orange : .teal
                let r: CGFloat = n == 0 ? 4 : 2
                let path = Path(ellipseIn: CGRect(x: x - r, y: y - r, width: 2*r, height: 2*r))
                context.fill(path, with: .color(color.opacity(0.92)))
            }
            let end = progress > 0.7
            let p = end ? to : from
            let radius = 9 + (end ? (progress - 0.7) : progress) * 63
            if end || progress < 0.28 {
                let circle = Path(ellipseIn: CGRect(x: p.x-radius, y: p.y-radius, width: 2*radius, height: 2*radius))
                context.stroke(circle, with: .color(.orange.opacity(0.58)), lineWidth: 2)
            }
        }
    }
}
