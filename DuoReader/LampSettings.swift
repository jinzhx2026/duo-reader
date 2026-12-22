import SwiftUI
import AVFoundation

struct LampProfile: Equatable {
    var identifier = ""
    var speed = 0.94
    var pitch = 1.0
    var pause = 0.18

    func utterance(_ line: String, voice: AVSpeechSynthesisVoice) -> AVSpeechUtterance {
        let item = AVSpeechUtterance(string: line)
        item.voice = voice
        item.rate = AVSpeechUtteranceDefaultSpeechRate * Float(speed)
        let rising = line.contains("？") || line.contains("?")
        let reflective = line.hasSuffix("…") || line.hasSuffix("……")
        let contour = rising ? 1.025 : (reflective ? 0.975 : 1.0)
        item.pitchMultiplier = Float(min(2.0, max(0.5, pitch * contour)))
        return item
    }
}

enum LampTempo: String, CaseIterable {
    case calm, natural, brisk

    var title: String {
        switch self {
        case .calm: return "舒缓"
        case .natural: return "常速"
        case .brisk: return "明快"
        }
    }

    func applying(to profile: LampProfile) -> LampProfile {
        switch self {
        case .calm: return LampProfile(identifier: profile.identifier, speed: 0.84, pitch: 0.97, pause: 0.38)
        case .natural: return LampProfile(identifier: profile.identifier)
        case .brisk: return LampProfile(identifier: profile.identifier, speed: 1.06, pitch: 1.03, pause: 0.10)
        }
    }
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
    let importLifetime: ImportLifetime
    @ObservedObject var reader: LampVoice
    @Binding var profile: LampProfile
    @Environment(\.scenePhase) private var phase
    @StateObject private var sample: LampVoice
    @StateObject private var fileReader = LampVoice.takeImportVoice()
    @State private var parallel = false

    init(reader: LampVoice, profile: Binding<LampProfile>, importLifetime: ImportLifetime) {
        self.importLifetime = importLifetime
        self.reader = reader
        self._profile = profile
        self._sample = StateObject(wrappedValue: LampVoice(sharing: reader))
    }
    #if targetEnvironment(simulator)
    @State private var proofStatus = ""
    #endif
    private let passage = ["天快亮了，潮水刚刚退去。", "你听，远处是不是有船靠岸了？"]

    var body: some View {
        Form {
                Section("听一听") {
                    ImportListening(profile: profile, voice: fileReader, importLifetime: importLifetime) {
                        sample.stop()
                        if reader.playing { reader.stop() }
                    }
                    Text(passage.joined()).font(.body).lineSpacing(5)
                    Button(sample.playing ? "停止试听" : "试听这两句") {
                        if sample.playing { sample.stop() }
                        else { sample.move(to: 0); sample.toggle(passage, profile: profile) }
                    }.accessibilityIdentifier("lamp-preview")
                    tempos
                    Button {
                        sample.stop()
                        if reader.playing { reader.stop() }
                        parallel = true
                    } label: {
                        Label("多语共读 · 迟到的信", systemImage: "globe")
                    }.accessibilityIdentifier("parallel-open")
                    #if targetEnvironment(simulator)
                    if !proofStatus.isEmpty {
                        Text(proofStatus).font(.caption).accessibilityIdentifier("lamp-proof")
                    }
                    #endif
                    if !sample.notice.isEmpty { Text(sample.notice).font(.caption) }
                    if !fileReader.ready && !StudioEdition.isStudio(profile.identifier) {
                        Text(fileReader.slow ? "系统语音启动较慢，可先调整参数或返回阅读。" : "正在准备朗读…")
                            .font(.caption).accessibilityIdentifier("lamp-warming")
                    }
                }
                Section {
                    ForEach(StudioEdition.voices.indices, id: \.self) { index in
                        let key = StudioEdition.voices[index]
                        option(StudioEdition.names[index] + " · " + key, id: key)
                            .accessibilityIdentifier("studio-" + key)
                    }
                } header: { Text("内置书 · 离线朗读") } footer: {
                    Text("Kokoro 合成录音，按句点亮。语速和句间停顿可调，音高沿用录音。未收录的书页按正文语言匹配系统语音。")
                }
                Section {
                    option("系统自动 · 根据正文语言选择", id: "")
                    if let choices = fileReader.choices {
                        if !profile.identifier.isEmpty && !StudioEdition.isStudio(profile.identifier) && !choices.contains(where: { $0.id == profile.identifier }) {
                            Text("原音色不可用，暂用自动选择").font(.caption)
                        }
                        ForEach(choices) { item in
                            option(item.label, id: item.id).accessibilityIdentifier("lamp-voice-" + item.id)
                        }
                        if choices.isEmpty { Text("未找到其他中文音色，可使用系统默认语音。") }
                    } else {
                        Text(fileReader.slow ? "本机音色列表响应较慢，可先用自动模式或稍后再试。" : "正在查找本机中文音色…")
                    }
                } header: { Text("系统音色") } footer: {
                    Text("可在系统设置的辅助功能中下载更多中文语音，再重新打开听读。")
                }
                Section("朗读节奏") {
                    adjustment("语速", $profile.speed, 0.75...1.20, "×")
                    if !StudioEdition.isStudio(profile.identifier) { adjustment("音高", $profile.pitch, 0.88...1.12, "×") }
                    adjustment("句间停顿", $profile.pause, 0...0.8, " 秒")
                    Button("恢复默认音色与节奏") { profile = LampProfile(identifier: "zf_001") }
                }
        }
        .scrollContentBackground(.hidden)
        .sheet(isPresented: $parallel) { ParallelReading() }
        .onAppear { fileReader.prepare() }
        .onChange(of: profile) { sample.stop() }
        #if targetEnvironment(simulator)
        .onChange(of: profile.identifier) {
            guard ProcessInfo.processInfo.arguments.contains("-voiceProof"),
                  proofStatus.isEmpty,
                  let choice = fileReader.choices?.first(where: { $0.id == profile.identifier }) else { return }
            proofStatus = "正在生成样本"
            LampProof(voice: choice.voice, profile: profile, lines: passage) { result in
                DispatchQueue.main.async { proofStatus = result }
            }.start()
        }
        #endif
        .onChange(of: phase) { if phase == .background { sample.stop() } }
        .onDisappear { sample.stop() }
    }

    private var tempos: some View {
        HStack(spacing: 6) {
            ForEach(LampTempo.allCases, id: \.self) { tempo in
                let next = tempo.applying(to: profile)
                Button { profile = next } label: {
                    Text(tempo.title).frame(maxWidth: .infinity, minHeight: 40)
                        .background(Capsule().fill(Color.accentColor.opacity(profile == next ? 0.18 : 0.04)))
                }
                .buttonStyle(.borderless)
                .accessibilityIdentifier("lamp-tempo-" + tempo.rawValue)
                .accessibilityAddTraits(profile == next ? .isSelected : [])
            }
        }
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


#if targetEnvironment(simulator)
// CI only. Use the installed voice and the same utterance builder as playback.
// Only the two fixed preview sentences can be exported, never book content.
private final class LampProof: @unchecked Sendable {
    private let voice: AVSpeechSynthesisVoice
    private let profile: LampProfile
    private let lines: [String]
    private let done: (String) -> Void
    private let queue = DispatchQueue(label: "com.jin.duoreader.samples")
    private let folder = FileManager.default.temporaryDirectory.appendingPathComponent("lamp-proof")
    private var synth: AVSpeechSynthesizer?
    private var count = 0

    init(voice: AVSpeechSynthesisVoice, profile: LampProfile, lines: [String], done: @escaping (String) -> Void) {
        self.voice = voice
        self.profile = profile
        self.lines = lines
        self.done = done
    }

    func start() {
        queue.async { [self] in
            do {
                try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
                let settings: [[String: Any]] = LampTempo.allCases.map { tempo in
                    let chosen = tempo.applying(to: profile)
                    return ["id": tempo.rawValue, "name": tempo.title, "voice": voice.identifier,
                            "speed": chosen.speed, "pitch": chosen.pitch, "pause": chosen.pause, "lines": lines]
                }
                try JSONSerialization.data(withJSONObject: settings).write(to: folder.appendingPathComponent("profiles.json"))
                synth = AVSpeechSynthesizer()
                render()
            } catch { done("写入样本失败") }
        }
    }

    private func render() {
        guard count < LampTempo.allCases.count * lines.count else {
            synth = nil
            done("样本已生成")
            return
        }
        let tempo = LampTempo.allCases[count / lines.count]
        let part = count % lines.count
        let item = tempo.applying(to: profile).utterance(lines[part], voice: voice)
        let url = folder.appendingPathComponent(tempo.rawValue + "-" + String(part) + ".caf")
        let sink = SampleSink(url: url)
        synth?.write(item) { [self] buffer in
            guard let result = sink.consume(buffer) else { return }
            queue.async { [self] in
                guard result else { synth = nil; done("合成样本失败"); return }
                count += 1
                render()
            }
        }
    }
}

private final class SampleSink: @unchecked Sendable {
    private let url: URL
    private var file: AVAudioFile?
    private var ended = false
    private let lock = NSLock()
    init(url: URL) { self.url = url }

    func consume(_ buffer: AVAudioBuffer) -> Bool? {
        lock.lock()
        defer { lock.unlock() }
        guard !ended, let pcm = buffer as? AVAudioPCMBuffer else { return nil }
        if pcm.frameLength <= 1 {
            ended = true
            let success = (file?.length ?? 0) > 0
            file = nil
            return success
        }
        do {
            if file == nil {
                file = try AVAudioFile(forWriting: url, settings: pcm.format.settings,
                                       commonFormat: pcm.format.commonFormat, interleaved: pcm.format.isInterleaved)
            }
            try file?.write(from: pcm)
            return nil
        } catch {
            ended = true
            file = nil
            return false
        }
    }
}
#endif

// A single set of keys also preserves voice profiles saved before the desk.
struct LampPreferences: DynamicProperty {
    @AppStorage("lamp.voice") private var identifier = "zf_001"
    @AppStorage("lamp.speed") private var speed = 0.94
    @AppStorage("lamp.pitch") private var pitch = 1.0
    @AppStorage("lamp.pause") private var pause = 0.18
    var profile: Binding<LampProfile> {
        Binding(get: {
            LampProfile(identifier: identifier, speed: speed, pitch: pitch, pause: pause)
        }, set: {
            identifier = $0.identifier
            speed = $0.speed
            pitch = $0.pitch
            pause = $0.pause
        })
    }
}

struct ReaderServiceDesk: View {
    enum Drawer: String, CaseIterable { case page = "阅读", voice = "听读", hall = "书馆" }
    @Environment(\.dismiss) private var dismiss
    @Environment(\.verticalSizeClass) private var height
    @State private var drawer: Drawer
    @State private var importLifetime = ImportLifetime()
    @StateObject private var reader: LampVoice
    private var preferences = LampPreferences()
    private let initial: Drawer
    var returnToBook: (() -> Void)? = nil
    private let currentMode: Binding<Bool>?
    private let existingPoints: Int?
    @AppStorage("desk.points") private var points = 20
    @AppStorage("desk.flowPoints") private var flowPoints = 0
    @AppStorage("desk.stock") private var stock = PaperTone.white
    @AppStorage("desk.dim") private var dim = 0.0
    @AppStorage("desk.autoTour") private var tour = true
    @AppStorage("desk.localInsights") private var localInsights = true
    @AppStorage("desk.lights") private var lights = true
    @AppStorage("desk.quiet") private var quiet = false
    @AppStorage("desk.flowDefault") private var newFlow = false
    private let pine = Color(red: 0.065, green: 0.225, blue: 0.205)
    private let brass = Color(red: 0.94, green: 0.79, blue: 0.51)
    private let vellum = Color(red: 0.973, green: 0.95, blue: 0.878)

    init(start: Drawer, voice: LampVoice? = nil, returnToBook: (() -> Void)? = nil, currentMode: Binding<Bool>? = nil, existingPoints: Int? = nil) {
        self.existingPoints = existingPoints
        initial = start
        self.returnToBook = returnToBook
        self.currentMode = currentMode
        _drawer = State(initialValue: start)
        _reader = StateObject(wrappedValue: voice ?? LampVoice())
    }

    var body: some View {
        VStack(spacing: 0) {
            masthead
            if let returnToBook {
                Button("结束听书，返回阅读") { importLifetime.ended = true; dismiss(); returnToBook() }
                    .foregroundStyle(.white).frame(minHeight: 44)
                    .accessibilityIdentifier("listen-return")
            }
            HStack(spacing: 6) {
                ForEach(initial == .hall ? Drawer.allCases : [initial], id: \.self) { section in
                    Button { drawer = section } label: {
                        Text(section.rawValue).font(.headline).tracking(2)
                            .frame(maxWidth: .infinity, minHeight: 44)
                            .foregroundStyle(drawer == section ? pine : brass)
                            .background(drawer == section ? vellum : pine.opacity(0.8),
                                        in: UnevenRoundedRectangle(topLeadingRadius: 10, topTrailingRadius: 10))
                    }
                    .accessibilityIdentifier("desk-" + section.rawValue)
                    .accessibilityAddTraits(drawer == section ? .isSelected : [])
                }
            }
            .padding(.horizontal, 18)
            Group {
                switch drawer {
                case .page: pageSettings
                case .voice: LampSettings(reader: reader, profile: preferences.profile, importLifetime: importLifetime)
                case .hall: hallSettings
                }
            }
            .tint(pine)
            .background(vellum)
        }
        .background(LinearGradient(colors: [pine, Color(red: 0.025, green: 0.10, blue: 0.105)],
                                   startPoint: .topLeading, endPoint: .bottomTrailing).ignoresSafeArea())
        .environment(\.colorScheme, .light)
        .preferredColorScheme(.light)
        .presentationDragIndicator(.visible)
        #if targetEnvironment(simulator)
        .overlay(alignment: .top) {
            if ProcessInfo.processInfo.arguments.contains("-deskClock") {
                // Only the instrumented replay requests fresh frames while the form is idle.
                TimelineView(.periodic(from: .now, by: 0.1)) { _ in
                    Text(String(Int(Date().timeIntervalSince1970 * 10) % 100000))
                        .font(.system(size: 10, design: .monospaced)).foregroundStyle(.white)
                        .padding(.horizontal, 3).background(Color.black)
                }
                .padding(.top, 9).allowsHitTesting(false).accessibilityHidden(true)
            }
        }
        #endif
    }

    private var masthead: some View {
        HStack(spacing: 12) {
            if height != .compact {
                Image(systemName: "building.columns.fill").font(.title2)
                    .foregroundStyle(brass).frame(width: 46, height: 46)
                    .overlay(Circle().stroke(brass, lineWidth: 1))
                    .overlay(Circle().inset(by: 4).stroke(brass.opacity(0.55), lineWidth: 0.6))
                    .accessibilityHidden(true)
            }
            VStack(alignment: .leading, spacing: 3) {
                if height != .compact {
                    Text("知树图书馆  ·  读者证").font(.caption2).tracking(2).foregroundStyle(brass)
                }
                Text(initial == .hall ? "读者服务台" : (initial == .voice ? "听书设置" : "阅读设置")).font(.system(.title2, design: .serif, weight: .semibold))
                    .foregroundStyle(vellum).accessibilityIdentifier("desk-title")
            }
            Spacer(minLength: 2)
            Button("完成") { importLifetime.ended = true; dismiss() }
                .font(.headline).foregroundStyle(brass)
                .padding(.horizontal, 14).frame(minHeight: 44)
                .overlay(Capsule().stroke(brass.opacity(0.65), lineWidth: 1))
                .accessibilityIdentifier(initial == .voice ? "lamp-done" : "appearance-done")
        }
        .padding(.horizontal, 20)
        .padding(.top, height == .compact ? 6 : 22)
        .padding(.bottom, height == .compact ? 4 : 16)
    }

    private var pageSettings: some View {
        Form {
            Section {
                VStack(alignment: .leading, spacing: 8) {
                    Text("试读页   /   纸上山河").font(.caption).tracking(2).foregroundStyle(pine)
                    Divider()
                    Text("父亲用铅笔圈出我们的起点。")
                        .font(.system(size: CGFloat(points), design: .serif)).lineSpacing(4)
                }
                .frame(maxWidth: .infinity, alignment: .leading)
                .padding(16).background(stock.color)
                .overlay(Color.black.opacity(dim))
                .overlay(RoundedRectangle(cornerRadius: 4).stroke(.brown.opacity(0.3)))
                .shadow(color: .brown.opacity(0.12), radius: 3, y: 3)
                .listRowInsets(EdgeInsets()).listRowBackground(Color.clear)
            }
            Section("纸张与灯光") {
                HStack(spacing: 4) {
                    Label("字号", systemImage: "textformat.size")
                    Spacer()
                    Button { points = max(16, points - 2) } label: {
                        Image(systemName: "minus.circle").frame(width: 44, height: 44)
                    }.disabled(points <= 16).accessibilityLabel("缩小字号").accessibilityIdentifier("desk-smaller")
                    Text("\(points) 磅").monospacedDigit()
                    Button { points = min(24, points + 2) } label: {
                        Image(systemName: "plus.circle").frame(width: 44, height: 44)
                    }.disabled(points >= 24).accessibilityLabel("放大字号")
                        .accessibilityValue(String(points)).accessibilityIdentifier("desk-font")
                }.buttonStyle(.borderless)
                HStack {
                    Text("纸色")
                    Spacer()
                    ForEach(PaperTone.allCases, id: \.self) { tone in
                        Button { stock = tone } label: {
                            Text(tone.rawValue).font(.subheadline)
                                .padding(.horizontal, 8).frame(minHeight: 40)
                                .background(tone.color, in: RoundedRectangle(cornerRadius: 5))
                                .overlay(RoundedRectangle(cornerRadius: 5).stroke(stock == tone ? pine : .brown.opacity(0.3), lineWidth: stock == tone ? 2 : 1))
                        }
                        .buttonStyle(.borderless)
                        .accessibilityAddTraits(stock == tone ? .isSelected : [])
                        .accessibilityIdentifier("desk-stock-" + tone.rawValue)
                    }
                }
                VStack {
                    HStack { Label("纸面亮度", systemImage: "sun.max"); Spacer(); Text("\(Int(((1-dim)*100).rounded()))%") }
                    Slider(value: Binding(get: { 1 - dim }, set: { dim = 1 - $0 }), in: 0.64...1, step: 0.01)
                        .accessibilityLabel("亮度")
                }
            }
            Section("排版") {
                if let currentMode { deskSwitch("本书连续排版", currentMode, "desk-current-flow") }
                deskSwitch("新书默认连续排版", $newFlow, "desk-default-flow")
                Stepper("连续排版字号  \(flowPoints == 0 ? (existingPoints ?? points) : flowPoints) 磅",
                        value: Binding(get: { flowPoints == 0 ? (existingPoints ?? points) : flowPoints },
                                       set: { flowPoints = $0 }), in: 16...28, step: 2)
            }
            Button("恢复阅读默认值") { points = 20; stock = .white; dim = 0; newFlow = false; flowPoints = 20 }
        }
        .scrollContentBackground(.hidden)
    }

    private func deskSwitch(_ title: String, _ value: Binding<Bool>, _ id: String) -> some View {
        Button {
            value.wrappedValue.toggle()
        } label: {
            HStack {
                Text(title).foregroundStyle(.primary).multilineTextAlignment(.leading)
                Spacer()
                Capsule()
                    .fill(value.wrappedValue ? pine : Color.gray.opacity(0.45))
                    .frame(width: 52, height: 30)
                    .overlay(alignment: value.wrappedValue ? .trailing : .leading) {
                        Circle().fill(value.wrappedValue ? brass : Color.white)
                            .frame(width: 24, height: 24)
                            .overlay(Image(systemName: value.wrappedValue ? "checkmark" : "minus")
                                .font(.caption.bold()).foregroundStyle(pine))
                            .padding(3)
                    }
            }
            .frame(minHeight: 44).contentShape(Rectangle())
        }
        .buttonStyle(.plain)
        .accessibilityLabel(Text(title))
        .accessibilityValue(Text(value.wrappedValue ? "开启" : "关闭"))
        .accessibilityAddTraits(value.wrappedValue ? .isSelected : [])
        .accessibilityIdentifier(id)
    }

    private var hallSettings: some View {
        Form {
            Section {
                deskSwitch("入馆自动环游", $tour, "desk-tour")
                deskSwitch("减弱馆内动效", $quiet, "desk-quiet")
            } header: { Text("五维图书馆") } footer: {
                Text("关闭自动环游后仍可手动浏览。系统开启减弱动态效果时，始终尊重系统选择。")
            }
            Section {
                deskSwitch("允许设备端归纳", $localInsights, "desk-insights")
            } header: { Text("星图 · 对照摘记") } footer: {
                Text("在星图对照两处原文时，可手动请求 Apple 智能归纳。关闭后仍保留原文对照。")
            }
            Section {
                deskSwitch("书架跟读灯", $lights, "desk-lights")
            } header: { Text("灯下听读") } footer: {
                Text("灯光随朗读位置沿书架移动。关闭后仍保留文字高亮与进度环。")
            }
        }
        .scrollContentBackground(.hidden)
    }
}
