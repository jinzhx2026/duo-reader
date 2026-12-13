import SwiftUI
struct LibraryView: View {
    var onPick: (Book) -> Void
    @State private var scale: CGFloat = 1.15
    @State private var lastScale: CGFloat = 1.15
    @State private var offset: CGSize = .zero
    @State private var lastOffset: CGSize = .zero
    @State private var query = ""
    @State private var flying: Book? = nil
    @State private var flyProgress: CGFloat = 0
    var body: some View {
        GeometryReader { geo in
            ZStack {
                Group{ if let ui = Bundle.main.path(forResource:"library",ofType:"jpg").flatMap({UIImage(contentsOfFile:$0)}) { Image(uiImage:ui).resizable().scaledToFill().frame(width:geo.size.width,height:geo.size.height).clipped().scaleEffect(scale).offset(offset).rotation3DEffect(.degrees(Double(offset.width)/28),axis:(x:0,y:1,z:0),perspective:0.55) } }
                LinearGradient(colors:[.clear,.black.opacity(0.55)],startPoint:.center,endPoint:.bottom).ignoresSafeArea()
                VStack {
                    HStack(spacing:10) {
                        Image(systemName:"cpu").foregroundColor(.cyan)
                        TextField("检索机器人：输入书名", text:$query)
                            .foregroundColor(.white).autocorrectionDisabled()
                            .onSubmit { retrieve() }
                        Button("飞出") { retrieve() }.foregroundColor(.cyan).bold()
                    }
                    .padding(12).background(.black.opacity(0.55)).cornerRadius(16)
                    .overlay(RoundedRectangle(cornerRadius:16).stroke(.cyan.opacity(0.6)))
                    .padding()
                    Shelf3DView(onPick: onPick).frame(height: geo.size.height*0.52)
                    Spacer()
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
                    Text("双指放大看清书脊 · 拖动环视五维书架").font(.caption).foregroundColor(.white.opacity(0.85)).padding(.vertical,10)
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
            .gesture(MagnificationGesture().onChanged{v in scale=min(4,max(1,lastScale*v))}.onEnded{_ in lastScale=scale})
            .simultaneousGesture(DragGesture().onChanged{v in offset=CGSize(width:lastOffset.width+v.translation.width,height:lastOffset.height+v.translation.height)}.onEnded{_ in lastOffset=offset})
        }.ignoresSafeArea()
    }
    func retrieve() {
        let q = query.trimmingCharacters(in:.whitespaces)
        let book = sampleBooks.first(where:{$0.title.contains(q) || $0.author.contains(q)}) ?? sampleBooks[0]
        fly(book)
    }
    func fly(_ book: Book) {
        flying = book; flyProgress = 0
        withAnimation(.spring(response:0.9,dampingFraction:0.75)) { flyProgress = 1 }
        DispatchQueue.main.asyncAfter(deadline:.now()+1.05) { onPick(book) }
    }
}
