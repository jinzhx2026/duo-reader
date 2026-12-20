import SwiftUI
import AVFoundation

/// The offline render is silent. Decode once and hold the last frame. Keeping
/// the player off the SwiftUI update loop leaves the CPU free for the library.
private final class CanopyFilmView: UIView {
    override class var layerClass: AnyClass { AVPlayerLayer.self }
    private var screen: AVPlayerLayer { layer as! AVPlayerLayer }
    private var observer: NSObjectProtocol?
    var finished: (() -> Void)?

    func start() {
        guard let url = Bundle.main.url(forResource: "Genesis", withExtension: "mp4") else {
            DispatchQueue.main.async { [weak self] in self?.finished?() }
            return
        }
        isOpaque = false
        backgroundColor = .clear
        screen.videoGravity = .resizeAspect
        let item = AVPlayerItem(url: url)
        let player = AVPlayer(playerItem: item)
        player.isMuted = true
        player.allowsExternalPlayback = false
        player.actionAtItemEnd = .pause
        screen.player = player
        observer = NotificationCenter.default.addObserver(forName: AVPlayerItem.didPlayToEndTimeNotification,
                                                          object: item, queue: .main) { [weak self] _ in
            DispatchQueue.main.async { self?.finished?() }
        }
        player.playImmediately(atRate: 1)
    }

    func stop() {
        if let observer { NotificationCenter.default.removeObserver(observer) }
        observer = nil
        screen.player?.pause()
        screen.player = nil
        finished = nil
    }
}

private struct CanopyFilm: UIViewRepresentable {
    let done: () -> Void
    func makeUIView(context: Context) -> CanopyFilmView {
        let view = CanopyFilmView()
        view.finished = done
        view.start()
        return view
    }
    func updateUIView(_ uiView: CanopyFilmView, context: Context) { uiView.finished = done }
    static func dismantleUIView(_ uiView: CanopyFilmView, coordinator: ()) { uiView.stop() }
}

struct LibraryThreshold: View {
    let started: Bool
    let ready: Bool
    let prewarm: () -> Void
    let enter: () -> Void
    let finish: () -> Void
    @Environment(\.accessibilityReduceMotion) private var reduced
    @AppStorage("desk.quiet") private var quiet = false
    @State private var entryRequested = false
    @State private var revealed = false
    @State private var fading = false
    private var still: Bool { reduced || quiet }

    // The previous .task(id: started) can resume before SwiftUI cancels it.
    private func requestEntry() {
        guard !started, !entryRequested else { return }
        entryRequested = true
        enter()
    }

    private func complete() {
        guard !revealed else { return }
        revealed = true
        ArchiveAudit.record("canopy-complete")
        if !started && !entryRequested { prewarm() }
    }

    var body: some View {
        GeometryReader { geo in
            let wide = geo.size.width > geo.size.height * 1.35
            let width = min(geo.size.width * (wide ? 0.57 : 1.0), geo.size.height * (wide ? 0.83 : 0.66), 720)
            let group = wide ? AnyLayout(HStackLayout(spacing: 12)) : AnyLayout(VStackLayout(spacing: 6))
            Button(action: requestEntry) {
                group {
                    ZStack {
                        Image(still || revealed ? "CanopyRest" : "BookCanopy")
                            .resizable().scaledToFit()
                        if !still && !revealed {
                            CanopyFilm(done: complete).allowsHitTesting(false)
                        }
                    }
                    .frame(width: width, height: width * 7 / 6)
                    .accessibilityHidden(true)
                    VStack(spacing: 14) {
                        Text("知树阅读")
                            .font(.system(size: wide ? 24 : 29, weight: .medium, design: .serif))
                            .tracking(7).foregroundStyle(Color(red: 1, green: 0.91, blue: 0.71))
                        Text(started ? "正在展开书馆" : "轻触进入图书馆")
                            .font(.system(size: 13, weight: .regular)).tracking(3)
                            .foregroundStyle(Color(red: 0.60, green: 0.81, blue: 0.87))
                    }
                    .lineLimit(1).minimumScaleFactor(0.72)
                }
                .frame(maxWidth: .infinity, maxHeight: .infinity)
                .background(Color(red: 2/255, green: 6/255, blue: 15/255))
                .contentShape(Rectangle())
            }
            .opacity(fading ? 0 : 1)
            .buttonStyle(ThresholdPress()).allowsHitTesting(!started)
            .accessibilityIdentifier("enter-library")
            .accessibilityLabel("知树阅读，轻触进入图书馆")
            .onAppear { ArchiveAudit.record("threshold-shown") }
            #if targetEnvironment(simulator)
            // Measure the button action independently of XCTest launch/idle latency.
            // Do not delay prewarming. The trace must prove the action won the race.
            .task(id: started) {
                guard !started, ArchiveAudit.enabled,
                      ProcessInfo.processInfo.arguments.contains("-earlyEntryProbe") else { return }
                do { try await Task.sleep(for: .milliseconds(300)) } catch { return }
                guard !Task.isCancelled else { return }
                ArchiveAudit.record("entry-source-programmatic")
                requestEntry()
            }
            #endif
            .task(id: started) {
                if started {
                    // A tap skips the film even when the gallery is still loading.
                    if !revealed { revealed = true; ArchiveAudit.record("canopy-skipped") }
                    return
                }
                guard !still else { return }
                // Give the decoder the first frames, then assemble behind the opaque film.
                do { try await Task.sleep(for: .milliseconds(650)) } catch { return }
                guard !Task.isCancelled, !revealed, !entryRequested else { return }
                ArchiveAudit.record("prewarm-start")
                prewarm()
            }
            .task(id: still) {
                // A missing frame or decoder error must never block entry.
                if !still {
                    do { try await Task.sleep(for: .seconds(4.4)) } catch { return }
                }
                if !Task.isCancelled { complete() }
            }
            .task(id: started && ready) {
                guard started && ready else { return }
                ArchiveAudit.record("threshold-ready")
                if !still {
                    withAnimation(.easeOut(duration: 0.22)) { fading = true }
                    #if targetEnvironment(simulator)
                    ArchiveAudit.mark("sleep-start")
                    #endif
                    do { try await Task.sleep(for: .milliseconds(250)) } catch { return }
                    #if targetEnvironment(simulator)
                    ArchiveAudit.mark("sleep-resumed")
                    #endif
                }
                if !Task.isCancelled { finish() }
            }
        }.ignoresSafeArea()
    }
}

private struct ThresholdPress: ButtonStyle {
    func makeBody(configuration: Configuration) -> some View { configuration.label }
}
