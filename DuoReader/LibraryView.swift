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
                Group{ if let ui = Bundle.main.path(forResource:"library",ofType:"jpg").flatMap({UIImage(contentsOfFile:$0)}) { Image(uiImage:ui).resizable().scaledToFill().frame(width:geo.size.width,height:geo.size.height).clipped().brightness(-0.16).saturation(0.82).scaleEffect(scale).offset(offset).rotation3DEffect(.degrees(Double(offset.width)/28),axis:(x:0,y:1,z:0),perspective:0.55) } }
                // 背景压暗+暗角（借 React Bits Dome/Bend Gallery vignette/fade 原理）：
                // 照片退为环境，3D 书架成为主体，不再与背景同亮度抢戏
                RadialGradient(colors:[.clear,.black.opacity(0.62)],center:.center,startRadius:180,endRadius:620).ignoresSafeArea().allowsHitTesting(false)
                LinearGradient(colors:[.black.opacity(0.35),.clear,.black.opacity(0.65)],startPoint:.top,endPoint:.bottom).ignoresSafeArea().allowsHitTesting(false)
                // 书架全屏底衬（借 React Bits Dome/Bend Gallery 全屏画廊 +
                // fade/vignette 边缘消融原理）：3D 场景铺满整屏，搜索与
                // 书卡浮于其上，地板延伸至屏底不再切出硬横线
                Shelf3DView(onPick: onPick, aspect: geo.size.width / max(geo.size.height, 1)).frame(width:geo.size.width,height:geo.size.height)
                LinearGradient(colors:[.clear,.clear,.black.opacity(0.55)],startPoint:.top,endPoint:.bottom).ignoresSafeArea().allowsHitTesting(false)
                VStack {
                    HStack(spacing:10) {
                        Image(systemName:"cpu").foregroundColor(.cyan)
                        TextField("", text:$query, prompt:Text("检索机器人：输入书名").foregroundColor(.white.opacity(0.65)))
                            .foregroundColor(.white).autocorrectionDisabled()
                            .onSubmit { retrieve() }
                        Button("飞出") { retrieve() }.foregroundColor(.cyan).bold()
                    }
                    .padding(12).background(.black.opacity(0.55)).cornerRadius(16)
                    .overlay(RoundedRectangle(cornerRadius:16).stroke(.cyan.opacity(0.6)))
                    // 宽幅（内屏）检索框收窄居中、贴顶，避让书架主体
                    .frame(maxWidth: geo.size.width > geo.size.height ? 560 : .infinity)
                    .padding(.horizontal).padding(.top, geo.size.width > geo.size.height ? 16 : 54)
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
                    Text("双指放大看清书脊 · 拖动环视五维书架").font(.caption).foregroundColor(.white.opacity(0.85)).padding(.top, geo.size.width > geo.size.height ? 6 : 10).padding(.bottom, geo.size.width > geo.size.height ? 12 : 30)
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
