import SwiftUI

/// Keep rapid edits visible inside the sheet even when the hall will redraw only once.
struct CollectionReceipt: View {
    @EnvironmentObject private var store: CollectionStore
    @Environment(\.accessibilityReduceMotion) private var reduced
    @AppStorage("desk.quiet") private var quiet = false
    @State private var current: Stamp?

    private struct Stamp: Identifiable {
        let id: Int
        let caption: String
        var leaving: Bool { caption.hasPrefix("移出") || caption.hasPrefix("撤下") }
        var sign: Bool { caption.contains("馆牌") }
    }

    var body: some View {
        ZStack {
            if let stamp = current {
                badge(stamp)
                    .id(stamp.id)
                    .task {
                        do { try await Task.sleep(for: .seconds(2.1)) } catch { return }
                        if current?.id == stamp.id { current = nil }
                    }
            }
        }
        .onChange(of: store.revision) { _, value in
            guard !store.cue.isEmpty else { return }
            current = Stamp(id: value, caption: store.cue)
        }
        .padding(.horizontal, 18).padding(.bottom, 14)
        .allowsHitTesting(false)
    }

    private func badge(_ stamp: Stamp) -> some View {
        let color: Color = stamp.leaving ? .orange : .cyan
        let symbol = stamp.sign ? "rectangle.3.group" : stamp.leaving ? "book.closed" : "books.vertical"
        return HStack(spacing: 12) {
            Image(systemName: symbol).font(.title3).foregroundStyle(color)
            Text(stamp.caption).lineLimit(2).font(.callout.weight(.medium)).foregroundStyle(.white)
        }
        .padding(.horizontal, 18).padding(.vertical, 12)
        .background(LinearGradient(colors: [color.opacity(0.25), .clear], startPoint: .topLeading,
                                   endPoint: .bottomTrailing), in: RoundedRectangle(cornerRadius: 16))
        .background(Color(white: 0.055), in: RoundedRectangle(cornerRadius: 16))
        .overlay(RoundedRectangle(cornerRadius: 16).stroke(color.opacity(0.75)))
        .shadow(color: color.opacity(0.35), radius: 8, y: 3)
        .modifier(StampFlight(sign: stamp.sign, leaving: stamp.leaving, still: reduced || quiet))
    }
}

private struct StampFlight: ViewModifier {
    let sign: Bool
    let leaving: Bool
    let still: Bool
    @State private var progress = 0.0
    func body(content: Content) -> some View {
        let t = still ? 1.0 : progress
        content
            .rotation3DEffect(.degrees((1-t) * (leaving ? -76 : 76)),
                              axis: (x: sign ? 1 : 0, y: sign ? 0 : 1, z: 0), perspective: 0.65)
            .offset(x: sign ? 0 : (1-t) * (leaving ? 40 : -40), y: (1-t) * 18)
            .opacity(0.2 + t * 0.8)
            .task {
                guard !still else { return }
                withAnimation(.spring(duration: 0.58, bounce: 0.18)) { progress = 1 }
                do { try await Task.sleep(for: .seconds(1.75)) } catch { return }
                withAnimation(.easeIn(duration: 0.32)) { progress = 0 }
            }
    }
}
