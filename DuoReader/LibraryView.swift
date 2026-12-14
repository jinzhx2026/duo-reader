import SwiftUI
struct LibraryView: View {
    var onPick: (Book) -> Void
    @State private var query = ""
    @State private var searchMessage: String?
    @FocusState private var editing: Bool
    @State private var flying: Book? = nil
    @State private var flyProgress: CGFloat = 0
    var body: some View {
        GeometryReader { geo in
            ZStack {
                Color(red: 0.02, green: 0.035, blue: 0.055)
                Shelf3DView(onPick: fly, aspect: geo.size.width / max(geo.size.height, 1)).frame(width:geo.size.width,height:geo.size.height)
                LinearGradient(colors:[.clear,.clear,.black.opacity(0.55)],startPoint:.top,endPoint:.bottom).ignoresSafeArea().allowsHitTesting(false)
                VStack {
                    HStack(spacing:10) {
                        Image(systemName:"cpu").foregroundColor(.cyan)
                        TextField("", text:$query, prompt:Text("检索机器人：输入书名").foregroundColor(.white.opacity(0.65)))
                            .foregroundColor(.white).autocorrectionDisabled()
                            .focused($editing)
                            .accessibilityIdentifier("book-query")
                            .submitLabel(.search)
                            .onChange(of: query) { searchMessage = nil }
                            .onSubmit { retrieve() }
                        Button("飞出") { retrieve() }.foregroundColor(.cyan).bold()
                    }
                    .padding(12).background(.black.opacity(0.55)).cornerRadius(16)
                    .overlay(RoundedRectangle(cornerRadius:16).stroke(.cyan.opacity(0.6)))
                    // 宽幅（内屏）检索框收窄居中、贴顶，避让书架主体
                    .frame(maxWidth: geo.size.width > geo.size.height ? 560 : .infinity)
                    .padding(.horizontal).padding(.top, geo.size.width > geo.size.height ? 16 : 54)
                    if let message = searchMessage {
                        Text(message).font(.callout).foregroundStyle(.white)
                            .padding(10).background(.black.opacity(0.8), in: Capsule())
                            .accessibilityIdentifier("search-result")
                    }
                    Spacer(minLength: 4)
                    ScrollView(.horizontal, showsIndicators:false) {
                        HStack(spacing:12) {
                            ForEach(sampleBooks) { book in
                                Button { fly(book) } label: {
                                    VStack(alignment:.leading,spacing:4){
                                        Text(book.title).font(.headline).foregroundColor(.white)
                                        Text(book.author).font(.caption).foregroundColor(.white.opacity(0.75))
                                    }.padding(12).background(.black.opacity(0.55)).cornerRadius(14)
                                    .overlay(RoundedRectangle(cornerRadius:14).stroke(.cyan.opacity(0.45)))
                                }
                            }
                        }.padding(.horizontal)
                    }
                    Text("双指放大 · 拖动环视 · 轻点书脊取书").font(.caption).foregroundColor(.white.opacity(0.85)).padding(.top, geo.size.width > geo.size.height ? 6 : 10).padding(.bottom, geo.size.width > geo.size.height ? 12 : 30)
                }
                if let book = flying {
                    VStack(spacing:8){
                        Image(systemName:"book.closed.fill").font(.system(size:72)).foregroundColor(.cyan)
                        Text(book.title).font(.title2.bold()).foregroundColor(.white)
                        Text(book.author).foregroundColor(.white.opacity(0.8))
                    }
                    .padding(28).background(.black.opacity(0.65)).cornerRadius(22)
                    .overlay(RoundedRectangle(cornerRadius:22).stroke(.cyan))
                    .scaleEffect(0.4 + flyProgress*0.9)
                    .offset(y: 180 - flyProgress*180)
                    .opacity(Double(flyProgress))
                    .shadow(color:.cyan.opacity(0.7),radius:24)
                }
            }
            .allowsHitTesting(flying == nil)
            .task(id: flying?.id) {
                guard let flying else { return }
                do { try await Task.sleep(for: .milliseconds(1050)) } catch { return }
                onPick(flying)
            }
        }.ignoresSafeArea()
    }
    private func retrieve() {
        let q = query.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !q.isEmpty else { searchMessage = "请输入书名或作者"; return }
        let matches = sampleBooks.filter { $0.title.contains(q) || $0.author.contains(q) }
        guard let match = matches.first else { searchMessage = "没有找到这本书"; return }
        guard matches.count == 1 else { searchMessage = "找到多本书，请补充书名"; return }
        fly(match)
    }

    private func fly(_ book: Book) {
        guard flying == nil else { return }
        editing = false
        searchMessage = nil
        flying = book
        flyProgress = 0
        withAnimation(.spring(response: 0.9, dampingFraction: 0.75)) { flyProgress = 1 }
    }
}
