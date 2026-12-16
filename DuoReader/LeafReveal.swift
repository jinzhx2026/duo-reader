import SwiftUI

/// The reveal runs from the binding to the fore-edge, in page coordinates.
/// Content and its hit targets never scale or slide across the gutter.
struct LeafReveal: AnimatableModifier {
    var progress: CGFloat
    let stacked: Bool
    let second: Bool

    var animatableData: CGFloat {
        get { progress }
        set { progress = newValue }
    }

    func body(content: Content) -> some View {
        let phase = min(1, max(0, progress))
        let edge = phase * 1.44 - 0.22
        let start: UnitPoint = stacked ? .top : .leading
        let end: UnitPoint = stacked ? .bottom : .trailing
        return content
            .mask {
                LinearGradient(stops: [
                    .init(color: .white, location: max(0, edge - 0.22)),
                    .init(color: .clear, location: min(1, edge + 0.22))
                ], startPoint: second ? start : end, endPoint: second ? end : start)
                .opacity(phase <= 0 ? 0 : 1)
            }
            .overlay {
                Canvas { context, size in
                    guard phase > 0, phase < 1 else { return }
                    let length = stacked ? size.height : size.width
                    let cross = stacked ? size.width : size.height
                    func point(_ d: CGFloat, _ y: CGFloat) -> CGPoint {
                        let x = second ? d : length - d
                        return stacked ? CGPoint(x: y, y: x) : CGPoint(x: x, y: y)
                    }
                    let x = length * edge
                    let teal = Color(red: 0.08, green: 0.65, blue: 0.61)
                    let colors: [Color] = [.clear, teal.opacity(0.14), .white.opacity(0.66),
                                           Color.orange.opacity(0.09), .clear]
                    context.fill(Path(CGRect(origin: .zero, size: size)), with: .linearGradient(
                        Gradient(colors: colors), startPoint: point(x - 52, 0), endPoint: point(x + 52, 0)))
                    for i in 0..<58 {
                        let age = (CGFloat(i) * 0.618 + phase * 2).truncatingRemainder(dividingBy: 1)
                        let h = CGFloat(i * 83 % 157) / 157
                        let p = point(x - age * 88, cross * h + 6 * sin(age * 6 + CGFloat(i)))
                        let r: CGFloat = i.isMultiple(of: 6) ? 2 : 1
                        let star = Path(ellipseIn: CGRect(x: p.x-r, y: p.y-r, width: 2*r, height: 2*r))
                        context.fill(star, with: .color((i.isMultiple(of: 3) ? .orange : teal).opacity(Double(1-age))))
                    }
                }
                .allowsHitTesting(false)
            }
    }
}

extension AnyTransition {
    static func facingPage(stacked: Bool, second: Bool, reduced: Bool) -> AnyTransition {
        if reduced { return .opacity }
        return .modifier(active: LeafReveal(progress: 0, stacked: stacked, second: second),
                         identity: LeafReveal(progress: 1, stacked: stacked, second: second))
    }
}
