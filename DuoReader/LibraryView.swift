import SwiftUI
struct LibraryView: View {
    var arriving: Bool
    var reading: Bool
    @Binding var returning: Book?
    @State private var returningSince: Date?
    @State private var held = false
    @State private var arrivalTime = Date()
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    var onPick: (Book) -> Void
    @State private var query = ""
    @State private var searchMessage: String?
    @FocusState private var editing: Bool
    @State private var flying: Book? = nil
    @State private var launchTime = Date()
    private var retrieveDemo: Bool { ProcessInfo.processInfo.arguments.contains("-retrievedemo") }
    private var entranceDemo: Bool { ProcessInfo.processInfo.arguments.contains("-entrance") }
    private var selected: Book? { returning ?? flying }
    private var inMotion: Bool { returning != nil || (flying != nil && !held) }

    private func liveProgress(at date: Date) -> Float {
        if returning != nil {
            let time = date.timeIntervalSince(returningSince ?? date) - BookTransit.handoff
            return BookTransit(elapsed: time, returning: true).progress
        }
        if held { return 1 }
        return BookTransit(elapsed: date.timeIntervalSince(launchTime), returning: false).progress
    }

    private func scene(_ size: CGSize, progress: Float, arrival: TimeInterval = 3.1) -> some View {
        let t = Float(min(1, max(0, (arrival - 0.78) / 2.24)))
        let yaw: Float = arriving && !reduceMotion ? -1.18 * (1 - t * t * (3 - 2 * t)) : 0
        return Shelf3DView(onPick: fly, aspect: size.width / max(size.height, 1),
                           selected: selected, flight: progress, arrivalYaw: yaw, resting: reading)
            .frame(width: size.width, height: size.height)
    }

    var body: some View {
        GeometryReader { geo in
            ZStack {
                Color(red: 0.004, green: 0.008, blue: 0.015)
                if retrieveDemo || entranceDemo {
                    DemoTimeline { t in
                        scene(geo.size, progress: BookTransit.demonstration(t).progress, arrival: t)
                    }
                } else {
                    TimelineView(.animation(paused: !inMotion && !arriving)) { tick in
                        scene(geo.size, progress: liveProgress(at: tick.date),
                              arrival: tick.date.timeIntervalSince(arrivalTime))
                    }
                }
                LinearGradient(colors: [.black.opacity(0.45), .clear, .clear, .clear, .black.opacity(0.55)],
                               startPoint: .top, endPoint: .bottom)
                    .ignoresSafeArea().allowsHitTesting(false)
                console(wide: geo.size.width > geo.size.height)
                    .opacity(!arriving && (selected == nil || retrieveDemo) ? 1 : 0)
            }
            .onAppear {
                if retrieveDemo {
                    query = "夜行手记"
                    retrieve()
                }
            }
            .allowsHitTesting(selected == nil)
            .accessibilityHidden(selected != nil)
            .task(id: returning?.id) {
                guard returning != nil else { return }
                returningSince = Date()
                do {
                    try await Task.sleep(for: .seconds(BookTransit.duration + BookTransit.handoff))
                } catch { return }
                returningSince = nil
                held = false
                flying = nil
                withAnimation(.easeOut(duration: 0.22)) { returning = nil }
            }
            .task(id: flying?.id) {
                guard let flying, !retrieveDemo else { return }
                do { try await Task.sleep(for: .seconds(BookTransit.duration)) } catch { return }
                held = true
                onPick(flying)
            }
        }.ignoresSafeArea()
    }

    private func console(wide: Bool) -> some View {
        VStack {
            HStack(spacing:10) {
                Image(systemName: "scope").foregroundStyle(Color(red: 0.72, green: 0.91, blue: 1))
                TextField("", text:$query, prompt:Text("检索机器人：输入书名").foregroundColor(.white.opacity(0.65)))
                    .foregroundColor(.white).autocorrectionDisabled()
                    .focused($editing)
                    .accessibilityIdentifier("book-query")
                    .submitLabel(.search)
                    .onChange(of: query) { searchMessage = nil }
                    .onSubmit { retrieve() }
                Button("飞出") { retrieve() }.foregroundColor(.cyan).bold()
            }
            .padding(.horizontal, 16).frame(height: 48).glassPill(radius: 14)
            // 宽幅（内屏）检索框收窄居中、贴顶，避让书架主体
            .frame(maxWidth: wide ? 560 : .infinity)
            .padding(.horizontal, 22).padding(.top, wide ? 16 : 52)
            if let message = searchMessage {
                Text(message).font(.callout).foregroundStyle(.white)
                    .padding(10).background(.black.opacity(0.8), in: Capsule())
                    .accessibilityIdentifier("search-result")
            }
            Spacer(minLength: 4)
            ScrollView(.horizontal, showsIndicators:false) {
                HStack(spacing:12) {
                    ForEach(Array(sampleBooks.enumerated()), id: \.element.id) { index, book in
                        Button { fly(book) } label: {
                            VStack(alignment:.leading,spacing:4){
                                Text(String(format: "%02d  /  %02d", index + 1, sampleBooks.count))
                                    .font(.system(size: 9, weight: .medium, design: .monospaced))
                                    .tracking(1).foregroundStyle(Color(red: 0.96, green: 0.80, blue: 0.54))
                                Text(book.title).font(.system(size: 16, weight: .medium, design: .serif)).foregroundColor(.white)
                                Text(book.author).font(.caption).foregroundColor(.white.opacity(0.75))
                            }.padding(.horizontal, 13).padding(.vertical, 9)
                            .glassPill(radius: 10)
                        }
                        .accessibilityIdentifier("volume-\(index)")
                        .accessibilityLabel(book.title)
                    }
                }.padding(.horizontal)
            }
            Text("双指放大 · 拖动环视 · 轻点书脊取书").font(.caption).foregroundColor(.white.opacity(0.85)).padding(.top, wide ? 6 : 10).padding(.bottom, wide ? 12 : 30)
        }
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
        guard selected == nil else { return }
        editing = false
        searchMessage = nil
        launchTime = Date()
        flying = book
    }
}
