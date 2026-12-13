import SwiftUI

struct ContentView: View {
    @State private var opened: Book? = ProcessInfo.processInfo.arguments.contains("-reader") ? sampleBooks[0] : nil
    @State private var fontSize: CGFloat = 17
    @State private var paper = 0
    @State private var bright: Double = 0
    @State private var bookmarked = false
    @State private var showTOC = false
    @State private var enterAnim = false
    @State private var splash = !ProcessInfo.processInfo.arguments.contains("-nosplash")
    var body: some View {
        ZStack {
            if let book = opened {
                ZStack {
                    SpreadReader(book: book, fontSize: fontSize).id(fontSize)
                    VStack {
                        HStack {
                            Button { withAnimation { opened = nil } } label: { Image(systemName:"chevron.left").padding(10).background(.black.opacity(0.45)).foregroundColor(.white).clipShape(Circle()) }
                            Spacer()
                            Text(book.title).font(.subheadline.bold()).padding(.horizontal,12).padding(.vertical,7).background(.black.opacity(0.4)).foregroundColor(.white).cornerRadius(14)
                            Spacer()
                            Image(systemName: bookmarked ? "bookmark.fill" : "bookmark").onTapGesture{bookmarked.toggle()}.padding(10).background(.black.opacity(0.45)).foregroundColor(.white).clipShape(Circle())
                        }.padding()
                        Spacer()
                        HStack(spacing:22) {
                            Button{showTOC=true}label:{Label("目录",systemImage:"list.bullet")}; Button{fontSize=fontSize>=21 ? 15 : fontSize+2}label:{Label("字号",systemImage:"textformat.size")}
                            Button{paper=(paper+1)%3}label:{Label("纸色",systemImage:"circle.lefthalf.filled")}; Button{bright=bright>=0.35 ? 0 : bright+0.12}label:{Label("亮度",systemImage:"sun.max")}
                            Button{showTOC=true}label:{Label("进度",systemImage:"chart.bar")}
                        }.font(.caption).foregroundColor(.white).padding(12).background(.black.opacity(0.5)).cornerRadius(18).padding(.bottom,14)
                    }
                }.transition(.opacity)
                    .overlay(Color.black.opacity(bright).allowsHitTesting(false))
                    .sheet(isPresented:$showTOC){ VStack(spacing:16){Text(book.title).font(.title2.bold()); ForEach(1...12,id:\.self){i in Text("第\(i)页 · \(i*100/12)%").foregroundColor(.cyan)} }.padding().presentationDetents([.medium]) }
            } else {
                LibraryView { book in withAnimation(.easeInOut(duration: 0.5)) { opened = book } }
                    .transition(.opacity)
            }
        }
        .statusBarHidden(true)
        .overlay {
            if splash {
                ZStack {
                    LinearGradient(colors: [Color(red:0.02,green:0.05,blue:0.14), Color(red:0.01,green:0.02,blue:0.06)], startPoint:.top, endPoint:.bottom).ignoresSafeArea()
                    VStack(spacing:14) {
                        HStack(spacing:6){ForEach(0..<9,id:\.self){i in Image(systemName:"book.closed.fill").foregroundColor(.yellow).offset(x: enterAnim ? 90 : -120, y: CGFloat(sin(Double(i)*0.9))*22).rotationEffect(.degrees(Double(i*4-16)))}}
                        RoundedRectangle(cornerRadius:18).stroke(.cyan,lineWidth:2).frame(width: enterAnim ? 260 : 150,height: enterAnim ? 380 : 210).overlay(Text("五维之门").foregroundColor(.cyan)).shadow(color:.cyan.opacity(0.8),radius:24)
                        Text("知树阅读").font(.system(size:34,weight:.bold,design:.serif)).foregroundColor(.white)
                        Text("书龙引路 · 点击进入五维图书馆").font(.footnote).foregroundColor(.white.opacity(0.7))
                    }
                }
                .transition(.opacity)
                .onTapGesture { withAnimation { splash=false } }
                .onAppear { withAnimation(.easeInOut(duration:2.2)){enterAnim=true}; DispatchQueue.main.asyncAfter(deadline:.now()+7) { withAnimation(.easeOut(duration:0.6)) { splash=false } } }
            }
        }
    }
}

// MARK: - 书架墙：原墙缩放找书
struct ShelfView: View {
    var onPick: (Book) -> Void
    @State private var scale: CGFloat = 1
    @State private var lastScale: CGFloat = 1
    @State private var offset: CGSize = .zero
    @State private var lastOffset: CGSize = .zero
    @State private var picked: UUID? = nil

    var body: some View {
        GeometryReader { geo in
            ZStack {
                LinearGradient(colors: [Color(red: 0.23, green: 0.16, blue: 0.10),
                                        Color(red: 0.13, green: 0.09, blue: 0.06)],
                               startPoint: .top, endPoint: .bottom)
                    .ignoresSafeArea()
                VStack(spacing: 0) {
                    ForEach(0..<4, id: \.self) { row in
                        shelfRow(row: row, width: geo.size.width, height: geo.size.height/4)
                    }
                }
                .scaleEffect(scale)
                .offset(offset)
                .gesture(
                    MagnificationGesture()
                        .onChanged { v in scale = min(3, max(1, lastScale * v)) }
                        .onEnded { _ in lastScale = scale }
                )
                .simultaneousGesture(
                    DragGesture()
                        .onChanged { v in
                            offset = CGSize(width: lastOffset.width + v.translation.width,
                                            height: lastOffset.height + v.translation.height)
                        }
                        .onEnded { _ in lastOffset = offset }
                )
                VStack {
                    Spacer()
                    Text("双指缩放找书 · 点书抽出打开")
                        .font(.footnote).foregroundColor(.white.opacity(0.75))
                        .padding(8).background(Color.black.opacity(0.35)).cornerRadius(12)
                        .padding(.bottom, 18)
                }
            }
        }
    }

    func shelfRow(row: Int, width: CGFloat, height: CGFloat) -> some View {
        let book = sampleBooks[row]
        return VStack(spacing: 0) {
            HStack(alignment: .bottom, spacing: 3) {
                ForEach(0..<5, id: \.self) { i in
                    decoySpine(title: decoyTitles[(row * 5 + i) % decoyTitles.count], seed: row * 7 + i)
                }
                spine(book: book)
                ForEach(5..<10, id: \.self) { i in
                    decoySpine(title: decoyTitles[(row * 5 + i) % decoyTitles.count], seed: row * 11 + i)
                }
            }
            .frame(width: width, height: height-14)
            Rectangle()
                .fill(LinearGradient(colors: [Color(red: 0.42, green: 0.29, blue: 0.17),
                                              Color(red: 0.25, green: 0.16, blue: 0.09)],
                                     startPoint: .top, endPoint: .bottom))
                .frame(height: 14)
                .shadow(color: .black.opacity(0.6), radius: 6, y: 4)
        }
    }

    func spine(book: Book) -> some View {
        let isPicked = picked == book.id
        return ZStack {
            RoundedRectangle(cornerRadius: 3)
                .fill(LinearGradient(colors: [book.color, book.color, book.color],
                                     startPoint: .leading, endPoint: .trailing))
            VStack(spacing: 6) {
                Text(book.title).font(.system(size: 15, weight: .bold, design: .serif))
                    .foregroundColor(.white)
                Text(book.author).font(.system(size: 10)).foregroundColor(.white.opacity(0.8))
            }
            .rotationEffect(.degrees(90)).fixedSize()
        }
        .frame(width: 44, height: 150)
        .offset(y: isPicked ? -26 : 0)
        .shadow(color: .black.opacity(0.55), radius: isPicked ? 14 : 4, x: 3, y: 2)
        .onTapGesture {
            withAnimation(.spring(response: 0.45, dampingFraction: 0.8)) { picked = book.id }
            DispatchQueue.main.asyncAfter(deadline: .now() + 0.55) { onPick(book) }
        }
    }

    func decoySpine(title: String, seed: Int) -> some View {
        let palette: [Color] = [Color(red: 0.45, green: 0.32, blue: 0.22),
                                Color(red: 0.30, green: 0.36, blue: 0.34),
                                Color(red: 0.38, green: 0.26, blue: 0.30),
                                Color(red: 0.50, green: 0.44, blue: 0.32),
                                Color(red: 0.26, green: 0.30, blue: 0.42)]
        let c = palette[seed % palette.count]
        let h = CGFloat(138 + (seed * 13) % 26)
        let w = CGFloat(26 + (seed * 7) % 16)
        return ZStack {
            RoundedRectangle(cornerRadius: 2)
                .fill(LinearGradient(colors: [c, c, c],
                                     startPoint: .leading, endPoint: .trailing))
            Text(title).font(.system(size: 11, design: .serif)).foregroundColor(.white.opacity(0.85))
                .rotationEffect(.degrees(90)).fixedSize()
        }
        .frame(width: w, height: h)
        .shadow(color: .black.opacity(0.45), radius: 3, x: 2, y: 1)
    }
}
