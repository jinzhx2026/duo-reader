import SwiftUI
import AVFoundation

struct LampProfile: Equatable {
    var identifier = ""
    var speed = 0.94
    var pitch = 1.0
    var pause = 0.18
}

struct LampChoice: Identifiable {
    let voice: AVSpeechSynthesisVoice
    let id: String
    let label: String
    let mainland: Bool
    let rank: Int

    static func options(_ voices: [AVSpeechSynthesisVoice]) -> [LampChoice] {
        voices.compactMap { voice -> LampChoice? in
            let tag = voice.language.lowercased().replacingOccurrences(of: "_", with: "-")
            guard tag.hasPrefix("zh-") || tag.hasPrefix("yue-"),
                  !voice.voiceTraits.contains(.isNoveltyVoice),
                  !voice.voiceTraits.contains(.isPersonalVoice) else { return nil }
            let quality = voice.quality
            let grade = quality == .premium ? "优质" : quality == .enhanced ? "增强" : "标准"
            let language = Locale(identifier: "zh_CN").localizedString(forIdentifier: voice.language) ?? voice.language
            return LampChoice(voice: voice, id: voice.identifier, label: "\(voice.name) · \(language) · \(grade)",
                              mainland: tag == "zh-cn" || tag == "zh-hans-cn",
                              rank: quality == .premium ? 2 : quality == .enhanced ? 1 : 0)
        }.sorted {
            if $0.mainland != $1.mainland { return $0.mainland }
            if $0.rank != $1.rank { return $0.rank > $1.rank }
            return $0.id < $1.id
        }
    }
}

struct LampSettings: View {
    @ObservedObject var reader: LampVoice
    @Binding var profile: LampProfile
    @Environment(\.dismiss) private var dismiss
    @Environment(\.scenePhase) private var phase
    @StateObject private var sample: LampVoice

    init(reader: LampVoice, profile: Binding<LampProfile>) {
        self.reader = reader
        self._profile = profile
        self._sample = StateObject(wrappedValue: LampVoice(sharing: reader))
    }
    private let passage = ["天快亮了，潮水刚刚退去。", "你听，远处是不是有船靠岸了？"]

    var body: some View {
        NavigationStack {
            Form {
                Section("听一听") {
                    Text(passage.joined()).font(.body).lineSpacing(5)
                    Button(sample.playing ? "停止试听" : "试听这两句") {
                        if sample.playing { sample.stop() }
                        else { sample.move(to: 0); sample.toggle(passage, profile: profile) }
                    }.accessibilityIdentifier("lamp-preview")
                    if !sample.notice.isEmpty { Text(sample.notice).font(.caption) }
                    if !reader.ready {
                        Text(reader.slow ? "系统语音启动较慢，可先调整参数或返回阅读。" : "正在准备朗读…")
                            .font(.caption).accessibilityIdentifier("lamp-warming")
                    }
                }
                Section {
                    option("自动 · 优先高质量普通话", id: "")
                    if let choices = reader.choices {
                        if !profile.identifier.isEmpty && !choices.contains(where: { $0.id == profile.identifier }) {
                            Text("原音色不可用，暂用自动选择").font(.caption)
                        }
                        ForEach(choices) { item in
                            option(item.label, id: item.id).accessibilityIdentifier("lamp-voice-" + item.id)
                        }
                        if choices.isEmpty { Text("未找到其他中文音色，可使用系统默认语音。") }
                    } else {
                        Text(reader.slow ? "本机音色列表响应较慢，可先用自动模式或稍后再试。" : "正在查找本机中文音色…")
                    }
                } header: { Text("音色") } footer: {
                    Text("可在系统设置的辅助功能中下载更多中文语音，再重新打开听读。")
                }
                Section("朗读节奏") {
                    adjustment("语速", $profile.speed, 0.75...1.20, "×")
                    adjustment("音高", $profile.pitch, 0.88...1.12, "×")
                    adjustment("句间停顿", $profile.pause, 0...0.8, " 秒")
                    Button("恢复默认") { profile = LampProfile() }
                }
            }
            .navigationTitle("朗读声音")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .confirmationAction) {
                    Button("完成") { dismiss() }.accessibilityIdentifier("lamp-done")
                }
            }
        }
        .onChange(of: profile) { sample.stop() }
        .onChange(of: phase) { if phase == .background { sample.stop() } }
        .onDisappear { sample.stop() }
    }

    private func option(_ title: String, id: String) -> some View {
        Button { profile.identifier = id } label: {
            HStack {
                Text(title).foregroundStyle(.primary)
                Spacer()
                if profile.identifier == id { Image(systemName: "checkmark") }
            }
        }
        .accessibilityAddTraits(profile.identifier == id ? .isSelected : [])
    }

    private func adjustment(_ label: String, _ value: Binding<Double>,
                            _ range: ClosedRange<Double>, _ suffix: String) -> some View {
        VStack {
            HStack {
                Text(label)
                Spacer()
                Text(String(format: "%.2f", value.wrappedValue) + suffix).monospacedDigit()
            }
            Slider(value: value, in: range, step: 0.01).accessibilityLabel(label)
        }
    }
}
