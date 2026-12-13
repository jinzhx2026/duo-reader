import SwiftUI
struct SpreadReader: View {
    let book: Book; var fontSize: CGFloat = 17
    @State private var page = 0
    @State private var drag: CGFloat = 0
    var body: some View {
        GeometryReader { geo in
            let spread = geo.size.width > 600 || ProcessInfo.processInfo.arguments.contains("-spread")
            ZStack {
                Color(red:0.08,green:0.06,blue:0.04).ignoresSafeArea()
                if spread {
                    HStack(spacing:0) {
                        pageView(page).frame(width: geo.size.width/2)
                        pageView(min(page+1, book.pages.count-1)).frame(width: geo.size.width/2)
                    }
                    Rectangle().fill(LinearGradient(colors:[.clear,.black.opacity(0.35),.black.opacity(0.55),.black.opacity(0.35),.clear],startPoint:.leading,endPoint:.trailing)).frame(width:56)
                } else {
                    pageView(page)
                }
                if drag != 0 {
                    pageView(min(page+1, book.pages.count-1))
                        .frame(width: spread ? geo.size.width/2 : geo.size.width)
                        .rotation3DEffect(.degrees(Double(max(-70,min(70,drag/4)))), axis:(x:0,y:1,z:0), anchor:.leading, perspective:0.6)
                        .shadow(color:.black.opacity(0.35), radius:18, x:-8)
                        .offset(x: spread ? geo.size.width/4 : 0)
                        .opacity(0.96)
                }
            }
            .gesture(DragGesture().onChanged{v in drag=v.translation.width}.onEnded{v in
                if v.translation.width < -60 { page=min(page+(spread ? 2:1), book.pages.count-1) }
                if v.translation.width > 60 { page=max(page-(spread ? 2:1),0) }
                drag=0
            })
        }
    }
    func pageView(_ i:Int) -> some View {
        VStack(alignment:.leading,spacing:14){
            Text("《\(book.title)》·\(book.author)").font(.caption).foregroundColor(.cyan.opacity(0.8))
            Text(book.pages[i]).font(.system(size:fontSize,design:.serif)).lineSpacing(8)
            Spacer()
            Text("\(i+1) / \(book.pages.count)").font(.caption).foregroundColor(.secondary)
        }.padding(28).frame(maxWidth:.infinity,maxHeight:.infinity,alignment:.topLeading)
        .background(Color(red:0.985,green:0.98,blue:0.965))
    }
}
