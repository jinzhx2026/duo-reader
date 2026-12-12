import SwiftUI

// MARK: - 阅读：宽度决定双页/单页（三态尺寸判断），拖拽翻页
struct ReaderView: View {
    let book: Book
    var onClose: () -> Void
    @State private var page = 0
    @State private var dragX: CGFloat = 0
    @State private var showControls = false

    var body: some View {
        GeometryReader { geo in
            let spread = geo.size.width > 600
            ZStack {
                Color(red: 0.10, green: 0.08, blue: 0.06).ignoresSafeArea()
                bookBody(spread: spread, size: geo.size)
                dotControls
            }
        }
    }

    func bookBody(spread: Bool, size: CGSize) -> some View {
        let pageW = spread ? size.width / 2 : size.width * 0.94
        let pageH = size.height * 0.96
        let progress = min(1, max(-1, -dragX / max(pageW, 1)))
        return ZStack {
            HStack(spacing: 0) {
                if spread { pageView(index: page, w: pageW, h: pageH) }
                pageView(index: spread ? page + 1 : page, w: pageW, h: pageH)
            }
            // 翻起页：绕书脊旋转 + 弯曲阴影近似软纸
            if dragX != 0 {
                pageView(index: progress > 0 ? (spread ? page + 1 : page) : page,
                         w: pageW, h: pageH, back: progress > 0.5)
                    .rotation3DEffect(.degrees(Double(progress) * -160),
                                      axis: (x: 0, y: 1, z: 0),
                                      anchor: .leading, perspective: 0.55)
                    .shadow(color: .black.opacity(0.35 * abs(progress)), radius: 24, x: -18 * progress, y: 6)
                    .offset(x: spread ? pageW / 2 : 0)
            }
            if spread {
                LinearGradient(colors: [.clear, .black.opacity(0.28), .clear],
                               startPoint: .leading, endPoint: .trailing)
                    .frame(width: 36)
            }
        }
        .gesture(
            DragGesture()
                .onChanged { v in dragX = v.translation.width }
                .onEnded { v in
                    let step = spread ? 2 : 1
                    withAnimation(.spring(response: 0.5, dampingFraction: 0.85)) {
                        if v.translation.width < -70 { page = min(book.pages.count - step, page + step) }
                        if v.translation.width > 70 { page = max(0, page - step) }
                        dragX = 0
                    }
                }
        )
    }

    func pageView(index: Int, w: CGFloat, h: CGFloat, back: Bool = false) -> some View {
        let safe = min(max(index, 0), book.pages.count - 1)
        return ZStack {
            RoundedRectangle(cornerRadius: 4)
                .fill(LinearGradient(colors: [Color(red: 0.985, green: 0.98, blue: 0.965),
                                              Color(red: 0.955, green: 0.945, blue: 0.92)],
                                     startPoint: .leading, endPoint: .trailing))
            VStack(alignment: .leading, spacing: 14) {
                Text("《\(book.title)》 · \(book.author)")
                    .font(.caption).foregroundColor(.secondary)
                Text(book.pages[safe])
                    .font(.system(size: 19, design: .serif))
                    .lineSpacing(9)
                    .foregroundColor(Color(red: 0.13, green: 0.12, blue: 0.11))
                Spacer()
                Text("\(safe + 1) / \(book.pages.count)")
                    .font(.caption).foregroundColor(.secondary)
                    .frame(maxWidth: .infinity, alignment: .center)
            }
            .padding(30)
            .scaleEffect(x: back ? -1 : 1, y: 1)
        }
        .frame(width: w, height: h)
        .clipped()
    }

    var dotControls: some View {
        VStack {
            Spacer()
            HStack {
                Spacer()
                if showControls {
                    HStack(spacing: 16) {
                        Button("回书架") { onClose() }
                        Button("上一页") { page = max(0, page - 1) }
                        Button("下一页") { page = min(book.pages.count - 1, page + 1) }
                    }
                    .font(.footnote).foregroundColor(.white)
                    .padding(10).background(Color.black.opacity(0.55)).cornerRadius(16)
                }
                Circle().fill(Color.white.opacity(0.85)).frame(width: 14, height: 14)
                    .shadow(radius: 4)
                    .onTapGesture { withAnimation { showControls.toggle() } }
                    .padding(16)
            }
        }
    }
}
