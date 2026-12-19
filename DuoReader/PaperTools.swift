import SwiftUI

// Controls float above the paper. The text and its pagination never move.
struct PaperTools<Items: View>: View {
    let width: CGFloat
    @ViewBuilder var items: () -> Items
    var body: some View {
        ToolRows(limit: max(44, width - 32)) {
            items()
        }
        .buttonStyle(.plain)
        .font(.system(size: 15, weight: .medium))
        .foregroundStyle(.white)
        .padding(7)
        .background(Color(red: 0.045, green: 0.125, blue: 0.16).opacity(0.96),
                    in: RoundedRectangle(cornerRadius: 23))
        .overlay(RoundedRectangle(cornerRadius: 23).stroke(.white.opacity(0.22)))
        .shadow(color: .black.opacity(0.2), radius: 8, y: 4)
        .transition(.opacity)
    }
}

private struct ToolRows: Layout {
    let limit: CGFloat
    func columns(_ count: Int) -> Int {
        let capacity = max(1, Int((limit + 3) / 47))
        let rows = max(1, (count + capacity - 1) / capacity)
        return max(1, (count + rows - 1) / rows)
    }
    func sizeThatFits(proposal: ProposedViewSize, subviews: Subviews, cache: inout ()) -> CGSize {
        let cols = columns(subviews.count)
        return CGSize(width: CGFloat(cols * 47 - 3), height: CGFloat(max(1, (subviews.count + cols - 1) / cols) * 50 - 2))
    }
    func placeSubviews(in bounds: CGRect, proposal: ProposedViewSize, subviews: Subviews, cache: inout ()) {
        let cols = columns(subviews.count)
        for (i, view) in subviews.enumerated() {
            let row = i / cols
            let count = min(cols, subviews.count - row * cols)
            let dx = (CGFloat(i % cols) - CGFloat(count - 1) / 2) * 47
            view.place(at: CGPoint(x: bounds.midX + dx, y: bounds.minY + 24 + CGFloat(row * 50)),
                       anchor: .center, proposal: ProposedViewSize(width: 44, height: 48))
        }
    }
}

struct PaperCommand: View {
    let icon: String
    let title: String
    var body: some View {
        VStack(spacing: 3) {
            Image(systemName: icon).font(.system(size: 17, weight: .medium))
                .foregroundStyle(Color(red: 0.58, green: 0.91, blue: 0.93))
            Text(title).font(.system(size: 11)).lineLimit(1).minimumScaleFactor(0.75)
        }.frame(width: 44, height: 46).contentShape(Rectangle())
    }
}

// A tap in the lower margin also works for readers who cannot hold a press.
struct PaperMargin: View {
    let id: String
    var value: String = ""
    let reveal: () -> Void
    @AppStorage("reader.marginHint.v1") private var introduced = false
    @State private var hint = false
    @Environment(\.accessibilityReduceMotion) private var reduced
    var body: some View {
        Button {
            introduced = true
            reveal()
        } label: {
            Color.clear.frame(width: 88, height: 44).contentShape(Rectangle())
        }
        .buttonStyle(.plain)
        .accessibilityLabel("展开阅读工具")
        .accessibilityValue(value)
        .accessibilityHint("听书、目录与返回书架")
        .accessibilityIdentifier(id)
        .overlay {
            if hint && !introduced {
                Text("长按打开工具  ·  双击文字批注")
                    .font(.system(size: 13, weight: .medium)).fixedSize()
                    .foregroundStyle(.white).padding(.horizontal, 14).padding(.vertical, 9)
                    .background(Color(red: 0.055, green: 0.16, blue: 0.18).opacity(0.93), in: Capsule())
                    .allowsHitTesting(false).accessibilityHidden(true)
            }
        }
        .task {
            guard !introduced else { return }
            do { try await Task.sleep(for: .milliseconds(380)) } catch { return }
            withAnimation(reduced ? nil : .easeOut(duration: 0.2)) { hint = true }
            do { try await Task.sleep(for: .milliseconds(2900)) } catch { return }
            withAnimation(reduced ? nil : .easeOut(duration: 0.3)) { hint = false }
            introduced = true
        }
        .onDisappear { if hint { introduced = true } }
    }
}

extension View {
    func paperPress(_ reveal: @escaping () -> Void) -> some View {
        simultaneousGesture(LongPressGesture(minimumDuration: 0.42, maximumDistance: 5).onEnded { _ in
            UserDefaults.standard.set(true, forKey: "reader.marginHint.v1")
            reveal()
        })
    }
}
