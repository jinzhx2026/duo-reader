import SwiftUI

/// Keep the live page in place until the front board covers it. Only this
/// overlay changes size. The shelf stays at the held pose until the blend ends.
struct ClosingJacket: View {
    let book: Book
    let onCovered: () -> Void
    let onSeated: () -> Void
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @State private var covered = false
    @State private var receding = false
    @State private var blended = false

    var body: some View {
        GeometryReader { proxy in
            let size = proxy.size
            // Portrait cover display, with room for the full board in landscape.
            let width = min(size.width * 0.46, size.height * 0.303)
            let fit = receding && !reduceMotion
            ZStack {
                Image(uiImage: BoundEdition.jacket(book))
                    .resizable()
                    .scaledToFill()
                    .frame(width: fit ? width : size.width,
                           height: fit ? width * 1.6 : size.height)
                    .background(book.color)
                    .clipped()
                    .overlay {
                        LinearGradient(colors: [.black.opacity(0.28), .clear, .white.opacity(0.16)],
                                       startPoint: .leading, endPoint: .trailing)
                            .opacity(covered ? 0 : 1)
                    }
                    .shadow(color: .black.opacity(covered ? 0 : 0.45), radius: 12, x: 8)
                    .rotation3DEffect(.degrees(covered || reduceMotion ? 0 : -90),
                                      axis: (x: 0, y: 1, z: 0), anchor: .leading, perspective: 0.32)
                    .opacity(!covered && reduceMotion ? 0 : 1)
            }
            .frame(width: size.width, height: size.height)
        }
        .opacity(blended ? 0 : 1)
        .ignoresSafeArea()
        .accessibilityHidden(true)
        .onAppear {
            withAnimation(.easeInOut(duration: reduceMotion ? 0.16 : 0.68), completionCriteria: .removed) {
                covered = true
            } completion: {
                onCovered()
                if reduceMotion {
                    blend()
                    return
                }
                withAnimation(.easeInOut(duration: 0.42), completionCriteria: .removed) {
                    receding = true
                } completion: {
                    blend()
                }
            }
        }
    }

    private func blend() {
        withAnimation(.easeInOut(duration: 0.14), completionCriteria: .removed) {
            blended = true
        } completion: {
            onSeated()
        }
    }
}
