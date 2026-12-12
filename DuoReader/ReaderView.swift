import SwiftUI

struct ReaderView: View {
    let book: Book
    var onClose: () -> Void
    @State private var page = 0
    @State private var drag: CGSize = .zero
    @State private var showControls = false
    var body: some View {
        GeometryReader { geo in
            let spread = geo.size.width > geo.size.height || geo.size.width > 620
            ZStack {
                Color(red: 0.10, green: 0.08, blue: 0.06).ignoresSafeArea()
                bookBody(spread: spread, size: geo.size)
                dotControls
            }
        }.ignoresSafeArea()
    }
    func bookBody(spread: Bool, size: CGSize) -> some View {
        let pageW = spread ? size.width / 2 : size.width
        let pageH = size.height
        let step = spread ? 2 : 1
        let progress = min(1, max(-1, -drag.width / max(pageW, 1)))
        let turning = abs(progress) > 0.001
        return ZStack {
            HStack(spacing: 0) {
                if spread {
                    pageView(index: progress > 0 ? page : page - 2, w: pageW, h: pageH)
                    pageView(index: progress > 0 ? page + 3 : page + 1, w: pageW, h: pageH)
                } else {
                    pageView(index: progress > 0 ? page + 1 : page - 1, w: pageW, h: pageH)
                }
            }
            if turning {
                curlPage(spread: spread, pageW: pageW, pageH: pageH, progress: progress, grabY: drag.height)
                    .offset(x: spread ? pageW / 2 : 0)
            } else {
                HStack(spacing: 0) {
                    if spread { pageView(index: page, w: pageW, h: pageH) }
                    pageView(index: spread ? page + 1 : page, w: pageW, h: pageH)
                }
            }
            if spread {
                LinearGradient(colors: [.clear, .black.opacity(0.30), .clear], startPoint: .leading, endPoint: .trailing)
                    .frame(width: 40).allowsHitTesting(false)
            }
        }
        .frame(width: size.width, height: size.height)
        .gesture(DragGesture(minimumDistance: 8)
            .onChanged { v in drag = v.translation }
            .onEnded { v in
                let goNext = v.translation.width < -60 && page + step < book.pages.count
                let goPrev = v.translation.width > 60 && page - step >= 0
                withAnimation(.spring(response: 0.55, dampingFraction: 0.88)) {
                    if goNext { page += step }
                    if goPrev { page -= step }
                    drag = .zero
                }
            })
    }
    func curlPage(spread: Bool, pageW: CGFloat, pageH: CGFloat, progress: CGFloat, grabY: CGFloat) -> some View {
        let strips = 24
        let stripW = pageW / CGFloat(strips)
        let frontIndex = progress > 0 ? (spread ? page + 1 : page) : (spread ? page : page - 1)
        let backIndex = progress > 0 ? (spread ? page + 2 : page + 1) : (spread ? page - 1 : page)
        let showBack = abs(progress) > 0.5
        return ZStack {
            ForEach(0..<strips, id: \.self) { i in
                let t = CGFloat(i) / CGFloat(strips - 1)
                let angle = Double(progress) * -175 * (0.25 + 0.75 * Double(t))
                let twist = Double(max(-1, min(1, grabY / 300))) * 0.15 * Double(t) * Double(abs(progress))
                pageView(index: showBack ? backIndex : frontIndex, w: pageW, h: pageH, back: showBack)
                    .offset(x: -stripW * CGFloat(i))
                    .frame(width: stripW, height: pageH, alignment: .leading)
                    .clipped()
                    .offset(x: -pageW / 2 + stripW * (CGFloat(i) + 0.5))
                    .rotation3DEffect(.degrees(angle), axis: (x: twist, y: 1, z: 0),
                                      anchor: UnitPoint(x: 0, y: 0.5), perspective: 0.5)
                    .brightness(-0.18 * Double(abs(progress)) * sin(Double(t) * .pi))
            }
        }
        .frame(width: pageW, height: pageH)
        .shadow(color: .black.opacity(0.35 * abs(progress)), radius: 22, x: -16 * progress, y: 6)
    }
    func pageView(index: Int, w: CGFloat, h: CGFloat, back: Bool = false) -> some View {
        let safe = min(max(index, 0), book.pages.count - 1)
        return ZStack {
            Rectangle().fill(LinearGradient(colors: [Color(red: 0.985, green: 0.98, blue: 0.965),
                                                      Color(red: 0.95, green: 0.94, blue: 0.915)],
                                             startPoint: .leading, endPoint: .trailing))
            VStack(alignment: .leading, spacing: 14) {
                Text("《\(book.title)》 · \(book.author)").font(.caption).foregroundColor(.secondary)
                Text(book.pages[safe]).font(.system(size: 17, design: .serif)).lineSpacing(9)
                    .foregroundColor(Color(red: 0.13, green: 0.12, blue: 0.11))
                Spacer()
                Text("\(safe + 1) / \(book.pages.count)").font(.caption).foregroundColor(.secondary)
                    .frame(maxWidth: .infinity, alignment: .center)
            }
            .padding(.horizontal,28).padding(.top,64).padding(.bottom,28)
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
