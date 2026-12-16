import SwiftUI

/// A removable satin marker, on the selected leaf even for an off-centre fold.
struct ReadingRibbon: View {
    let layout: ReaderLayout
    let second: Bool
    let inserted: Bool
    let reduced: Bool

    var body: some View {
        let size = layout.leafSize(second: second)
        let width = min(28, max(15, size.width * 0.053))
        let length = size.height * 0.45
        let left = second && !layout.stacked ? layout.spine : 0
        let top = second && layout.stacked ? layout.spine : 0
        let x = layout.spread && !layout.stacked && !second ? size.width * 0.86 : size.width * 0.14
        return ZStack(alignment: .bottom) {
            LinearGradient(colors: [Color(red: 0.49, green: 0.035, blue: 0.035),
                                    Color(red: 0.92, green: 0.18, blue: 0.12),
                                    Color(red: 0.68, green: 0.055, blue: 0.05)],
                           startPoint: .leading, endPoint: .trailing)
            Color(red: 1, green: 0.78, blue: 0.36).frame(height: 2).padding(.bottom, width)
        }
        .frame(width: width, height: length)
        .clipShape(NotchedEnd())
        .shadow(color: .black.opacity(0.28), radius: 3, x: 2, y: 2)
        .offset(y: inserted || reduced ? 0 : -length - 10)
        .frame(width: size.width, height: size.height, alignment: .topLeading)
        .clipped()
        .offset(x: left + x - width / 2, y: top)
        .frame(width: layout.size.width, height: layout.size.height, alignment: .topLeading)
        .opacity(inserted || !reduced ? 1 : 0)
        .accessibilityHidden(true)
        .allowsHitTesting(false)
    }

    private struct NotchedEnd: Shape {
        func path(in rect: CGRect) -> Path {
            var path = Path()
            path.addLines([.zero, CGPoint(x: rect.width, y: 0), CGPoint(x: rect.width, y: rect.height),
                           CGPoint(x: rect.midX, y: rect.height - rect.width * 0.56),
                           CGPoint(x: 0, y: rect.height)])
            path.closeSubpath()
            return path
        }
    }
}
