import SwiftUI
import AVFoundation

// One utterance per sentence. Ignore callbacks from a stopped or skipped line.
@MainActor
private final class LampVoice: NSObject, ObservableObject, AVSpeechSynthesizerDelegate {
    @Published var index = 0
    @Published var playing = false
    @Published var highlight: NSRange?
    @Published var notice = ""
    private let synth = AVSpeechSynthesizer()
    private var active: AVSpeechUtterance?
    private var lines: [String] = []

    override init() {
        super.init()
        synth.delegate = self
    }

    func stop() {
        active = nil
        playing = false
        highlight = nil
        synth.stopSpeaking(at: .immediate)
    }

    func move(to next: Int) {
        let resume = playing
        stop()
        notice = ""
        index = next
        if resume { speak() }
    }

    func toggle(_ sentences: [String]) {
        lines = sentences
        if playing {
            if !synth.pauseSpeaking(at: .immediate) { stop() }
            playing = false
        } else if active != nil && synth.continueSpeaking() {
            playing = true
        } else {
            stop()
            speak()
        }
    }

    private func speak() {
        guard lines.indices.contains(index) else { return }
        guard let voice = AVSpeechSynthesisVoice(language: "zh-CN") else {
            notice = "未找到中文语音，可用上一句、下一句阅读"
            return
        }
        let item = AVSpeechUtterance(string: lines[index])
        item.voice = voice
        item.rate = AVSpeechUtteranceDefaultSpeechRate * 0.92
        active = item
        notice = ""
        playing = true
        synth.speak(item)
    }

    nonisolated func speechSynthesizer(_ synthesizer: AVSpeechSynthesizer,
                                       willSpeakRangeOfSpeechString range: NSRange,
                                       utterance: AVSpeechUtterance) {
        let id = ObjectIdentifier(utterance)
        Task { @MainActor [weak self] in
            guard let self, let current = self.active, ObjectIdentifier(current) == id else { return }
            self.highlight = range
        }
    }

    nonisolated func speechSynthesizer(_ synthesizer: AVSpeechSynthesizer,
                                       didFinish utterance: AVSpeechUtterance) {
        let id = ObjectIdentifier(utterance)
        Task { @MainActor [weak self] in
            guard let self, let current = self.active, ObjectIdentifier(current) == id else { return }
            self.active = nil
            self.highlight = nil
            guard self.playing else { return }
            if self.index + 1 < self.lines.count {
                self.index += 1
                self.speak()
            } else {
                self.playing = false
                self.notice = "本页已读完"
            }
        }
    }
}

struct ReadingLamp: View {
    let text: LampText
    let page: Int
    let viewport: BookViewport
    let insets: EdgeInsets
    let close: () -> Void
    @StateObject private var voice = LampVoice()
    @State private var heard = false
    @Environment(\.accessibilityReduceMotion) private var reduced
    @Environment(\.scenePhase) private var phase
    private let gold = Color(red: 1, green: 0.81, blue: 0.49)

    var body: some View {
        let layout = viewport.layout
        ZStack {
            RadialGradient(colors: [Color(red: 0.14, green: 0.24, blue: 0.25),
                                    Color(red: 0.035, green: 0.073, blue: 0.11)],
                           center: .top, startRadius: 0, endRadius: max(320, layout.size.height))
            if layout.spread {
                let stack = layout.stacked ? AnyLayout(VStackLayout(spacing: 0)) : AnyLayout(HStackLayout(spacing: 0))
                stack {
                    pane(first: true, sentence: layout.stacked)
                    pane(first: false, sentence: !layout.stacked)
                }
            } else {
                VStack(spacing: 6) {
                    heading
                    verse
                    controls
                }
                .padding(.vertical, 10)
                .padding(.horizontal, 22)
                .padding(insets)
            }
        }
        .frame(width: layout.size.width, height: layout.size.height)
        .foregroundStyle(.white)
        .onChange(of: phase) {
            if phase == .background { voice.stop() }
        }
        .onDisappear { voice.stop() }
        .onChange(of: voice.highlight) {
            if voice.highlight != nil { heard = true }
        }
    }

    private func pane(first: Bool, sentence: Bool) -> some View {
        let layout = viewport.layout
        let size = layout.leafSize(second: !first)
        return VStack(spacing: 14) {
            if sentence { verse }
            else {
                heading
                Spacer()
                Image(systemName: "lamp.desk.fill").font(.largeTitle).foregroundStyle(gold)
                Text(text.title).font(.title2.weight(.medium))
                Spacer()
                controls
            }
        }
        .padding(20)
        .padding(layout.stacked ? .vertical : .horizontal, layout.foldInset)
        .padding(insets)
        .frame(width: size.width, height: size.height)
    }

    private var heading: some View {
        HStack {
            Label("灯下听读", systemImage: "waveform").foregroundStyle(gold)
            Text("第 " + String(page) + " 页").foregroundStyle(.secondary)
            Spacer()
            Button(action: close) {
                Image(systemName: "xmark").frame(width: 44, height: 44)
            }.accessibilityLabel("回到书页").accessibilityIdentifier("lamp-close")
        }
        .font(.subheadline)
    }

    private var verse: some View {
        let line = text.lines[voice.index]
        var ink = AttributedString(line)
        if let range = voice.highlight, let span = Range(range, in: line),
           let words = Range(span, in: ink) {
            ink[words].foregroundColor = gold
            ink[words].underlineStyle = .single
        }
        return ScrollView {
            Text(ink)
                .font(.system(size: viewport.layout.size.width > 560 ? 33 : 28, weight: .medium, design: .serif))
                .lineSpacing(10).multilineTextAlignment(.center)
                .frame(maxWidth: .infinity)
                .accessibilityIdentifier("lamp-line")
        }
        .defaultScrollAnchor(.center, for: .alignment)
        .id(voice.index)
        .transition(reduced ? .identity : .opacity)
        .animation(reduced ? nil : .easeInOut(duration: 0.25), value: voice.index)
    }

    private var controls: some View {
        VStack(spacing: 6) {
            Text(voice.notice.isEmpty ? "第 " + String(voice.index + 1) + " 句 / " + String(text.lines.count) : voice.notice)
                .font(.caption).monospacedDigit().foregroundStyle(gold)
                .accessibilityIdentifier("lamp-position")
                .accessibilityValue("第 " + String(page) + " 页，第 " + String(voice.index + 1) + " 句" +
                                    (heard ? "，已跟读" : ""))
            HStack(spacing: 26) {
                Button { voice.move(to: voice.index - 1) } label: {
                    Image(systemName: "backward.end.fill").frame(width: 44, height: 44)
                }.disabled(voice.index == 0).accessibilityLabel("上一句")
                Button { voice.toggle(text.lines) } label: {
                    Image(systemName: voice.playing ? "pause.fill" : "play.fill")
                        .frame(width: 56, height: 56).background(gold, in: Circle()).foregroundStyle(.black)
                }.accessibilityLabel(voice.playing ? "暂停" : "朗读").accessibilityIdentifier("lamp-play")
                Button { voice.move(to: voice.index + 1) } label: {
                    Image(systemName: "forward.end.fill").frame(width: 44, height: 44)
                }.disabled(voice.index + 1 >= text.lines.count).accessibilityLabel("下一句")
                    .accessibilityIdentifier("lamp-next")
            }
            .font(.title3).buttonStyle(.plain)
        }
    }
}
