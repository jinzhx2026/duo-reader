import SwiftUI
import AVFoundation

private struct NarrationTrack: Decodable, Identifiable {
    let id: String
    let title: String
    let lines: [String]
    let cue: TimeInterval
    let audio: Data

    static func load() throws -> [NarrationTrack] {
        guard let url = Bundle.main.url(forResource: "ParallelReadings", withExtension: "plist")
        else { throw CocoaError(.fileNoSuchFile) }
        let tracks = try PropertyListDecoder().decode([Self].self, from: Data(contentsOf: url))
        guard !tracks.isEmpty, Set(tracks.map(\.id)).count == tracks.count,
              tracks.allSatisfy({ $0.lines.count == 2 && $0.cue > 0 && !$0.audio.isEmpty })
        else { throw CocoaError(.fileReadCorruptFile) }
        return tracks
    }
}

@MainActor
private final class PassagePlayer: ObservableObject {
    @Published private(set) var tracks: [NarrationTrack] = []
    @Published private(set) var current: NarrationTrack?
    @Published private(set) var fraction = 0.0
    @Published private(set) var playing = false
    @Published private(set) var second = false
    @Published private(set) var error = ""
    private let audio = StudioPlayer()
    private var duration = 0.0

    func load() async {
        guard tracks.isEmpty else { return }
        do {
            let list = try await Task.detached(priority: .userInitiated) { try NarrationTrack.load() }.value
            guard !Task.isCancelled else { return }
            tracks = list
            select(list[0])
        } catch { self.error = "未能打开共读录音" }
    }

    func select(_ track: NarrationTrack) {
        audio.stop(reset: true)
        playing = false
        current = track
        fraction = 0
        second = false
        error = ""
        duration = (try? AVAudioPlayer(data: track.audio).duration) ?? 0
        if duration <= track.cue { error = "这段录音暂不可用，请切换语言或声音" }
    }

    func pause() {
        guard playing else { return }
        audio.stop(reset: false)
        playing = false
    }

    func jump(_ toSecond: Bool) {
        guard let track = current, duration > track.cue else { return }
        let resume = playing
        pause()
        let time = toSecond ? track.cue : 0
        audio.positionForNextStart(time)
        second = toSecond
        fraction = time / duration
        if resume { toggle() }
    }

    func toggle() {
        guard let track = current, duration > track.cue else { return }
        if playing { pause(); return }
        if fraction >= 1 { jump(false) }
        playing = true
        error = ""
        do {
            try audio.start(track.audio, speed: 1, progress: { [weak self] progress in
                guard let self else { return }
                self.fraction = min(progress, 0.9999)
                self.second = progress * self.duration >= track.cue
            }, completion: { [weak self] ok in
                guard let self else { return }
                self.playing = false
                if ok { self.fraction = 1; self.second = true }
                else { self.error = "播放中断，请重试" }
            })
        } catch {
            playing = false
            self.error = "无法播放这段录音"
        }
    }
}

struct ParallelReading: View {
    @StateObject private var player = PassagePlayer()
    @StateObject private var comparison = LampVoice()
    @State private var comparing = false

    private func endComparison() {
        comparison.stop()
        comparing = false
    }

    private func compare(_ track: NarrationTrack) {
        if comparison.playing { endComparison(); return }
        player.pause()
        player.jump(false)
        comparison.move(to: 0)
        comparing = true
        let language = track.id.hasPrefix("zh-") ? "zh-CN" : track.id
        let joiner = ["zh-CN", "ja"].contains(language) ? "" : " "
        comparison.toggle([track.lines.joined(separator: joiner)], profile: LampProfile(), force: language)
    }
    @Environment(\.dismiss) private var dismiss
    @Environment(\.scenePhase) private var phase
    private let pine = Color(red: 0.06, green: 0.28, blue: 0.25)

    var body: some View {
        NavigationStack {
            VStack(spacing: 12) {
                if let track = player.current {
                    Menu {
                        ForEach(player.tracks) { entry in
                            Button {
                                endComparison()
                                player.select(entry)
                            } label: {
                                if entry.id == track.id { Label(entry.title, systemImage: "checkmark") }
                                else { Text(entry.title) }
                            }
                            .accessibilityIdentifier("parallel-" + entry.id)
                        }
                    } label: {
                        Label(track.title, systemImage: "globe")
                        Image(systemName: "chevron.down").font(.caption.bold())
                    }
                    .frame(minHeight: 44)
                    .accessibilityIdentifier("parallel-menu")
                    ScrollView {
                        VStack(alignment: .leading, spacing: 22) {
                            Text("迟到的信 · 开篇选段").font(.subheadline).foregroundStyle(.secondary)
                            ForEach(0..<2, id: \.self) { index in
                                let active = !comparing && (index == 1) == player.second
                                Button { endComparison(); player.jump(index == 1) } label: {
                                    Text(track.lines[index])
                                        .font(.system(.title2, design: .serif))
                                        .lineSpacing(7)
                                        .frame(maxWidth: .infinity, alignment: .leading)
                                        .padding(.vertical, 12).padding(.horizontal, 14)
                                        .background(pine.opacity(active ? 0.11 : 0),
                                                    in: RoundedRectangle(cornerRadius: 14))
                                        .environment(\.layoutDirection, track.id == "ar" ? .rightToLeft : .leftToRight)
                                }
                                .buttonStyle(.plain)
                                .accessibilityIdentifier("parallel-line-" + String(index))
                                .accessibilityAddTraits(active ? .isSelected : [])
                            }
                            Text(track.id.hasPrefix("zh") ? "Qwen3-TTS · 中文原文" : "Supertonic 3 · 外语改写")
                                .font(.caption).foregroundStyle(.secondary)
                        }
                        .padding(.horizontal, 4)
                    }
                    .id(track.id)
                    Button { compare(track) } label: {
                        Label(comparison.playing ? "停止系统试听" : "用系统声音读同一段", systemImage: "speaker.wave.2")
                            .font(.subheadline).frame(minHeight: 44)
                    }.accessibilityIdentifier("compare-system")
                    if comparing {
                        Text(comparison.notice == "本页已读完" || comparison.notice.isEmpty
                             ? comparison.systemVoiceName : comparison.notice)
                            .font(.caption).foregroundStyle(.secondary)
                            .accessibilityIdentifier("compare-tier")
                    }
                    transport
                } else if player.error.isEmpty { ProgressView() }
                if !player.error.isEmpty { Text(player.error).font(.callout) }
            }
            .frame(maxWidth: 620)
            .padding(.horizontal, 22)
            .padding(.bottom, 10)
            .background(Color(red: 0.98, green: 0.96, blue: 0.91).ignoresSafeArea())
            .tint(pine)
            .navigationTitle("多语共读")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .confirmationAction) {
                    Button("完成") { endComparison(); player.pause(); dismiss() }.accessibilityIdentifier("parallel-done")
                }
            }
        }
        .preferredColorScheme(.light)
        .task { comparison.prepare(); await player.load() }
        .onDisappear { endComparison(); player.pause() }
        .onChange(of: phase) { if phase == .background { endComparison(); player.pause() } }
        .onReceive(NotificationCenter.default.publisher(for: AVAudioSession.interruptionNotification)) { _ in
            endComparison()
            player.pause()
        }
    }

    private var transport: some View {
        VStack(spacing: 8) {
            ProgressView(value: player.fraction)
            Text(player.fraction == 1 ? "选段已读完" : (player.second ? "第 2 句 / 2" : "第 1 句 / 2"))
                .font(.caption).monospacedDigit()
                .accessibilityIdentifier("parallel-position")
            HStack(spacing: 32) {
                Button { endComparison(); player.jump(false) } label: {
                    Image(systemName: "backward.end.fill").frame(width: 44, height: 44)
                }.accessibilityLabel("回到开头").accessibilityIdentifier("parallel-first")
                Button { endComparison(); player.toggle() } label: {
                    Image(systemName: player.playing ? "pause.fill" : (player.fraction == 1 ? "arrow.counterclockwise" : "play.fill"))
                        .frame(width: 54, height: 54).foregroundStyle(.white).background(pine, in: Circle())
                }
                .accessibilityLabel(player.playing ? "暂停" : (player.fraction == 1 ? "重读选段" : "播放"))
                .accessibilityValue(String(Int(player.fraction * 100)) + "%")
                .accessibilityIdentifier("parallel-play")
                Button { endComparison(); player.jump(true) } label: {
                    Image(systemName: "forward.end.fill").frame(width: 44, height: 44)
                }.accessibilityLabel("跳到第二句").accessibilityIdentifier("parallel-second")
            }.font(.title3)
        }
    }
}
