import SwiftUI

/// A sensor update only changes the light. Page geometry comes from the
/// reserved region in the same edge-to-edge coordinate space as the book.
struct BookViewport: Equatable {
    let layout: ReaderLayout
    let hinge: ReaderHinge
    let source: String
    var barEdge: HorizontalEdge? = nil
    var systemTools: Bool { barEdge != nil && !layout.stacked }
    // A suggestion on a folded, landscape single pane. We cannot infer
    // table contact from an angle, and must never start audio on a fold.
    var offersListening: Bool {
        guard !layout.spread, layout.size.width > layout.size.height,
              let angle = hinge.degrees else { return false }
        return hinge.status != .unknown && hinge.status != .unavailable && (20...150).contains(angle)
    }
    var leadingTools: Bool { barEdge == .leading }

    func sideTools(_ insets: EdgeInsets) -> Bool {
        if barEdge != nil { return !layout.stacked }
        return layout.sideTools(hinge.status, safeHeight: layout.size.height - insets.top - insets.bottom,
                         trailing: insets.trailing)
    }

    func feedback(window: ReadingWindow, mode: ReadingMode) -> String {
        let axis = layout.spread ? (layout.stacked ? "horizontal" : "vertical") : "none"
        let angle = hinge.degrees.map { String(Int($0.rounded())) } ?? "nil"
        let pages = (window.base..<min(window.count, window.base + window.step)).map { String($0+1) }
        return [
            "source=\(source)", "status=\(hinge.status.rawValue)", "deg=\(angle)",
            "size=\(Int(layout.size.width))x\(Int(layout.size.height))",
            "axis=\(axis)", "seam=\(layout.spine)", "inset=\(layout.foldInset)",
            "bar=\(barEdge == nil ? "none" : (leadingTools ? "leading" : "trailing"))", "mode=\(mode.rawValue)", "anchor=\(window.anchor+1)", "pages=\(pages.joined(separator: ","))"
        ].joined(separator: " ")
    }
}

#if targetEnvironment(simulator)
extension EnvironmentValues {
    @Entry var labStep: Binding<Int>? = nil
}
#endif

extension EnvironmentValues {
    @Entry var bookHinge: ReaderHinge = .unavailable
    @Entry var bookHingeReceived: Bool = false
}

/// Keep one subscription mounted through entry, selection and book return.
/// Child surfaces still measure their own safe area and division region.
struct BookHingeObserver: ViewModifier {
    @State private var hinge = ReaderHinge.unavailable
    @State private var received = false

    @ViewBuilder func body(content: Content) -> some View {
        if #available(iOS 27.1, *) {
            content.environment(\.bookHinge, hinge).environment(\.bookHingeReceived, received)
                .onHingeChange { _, context in
                    received = true
                    guard let value = context.hinge else {
                        hinge = .unavailable
                        return
                    }
                    let status: ReaderHinge.Status
                    switch value.status {
                    case .closed: status = .closed
                    case .partiallyOpen: status = .partial
                    case .fullyOpen: status = .open
                    default: status = .unknown
                    }
                    hinge = ReaderHinge(status, degrees: value.angle.degrees)
                }
        } else {
            content
        }
    }
}

struct HingeBookWindow<Content: View>: View {
    @ViewBuilder var content: (BookViewport, EdgeInsets) -> Content
    @Environment(\.self) private var system
    @Environment(\.bookHinge) private var hinge
    @Environment(\.bookHingeReceived) private var received
    #if targetEnvironment(simulator)
    @State private var step = 0
    #endif

    var body: some View {
        #if targetEnvironment(simulator)
        if ProcessInfo.processInfo.arguments.contains("-folioLab") {
            laboratory
        } else {
            surface
        }
        #else
        surface
        #endif
    }

    private var surface: some View {
        GeometryReader { window in
            GeometryReader { proxy in
                let viewport = viewport(in: proxy)
                content(viewport, window.safeAreaInsets)
                    .frame(width: proxy.size.width, height: proxy.size.height)
            }
            .ignoresSafeArea(.container)
        }
    }

    private func viewport(in proxy: GeometryProxy) -> BookViewport {
        let force = ProcessInfo.processInfo.arguments.contains("-spread")
        #if targetEnvironment(simulator)
        if ProcessInfo.processInfo.arguments.contains("-innerprobe") {
            return BookViewport(layout: ReaderLayout(size: proxy.size), hinge: .unavailable, source: "fixture")
        }
        #endif
        var division: CGRect?
        var active = false
        if #available(iOS 27.1, *),
           let region = proxy.reservedRegions(kind: .division, options: .includeInactive,
                                              layoutDirectionBehavior: .fixed).first {
            division = region.frame
            active = region.isActive
        }
        var edge: HorizontalEdge?
        if #available(iOS 27.1, *) { edge = system.toolbarVerticalEdge }
        // A physical hinge may be open even when this window only owns one pane.
        let compactPane = edge != nil && system.horizontalSizeClass == .compact
        let layout = ReaderLayout(size: proxy.size, division: division, active: active,
                                  forceSpread: force, posture: hinge.status, compactPane: compactPane)
        let source = hinge.status != .unavailable ? "api" : (received ? "nil" : "geometry")
        var result = BookViewport(layout: layout, hinge: hinge, source: source)
        result.barEdge = edge
        return result
    }

    #if targetEnvironment(simulator)
    // Explicitly labelled, scaled test viewport. Never reports sensor evidence.
    private var laboratory: some View {
        GeometryReader { host in
            let sample = Self.sample(step)
            let size = sample.layout.size
            let scale = min(host.size.width / size.width, (host.size.height - 100) / size.height)
            VStack(spacing: 0) {
                Spacer(minLength: 0)
                content(sample, EdgeInsets())
                    .environment(\.labStep, $step)
                    .frame(width: size.width, height: size.height)
                    .scaleEffect(scale)
                    .frame(width: size.width * scale, height: size.height * scale)
                Spacer(minLength: 0)
                Button(sample.source == "phoneFixture" ? "模拟布局 · 375 × 667" : "模拟布局 · 切换姿态") { step = (step + 1) % 5 }
                    .disabled(sample.source == "phoneFixture")
                    .accessibilityIdentifier("next-pose")
                    .font(.caption).foregroundStyle(.white)
                    .frame(width: 192, height: 50)
                    .padding(.bottom, 44)
            }
            .frame(width: host.size.width, height: host.size.height)
            .background(Color(white: 0.12))
        }.ignoresSafeArea()
    }

    private static func sample(_ index: Int) -> BookViewport {
        if ProcessInfo.processInfo.arguments.contains("-phoneLayout") {
            let layout = ReaderLayout(size: CGSize(width: 375, height: 667))
            return BookViewport(layout: layout, hinge: .unavailable, source: "phoneFixture")
        }
        let horizontal = index == 3
        let closed = index == 4
        let half = index == 1 || horizontal
        let size = closed ? CGSize(width: 466, height: 678)
            : (horizontal ? CGSize(width: 669, height: 951) : CGSize(width: 951, height: 669))
        let div = horizontal ? CGRect(x: 0, y: 450, width: 669, height: 51)
                             : CGRect(x: 450, y: 0, width: 51, height: 669)
        let state = ReaderHinge(closed ? .closed : (half ? .partial : .open),
                                degrees: closed ? 0 : (half ? 90 : 180))
        return BookViewport(layout: ReaderLayout(size: size, division: closed ? nil : div,
                            active: half, posture: state.status), hinge: state, source: "fixture")
    }
    #endif
}


/// The platform infers a horizontal axis for some groups of text or custom
/// buttons. Give each action an independent, tappable slot on the system bar.
struct DuoBarItem<Content: View>: ToolbarContent {
    let placement: ToolbarItemPlacement
    @ViewBuilder var content: () -> Content

    var body: some ToolbarContent {
        if #available(iOS 27.1, *) {
            ToolbarItem(placement: placement) {
                ZStack { content().buttonStyle(.plain) }
                    .frame(width: 44, height: 44)
            }
            .axisBehavior(.verticalPreferred)
        } else {
            ToolbarItem(placement: placement) { content() }
        }
    }
}
