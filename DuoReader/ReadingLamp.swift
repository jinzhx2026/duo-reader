import SwiftUI
import AVFoundation
import NaturalLanguage
import UniformTypeIdentifiers

// A slow system voice lookup must never block page navigation. The serial
// queue owns AVSpeechSynthesizer. An invalidated request cannot start late.
private final class LampRequest: @unchecked Sendable {
    private let lock = NSLock()
    private var cancelled = false
    private var submitted = false
    var didSubmit: Bool { lock.withLock { submitted } }
    func willSubmit() -> Bool {
        lock.withLock {
            guard !cancelled else { return false }
            submitted = true
            return true
        }
    }
    var valid: Bool { lock.withLock { !cancelled } }
    func cancel() { lock.withLock { cancelled = true } }
}

// Terminal callbacks can arrive out of order after an explicit stop or
// a replacement utterance. Consume only the currently admitted identity.
enum LampSpeechTerminal {
    static func take<U: AnyObject>(_ utterance: U, current: inout U?,
                                   reply: inout ((NSRange?, String?) -> Void)?) -> ((NSRange?, String?) -> Void)? {
        guard current === utterance else { return nil }
        current = nil
        let action = reply
        reply = nil
        return action
    }
}

private final class LampSpeaker: NSObject, AVSpeechSynthesizerDelegate, @unchecked Sendable {
    private let queue = DispatchQueue(label: "com.jin.duoreader.voice", qos: .userInitiated)
    private var synth: AVSpeechSynthesizer?
    private var current: AVSpeechUtterance?
    private var reply: ((NSRange?, String?) -> Void)?

    func stop() {
        queue.async { [self] in
            current = nil
            reply = nil
            synth?.stopSpeaking(at: .immediate)
        }
    }

    private let catalogLock = NSLock()
    private var choices: [LampChoice] = []
    private var installed: [AVSpeechSynthesisVoice] = []

    private static func code(_ value: String) -> String {
        value.lowercased().replacingOccurrences(of: "_", with: "-")
    }

    private static func grade(_ voice: AVSpeechSynthesisVoice) -> Int {
        voice.quality == .premium ? 2 : voice.quality == .enhanced ? 1 : 0
    }

    // Keep accents when a region is specified. Rank only within that locale.
    private func preferredVoice(_ tag: String) -> AVSpeechSynthesisVoice? {
        let key = Self.code(tag)
        let base = key.split(separator: "-").first
        let catalog = catalogLock.withLock { installed }
        let candidates = catalog.filter { Self.code($0.language).split(separator: "-").first == base }
        let exact = candidates.filter { Self.code($0.language) == key }
        let pool = exact.isEmpty && !key.contains("-") ? candidates : exact
        let best = pool.max { Self.grade($0) < Self.grade($1) }
        if let best { return best }
        if let system = AVSpeechSynthesisVoice(language: tag),
           Self.code(system.language).split(separator: "-").first == base,
           !system.voiceTraits.contains(.isNoveltyVoice), !system.voiceTraits.contains(.isPersonalVoice) {
            return system
        }
        return candidates.first
    }
    func prepare(loaded: @escaping ([LampChoice]) -> Void, ready: @escaping () -> Void) {
        queue.async { [self] in
            if synth == nil { synth = AVSpeechSynthesizer() }
            ready()
        }
        // Voice services can cold-start independently. Do not queue discovery
        // behind a slow synthesizer, or queue playback behind full enumeration.
        DispatchQueue.global(qos: .userInitiated).async { [self] in
            // Resolve the same Mandarin voice used by the system default path
            // before asking providers to enumerate every language.
            if let voice = AVSpeechSynthesisVoice(language: "zh-CN") {
                let first = LampChoice.options([voice])
                if !first.isEmpty {
                    catalogLock.withLock { choices = first; installed = [voice] }
                    loaded(first)
                }
            }
            let publicVoices = AVSpeechSynthesisVoice.speechVoices().filter {
                !$0.voiceTraits.contains(.isNoveltyVoice) && !$0.voiceTraits.contains(.isPersonalVoice)
            }
            let all = LampChoice.options(publicVoices)
            let list = catalogLock.withLock {
                if !publicVoices.isEmpty { installed = publicVoices }
                if !all.isEmpty { choices = all }
                return choices
            }
            loaded(list)
        }
    }

    func read(_ line: String, context: String, languageHint: String?, forcedLanguage: String?, profile: LampProfile, request: LampRequest,
              selectedVoice: @escaping (String) -> Void,
              update: @escaping (NSRange?, String?) -> Void) {
        queue.async { [self] in
            guard request.valid else { return }
            let speaker = synth ?? AVSpeechSynthesizer()
            synth = speaker
            speaker.delegate = self
            guard request.valid else { return }
            let list = catalogLock.withLock { choices }
            let selected = list.first { $0.id == profile.identifier }
            let saved = selected?.voice ?? (profile.identifier.isEmpty ? nil : AVSpeechSynthesisVoice(identifier: profile.identifier))
            let detector = NLLanguageRecognizer()
            detector.processString(context)
            let best = detector.languageHypotheses(withMaximum: 1).first
            let detected = best.flatMap { $0.value >= 0.55 ? $0.key.rawValue : nil }
            let languageMatch = detected?.split(separator: "-").first == languageHint?.split(separator: "-").first
            let useHint = context.count < 12 || detected == nil || languageMatch
            let tag = Self.code(forcedLanguage ?? (useHint ? languageHint : nil) ?? detected ?? "zh-CN")
            let chinese = tag == "zh" || tag.hasPrefix("zh-")
            let language = tag == "zh-hant" ? "zh-TW" :
                (tag == "zh" || tag == "zh-hans" ? "zh-CN" : tag)
            let manual = chinese && forcedLanguage == nil ? saved : nil
            guard let voice = manual ?? preferredVoice(language) else {
                update(nil, "未找到匹配的系统语音，仍可逐句阅读")
                return
            }
            let item = profile.utterance(line, voice: voice)
            guard request.willSubmit() else { return }
            let tier = ["标准", "增强", "优质"][Self.grade(voice)]
            selectedVoice("\(voice.name) · \(voice.language) · \(tier)")
            current = item
            reply = update
            speaker.speak(item)
        }
    }

    func speechSynthesizer(_ synthesizer: AVSpeechSynthesizer,
                           willSpeakRangeOfSpeechString range: NSRange, utterance: AVSpeechUtterance) {
        queue.async { [weak self] in
            guard let self, self.current === utterance else { return }
            self.reply?(range, nil)
        }
    }

    private func complete(_ utterance: AVSpeechUtterance, error: String?) {
        queue.async { [weak self] in
            guard let self,
                  let action = LampSpeechTerminal.take(utterance, current: &self.current, reply: &self.reply)
            else { return }
            action(nil, error)
        }
    }

    func speechSynthesizer(_ synthesizer: AVSpeechSynthesizer, didFinish utterance: AVSpeechUtterance) {
        complete(utterance, error: nil)
    }

    func speechSynthesizer(_ synthesizer: AVSpeechSynthesizer, didCancel utterance: AVSpeechUtterance) {
        complete(utterance, error: "语音已中断，点击播放继续")
    }
}

@MainActor
final class LampVoice: ObservableObject {
    @Published var index = 0
    @Published var playing = false
    @Published var highlight: NSRange?
    // Keep the last spoken range on pause. The synthesizer resumes at its
    // start, while both lights and the progress ring rest at its end.
    @Published private(set) var spokenRange: NSRange?
    @Published var notice = ""
    private let studio = StudioPlayer()
    @Published private(set) var clipProgress: Double?
    @Published private(set) var pageCompletions = 0
    private let speaker: LampSpeaker

    // The first import consumes this instance. Never share its progress or text
    // with another sheet or window.
    private static var waiting: LampVoice?
    static func warmImport() {
        guard waiting == nil else { return }
        let voice = LampVoice()
        waiting = voice
        voice.prepare()
        DispatchQueue.global(qos: .utility).async {
            let detector = NLLanguageRecognizer()
            detector.processString("The river flows past the city.")
            _ = detector.dominantLanguage
        }
    }
    static func takeImportVoice() -> LampVoice {
        defer { waiting = nil }
        return waiting ?? LampVoice()
    }

    init() { speaker = LampSpeaker() }
    init(sharing voice: LampVoice) { speaker = voice.speaker }
    private var active: LampRequest?
    private var lines: [String] = []
    private var imported = false
    private var languageHint: String?
    private var forcedLanguage: String?
    @Published private(set) var systemVoiceName = ""
    private var offset = 0
    private var profile = LampProfile()
    @Published var choices: [LampChoice]?

    @Published var slow = false
    @Published var ready = false
    private var started = false

    func prepare() {
        guard !started else { return }
        started = true
        speaker.prepare(loaded: { [weak self] list in
            DispatchQueue.main.async {
                guard let self else { return }
                self.choices = list
                if self.ready && !list.isEmpty && !self.playing && self.notice == "音色尚未就绪，请稍后重新播放" {
                    self.notice = "音色已就绪，点击播放"
                }
            }
        }, ready: { [weak self] in
            DispatchQueue.main.async {
                guard let self else { return }
                self.ready = true
                if self.choices?.isEmpty == false && !self.playing && self.notice == "音色尚未就绪，请稍后重新播放" {
                    self.notice = "音色已就绪，点击播放"
                }
            }
        })
        DispatchQueue.main.asyncAfter(deadline: .now() + 10) { [weak self] in
            self?.slow = true
        }
    }

    private var volumeObservation: NSKeyValueObservation?
    private var mediaActive = false

    private func releaseMedia() {
        volumeObservation?.invalidate()
        volumeObservation = nil
        guard mediaActive else { return }
        mediaActive = false
        try? AVAudioSession.sharedInstance().setActive(false, options: .notifyOthersOnDeactivation)
    }

    // Only an explicit play request can arm this observer. Never modify the
    // user's media level or take over a physical volume button.
    private func readyForMedia() -> Bool {
        let session = AVAudioSession.sharedInstance()
        if !mediaActive {
            do {
                try session.setCategory(.playback, mode: .spokenAudio)
                try session.setActive(true)
                mediaActive = true
            } catch {
                playing = false
                notice = "暂时无法使用媒体声音，请稍后重试"
                return false
            }
        }
        guard session.outputVolume == 0 else { return true }
        playing = true
        notice = "媒体音量为零，调高后开始朗读"
        volumeObservation = session.observe(\.outputVolume, options: [.initial, .new]) { [weak self] _, _ in
            Task { @MainActor [weak self] in
                guard let self, self.playing, self.volumeObservation != nil,
                      AVAudioSession.sharedInstance().outputVolume > 0 else { return }
                self.volumeObservation?.invalidate()
                self.volumeObservation = nil
                self.speak()
            }
        }
        return false
    }

    func stop() {
        notice = ""
        active?.cancel()
        active = nil
        playing = false
        highlight = nil
        studio.stop(reset: false)
        speaker.stop()
        releaseMedia()
    }

    func move(to next: Int) {
        let resume = playing
        stop()
        studio.stop(reset: true)
        clipProgress = nil
        notice = ""
        offset = 0
        spokenRange = nil
        index = next
        if resume { speak() }
    }

    func toggle(_ sentences: [String], profile selected: LampProfile, imported: Bool = false, language: String? = nil, force: String? = nil) {
        forcedLanguage = force
        if !playing { systemVoiceName = "" }
        self.imported = imported
        languageHint = language
        var profile = selected
        if StudioEdition.isStudio(profile.identifier) && !StudioEdition.covers(sentences) {
            profile.identifier = ""
            prepare()
        }
        if self.profile.identifier != profile.identifier || sentences != lines {
            studio.stop(reset: true)
            clipProgress = nil
            offset = 0
            spokenRange = nil
        }
        self.profile = profile
        lines = sentences
        if playing {
            stop()
            notice = ""
        } else {
            if notice == "本页已读完" { index = 0; offset = 0; spokenRange = nil; clipProgress = nil }
            speak()
        }
    }

    private func speak() {
        guard lines.indices.contains(index), readyForMedia() else { return }
        let request = LampRequest()
        let start = offset
        let line = (lines[index] as NSString).substring(from: start)
        active = request
        notice = started && choices == nil ? "正在加载系统音色" : "正在准备系统语音"
        playing = true
        let reply: (NSRange?, String?) -> Void = { [weak self] range, error in
            DispatchQueue.main.async {
                guard let self, self.active === request else { return }
                if let range {
                    guard range.length > 0, range.location >= 0,
                          range.location <= line.utf16.count,
                          range.length <= line.utf16.count - range.location else { return }
                    let absolute = NSRange(location: start + range.location, length: range.length)
                    guard Range(absolute, in: self.lines[self.index]) != nil else { return }
                    self.notice = ""
                    self.offset = absolute.location
                    self.spokenRange = absolute
                    self.highlight = absolute
                } else if let error {
                    self.stop()
                    self.notice = error
                } else {
                    self.highlight = nil
                    self.clipProgress = nil
                    self.active = nil
                    self.offset = 0
                    if self.index + 1 < self.lines.count {
                        self.spokenRange = nil
                        self.index += 1
                        let pause = LampRequest()
                        self.active = pause
                        let punctuation = line.last(where: { !"”’」』\"".contains($0) })
                        let factor: Double
                        switch punctuation {
                        case "；", ";", "，", ",": factor = 0.48
                        case "？", "?", "！", "!": factor = 1.32
                        case "…", "—": factor = 1.65
                        default: factor = 1
                        }
                        DispatchQueue.main.asyncAfter(deadline: .now() + self.profile.pause * factor) { [weak self] in
                            guard let self, self.active === pause else { return }
                            self.speak()
                        }
                    } else {
                        self.playing = false
                        self.releaseMedia()
                        self.notice = "本页已读完"
                        self.pageCompletions += 1
                    }
                }
            }
        }
        if profile.identifier == StudioEdition.harborID {
            notice = "准备整页叙述"
            let source = lines
            Task { [weak self] in
                do {
                    let page = try await StudioEdition.Archive.shared.page(matching: source)
                    guard let self, self.active === request, request.willSubmit() else { return }
                    let startAt = self.clipProgress == nil ? page.starts[self.index] : nil
                    try self.studio.start(page.audio, speed: self.profile.speed, startFraction: startAt,
                        progress: { [weak self] fraction in
                            guard let self, self.active === request else { return }
                            let (lineIndex, amount) = page.position(at: fraction)
                            if self.highlight == nil || self.index != lineIndex {
                                self.index = lineIndex
                                self.spokenRange = NSRange(location: 0, length: source[lineIndex].utf16.count)
                                self.highlight = self.spokenRange
                                self.notice = ""
                            }
                            self.clipProgress = amount
                        }, completion: { [weak self] ok in
                            guard let self, self.active === request else { return }
                            if ok { self.index = source.count - 1 }
                            reply(nil, ok ? nil : "整页录音播放失败")
                        })
                } catch {
                    reply(nil, "未找到对应的整页录音，请切换常规朗读")
                }
            }
        } else if StudioEdition.isStudio(profile.identifier) {
            notice = "准备离线朗读"
            let id = profile.identifier
            Task { [weak self] in
                do {
                    let data = try await StudioEdition.Archive.shared.clip(line, voice: id)
                    guard let self, self.active === request, request.willSubmit() else { return }
                    try self.studio.start(data, speed: self.profile.speed, progress: { [weak self] value in
                        guard let self, self.active === request else { return }
                        self.clipProgress = value
                        if self.highlight == nil {
                            // The recording provides sentence timing only.
                            self.spokenRange = NSRange(location: 0, length: line.utf16.count)
                            self.highlight = self.spokenRange
                            self.notice = ""
                        }
                    }, completion: { ok in reply(nil, ok ? nil : "录音播放失败，请切换音色") })
                } catch {
                    reply(nil, "本句暂无离线录音，请切换系统音色")
                }
            }
        } else {
            let context = imported ? lines[index] : lines.joined(separator: "\n")
            speaker.read(line, context: context, languageHint: languageHint, forcedLanguage: forcedLanguage,
                         profile: profile, request: request, selectedVoice: { [weak self] label in
                DispatchQueue.main.async {
                    guard let self, self.active === request else { return }
                    self.systemVoiceName = label
                }
            }, update: reply)
        }
        DispatchQueue.main.asyncAfter(deadline: .now() + 10) { [weak self] in
            guard let self, self.active === request, self.highlight == nil else { return }
            self.notice = request.didSubmit ? "语音启动较慢，可点暂停取消" : "音色准备较慢，可点暂停取消"
        }
        DispatchQueue.main.asyncAfter(deadline: .now() + 40) { [weak self] in
            guard let self, self.active === request, self.highlight == nil else { return }
            self.stop()
            if request.didSubmit { self.notice = "语音暂不可用，仍可逐句阅读" }
            else if self.ready && self.choices?.isEmpty == false { self.notice = "音色已就绪，点击播放" }
            else { self.notice = "音色尚未就绪，请稍后重新播放" }
        }
    }
}

// Find the narrowest measure that preserves the original line count.
// Let Text handle CJK punctuation and composed glyphs. Never insert newlines
// into the speech string, so AVSpeechSynthesizer ranges stay valid.
private struct BalancedVerse: Layout {
    func sizeThatFits(proposal: ProposedViewSize, subviews: Subviews, cache: inout ()) -> CGSize {
        guard let text = subviews.first else { return .zero }
        let natural = text.sizeThatFits(proposal)
        guard let width = proposal.width, width.isFinite, width > 0,
              natural.height > 50, natural.height < 260 else { return natural }
        var low = width * 0.5
        var high = width
        for _ in 0..<6 {
            let mid = (low + high) / 2
            let size = text.sizeThatFits(ProposedViewSize(width: mid, height: nil))
            if size.height <= natural.height + 0.5 { high = mid } else { low = mid }
        }
        return CGSize(width: min(width, high + 2), height: natural.height)
    }

    func placeSubviews(in bounds: CGRect, proposal: ProposedViewSize,
                       subviews: Subviews, cache: inout ()) {
        subviews.first?.place(at: CGPoint(x: bounds.midX, y: bounds.minY), anchor: .top,
                              proposal: ProposedViewSize(width: bounds.width, height: nil))
    }
}

struct ReadingLamp: View {
    let section: LibrarySection
    let text: LampText
    let page: Int
    let viewport: BookViewport
    let insets: EdgeInsets
    let pages: [String]
    var bookTitle = ""
    var importedHeading: String? = nil
    var startOnEntry = false
    var localImport = false
    @State private var requestedStart = false
    let turn: (Int, LampText) -> Void
    let close: () -> Void
    @State private var continuous = false
    @State private var choosingEdition = false
    @State private var installing = false
    @State private var installed = FileManager.default.fileExists(atPath: StudioEdition.harborURL.path)
    private var usingEdition: Bool { harbor && installed && narrated }
    private func installEdition(_ url: URL) {
        voice.stop()
        voice.move(to: voice.index)
        installing = true
        voice.notice = "正在核对整本录音"
        Task {
            defer { installing = false }
            do {
                try await StudioEdition.Archive.shared.install(url)
                installed = true
                narrated = true
                voice.notice = "整页叙述已就绪"
            } catch {
                voice.notice = "导入失败，请选择匹配本书的录音包"
            }
        }
    }
    @State private var transfer: (backward: Bool, resume: Bool)?
    @AppStorage("lamp.harborB") private var narrated = false
    private var harbor: Bool { pages == LibraryText.harbor.pages }
    private var playbackProfile: LampProfile {
        var value = preferences.profile.wrappedValue
        if usingEdition { value.identifier = StudioEdition.harborID }
        return value
    }
    @StateObject private var voice = LampVoice()
    @State private var settings = false
    @State private var parallel = false
    private var preferences = LampPreferences()
    @AppStorage("desk.lights") private var lights = true
    @State private var heard = false
    @Environment(\.accessibilityReduceMotion) private var deviceReduced
    @AppStorage("desk.quiet") private var quietDesk = false
    private var reduced: Bool { deviceReduced || quietDesk }
    @Environment(\.scenePhase) private var phase
    private let gold = Color(red: 1, green: 0.81, blue: 0.49)

    // The hinge can close before the inner window is replaced. Retain the
    // two leaves only while that exact window is still on screen.
    @State private var innerLayout: ReaderLayout?
    private var lampLayout: ReaderLayout {
        #if targetEnvironment(simulator)
        if ProcessInfo.processInfo.arguments.contains("-lampBaseline") { return viewport.layout }
        #endif
        if viewport.hinge.status == .closed, let innerLayout,
           innerLayout.size == viewport.layout.size { return innerLayout }
        return viewport.layout
    }

    var body: some View {
        let layout = lampLayout
        ZStack {
            RadialGradient(colors: [Color(red: 0.14, green: 0.24, blue: 0.25),
                                    Color(red: 0.035, green: 0.073, blue: 0.11)],
                           center: .top, startRadius: 0, endRadius: max(320, layout.size.height))
            if layout.spread {
                // Anchor each leaf independently. Never let the previous
                // single-screen layout negotiate the width of the controls.
                let first = layout.leafSize(second: false)
                let last = layout.leafSize(second: true)
                ZStack(alignment: .topLeading) {
                    pane(first: true, sentence: layout.stacked)
                        .position(x: first.width / 2, y: first.height / 2)
                    pane(first: false, sentence: !layout.stacked)
                        .position(x: layout.size.width - last.width / 2,
                                  y: layout.size.height - last.height / 2)
                }
                .frame(width: layout.size.width, height: layout.size.height)
                .transition(.identity)
            } else {
                let wide = layout.size.width > layout.size.height
                let travel = CGFloat(voice.index) / CGFloat(max(1, text.lines.count - 1))
                LampAisle(advance: reduced ? 0 : travel)
                    .animation(reduced ? nil : .easeInOut(duration: 0.65), value: travel)
                if lights && voice.spokenRange != nil && !reduced {
                    LampReadingLights(progress: progress)
                        .animation(voice.playing ? .linear(duration: 0.16) : nil, value: progress)
                }
                let centered = !wide && layout.size.width >= 390
                VStack(spacing: 6) {
                    heading
                        .padding(.leading, centered ? insets.leading : 0)
                        .padding(.trailing, centered ? insets.trailing : 0)
                    if !wide && layout.size.height <= 490 {
                        Text(bookTitle + " · " + chapterLabel).font(.caption).lineLimit(1)
                    }
                    if wide {
                        HStack(spacing: 14) {
                            exhibit.frame(width: min(145, layout.size.width * 0.2))
                            verse
                        }
                    } else {
                        if layout.size.height > 490 {
                            exhibit.frame(height: min(162, layout.size.height * 0.24))
                        }
                        verse.padding(.horizontal, layout.size.width * 0.075)
                    }
                    controls
                }
                .padding(.vertical, 10)
                .padding(.horizontal, 22)
                .padding(.top, insets.top)
                .padding(.bottom, insets.bottom)
                .padding(.leading, centered ? 0 : insets.leading)
                .padding(.trailing, centered ? 0 : insets.trailing)
            }
        }
        .frame(width: layout.size.width, height: layout.size.height)
        .foregroundStyle(.white)
        #if targetEnvironment(simulator)
        .overlay(alignment: .topTrailing) {
            if ProcessInfo.processInfo.arguments.contains("-duoVideoClock") {
                LampVideoClock()
                    .padding(.top, 8).padding(.trailing, 24)
                    .allowsHitTesting(false).accessibilityHidden(true)
            }
        }
        .overlay {
            // Static references live outside both conditional pane branches.
            if ProcessInfo.processInfo.arguments.contains("-lampTrace") {
                GeometryReader { box in
                    ForEach(0..<2, id: \.self) { side in
                        Rectangle().fill(Color.red).frame(width: 18, height: 8)
                            .position(x: box.size.width * (side == 0 ? 0.25 : 0.75), y: 30)
                    }
                }
                .allowsHitTesting(false).accessibilityHidden(true)
            }
        }
        .onChange(of: viewport, initial: true) { traceLamp() }
        .onChange(of: phase) { traceLamp() }
        #endif
        .onChange(of: viewport, initial: true) {
            let current = viewport.layout
            if viewport.hinge.status == .closed && innerLayout?.size == current.size { return }
            innerLayout = current.spread && viewport.source == "api" ? current : nil
        }
        .onAppear {
            if !StudioEdition.isStudio(playbackProfile.identifier) { voice.prepare() }
            guard startOnEntry, !requestedStart, !text.lines.isEmpty, phase != .background else { return }
            requestedStart = true
            voice.toggle(text.lines, profile: playbackProfile, imported: localImport)
        }
        .disabled(installing)
        .fileImporter(isPresented: $choosingEdition, allowedContentTypes: [.propertyList, .data]) { result in
            switch result {
            case .success(let url): installEdition(url)
            case .failure: voice.notice = "无法读取录音包"
            }
        }
        .onChange(of: voice.pageCompletions) {
            guard continuous, voice.notice == "本页已读完", !settings, !parallel,
                  phase != .background else { return }
            changePage(1, resume: true)
        }
        .onChange(of: page) {
            guard let pending = transfer else { return }
            transfer = nil
            heard = false
            if pending.backward { voice.move(to: text.lines.count - 1) }
            if pending.resume && !settings && !parallel && phase != .background {
                voice.toggle(text.lines, profile: playbackProfile, imported: localImport)
            }
        }
        .sheet(isPresented: $parallel) { ParallelReading() }
        .sheet(isPresented: $settings) {
            ReaderServiceDesk(start: .voice, voice: voice, returnToBook: { stopForExit(); close() })
        }
        .onChange(of: phase) {
            if phase == .background { stopForExit() }
        }
        .onDisappear { stopForExit() }
        .onReceive(NotificationCenter.default.publisher(for: AVAudioSession.routeChangeNotification)) { event in
            if event.userInfo?[AVAudioSessionRouteChangeReasonKey] as? UInt == AVAudioSession.RouteChangeReason.oldDeviceUnavailable.rawValue {
                transfer?.resume = false
                voice.stop()
            }
        }
        .onReceive(NotificationCenter.default.publisher(for: AVAudioSession.interruptionNotification)) { event in
            if event.userInfo?[AVAudioSessionInterruptionTypeKey] as? UInt == AVAudioSession.InterruptionType.began.rawValue {
                // A pending page change must not restart speech after this stop.
                transfer?.resume = false
                voice.stop()
            }
        }
        .onChange(of: voice.highlight) {
            if voice.highlight != nil { heard = true }
        }
    }

    #if targetEnvironment(simulator)
    private func traceLamp() {
        guard ProcessInfo.processInfo.arguments.contains("-lampTrace") else { return }
        let path = FileManager.default.temporaryDirectory.appendingPathComponent("lamp-trace.tsv")
        let row = [String(Date().timeIntervalSince1970),
                   UserDefaults.standard.string(forKey: "lampCase") ?? "unknown",
                   viewport.hinge.status.rawValue, String(describing: phase),
                   String(describing: viewport.layout.size), String(viewport.layout.spread),
                   String(lampLayout.spread), String(describing: insets)].joined(separator: "\t") + "\n"
        if !FileManager.default.fileExists(atPath: path.path) {
            FileManager.default.createFile(atPath: path.path, contents: nil)
        }
        guard let file = try? FileHandle(forWritingTo: path) else { return }
        defer { try? file.close() }
        _ = try? file.seekToEnd()
        try? file.write(contentsOf: Data(row.utf8))
    }
    #endif

    private func pane(first: Bool, sentence: Bool) -> some View {
        let layout = lampLayout
        let size = layout.leafSize(second: !first)
        return VStack(spacing: 14) {
            if sentence { verse }
            else {
                heading
                Spacer()
                orbit.frame(maxHeight: 154)
                Text("第 \(page) / \(pages.count) \(localImport ? "段" : "页")  ·  \(voice.index + 1) / \(text.lines.count) 句")
                    .font(.caption.monospacedDigit()).foregroundStyle(gold)
                Text(bookTitle).font(.headline).lineLimit(1).accessibilityIdentifier("listening-book")
                Text(chapterLabel).font(.title2.weight(.medium)).lineLimit(2)
                Spacer()
                controls
            }
        }
        .padding(20)
        .padding(layout.stacked ? .vertical : .horizontal, layout.foldInset)
        .padding(.top, layout.stacked && !first ? 0 : min(insets.top, size.height / 4))
        .padding(.bottom, layout.stacked && first ? 0 : min(insets.bottom, size.height / 4))
        .padding(.leading, !layout.stacked && !first ? 0 : min(insets.leading, size.width / 4))
        .padding(.trailing, !layout.stacked && first ? 0 : min(insets.trailing, size.width / 4))
        .frame(width: size.width, height: size.height)
        #if targetEnvironment(simulator)
        .overlay(alignment: .top) {
            if ProcessInfo.processInfo.arguments.contains("-lampTrace") {
                Rectangle().fill(first ? Color.green : Color.blue)
                    .frame(width: 18, height: 12).padding(.top, 10)
                    .allowsHitTesting(false).accessibilityHidden(true)
            }
        }
        #endif
    }

    private var chapterLabel: String {
        if let importedHeading { return importedHeading }
        if !text.title.isEmpty { return text.title }
        return localImport ? "第 \(page) 段" : "第 \(page) 页"
    }

    private var orbit: some View {
        ZStack {
            ForEach(0..<3, id: \.self) { i in
                Circle()
                    .trim(from: 0, to: 0.79)
                    .stroke(i == 1 ? gold : Color.cyan.opacity(0.68), style: StrokeStyle(lineWidth: 1.3, lineCap: .round))
                    .rotationEffect(.degrees(Double(i * 95) + (reduced ? 0 : Double(progress)*360)))
                    .rotation3DEffect(.degrees(64), axis: (x: 1, y: 0, z: 0))
                    .rotationEffect(.degrees(Double(i * 48 - 48)))
            }
            LampExhibit(section: section).equatable().scaleEffect(0.66)
        }
        .animation(reduced ? nil : .easeOut(duration: 0.36), value: progress)
        .accessibilityHidden(true)
    }

    private var exhibit: some View {
        VStack(spacing: 4) {
            orbit
                .background {
                    RadialGradient(colors: [gold.opacity(voice.highlight == nil ? 0.08 : 0.24), .clear],
                                   center: .center, startRadius: 2, endRadius: 66)
                        .animation(reduced ? nil : .easeOut(duration: 0.35), value: voice.highlight != nil)
                }
                .frame(maxHeight: 120)
            Text(bookTitle).font(.subheadline.bold()).lineLimit(1).minimumScaleFactor(0.72)
            Text(chapterLabel)
                .font(.caption.weight(.medium))
                .tracking(1.6)
                .lineLimit(1)
                .foregroundStyle(Color(red: 0.66, green: 0.88, blue: 1))
                .accessibilityIdentifier("lamp-exhibit")
        }
    }

    private var progress: CGFloat {
        let length = max(1, text.lines[voice.index].utf16.count)
        if let fraction = voice.clipProgress {
            return (CGFloat(voice.index) + CGFloat(fraction)) / CGFloat(text.lines.count)
        }
        let end = voice.spokenRange.map { NSMaxRange($0) } ?? 0
        if voice.notice == "本页已读完" { return 1 }
        return (CGFloat(voice.index) + CGFloat(min(length, end)) / CGFloat(length)) / CGFloat(text.lines.count)
    }

    private func adjacent(_ step: Int) -> (Int, LampText)? {
        LampText.neighbor(in: pages, from: page - 1, step: step)
    }

    private func changePage(_ step: Int, resume: Bool) {
        guard transfer == nil, let (target, next) = adjacent(step) else { return }
        // Zero is valid in both pages while SwiftUI updates the parent record.
        voice.stop()
        voice.move(to: 0)
        transfer = (step < 0, resume)
        turn(target, next)
    }

    private func stopForExit() {
        // Keep the requested destination, but revoke its pending playback.
        transfer?.resume = false
        voice.stop()
    }

    private var heading: some View {
        HStack {
            Menu {
                Button(continuous ? "读完本页停止" : "连续读到书末") {
                    continuous.toggle()
                }.accessibilityIdentifier("lamp-continuous")
                if harbor {
                    Button(installed ? "更换整页录音包" : "导入整页录音包") {
                        voice.stop()
                        #if targetEnvironment(simulator)
                        if ProcessInfo.processInfo.arguments.contains("-lampFixture"),
                           let url = Bundle.main.url(forResource: "LampFixture", withExtension: "plist") {
                            installEdition(url)
                            return
                        }
                        #endif
                        choosingEdition = true
                    }.accessibilityIdentifier("lamp-import")
                }
                if harbor && installed {
                    Button(narrated ? "切回常规朗读" : "整页叙述 · 中文 B") {
                        let resume = voice.playing
                        voice.stop()
                        voice.move(to: voice.index)
                        narrated.toggle()
                        if resume { voice.toggle(text.lines, profile: playbackProfile, imported: localImport) }
                    }.accessibilityIdentifier("lamp-harbor")
                }
            } label: {
                Label((usingEdition ? "B · " : "") + (continuous ? "连读" : "单页"),
                      systemImage: "chevron.down.circle").foregroundStyle(gold)
            }
            .frame(minHeight: 44)
            .accessibilityIdentifier("lamp-mode")
            Text("第 " + String(page) + " 页").foregroundStyle(.secondary)
            Spacer()
            if text.title == "迟到的信" {
                Button { voice.stop(); parallel = true } label: {
                    Image(systemName: "globe").frame(width: 44, height: 44)
                }.accessibilityLabel("多语共读").accessibilityIdentifier("harbor-parallel")
            }
            Button { voice.stop(); settings = true } label: {
                Image(systemName: "slider.horizontal.3").frame(width: 44, height: 44)
            }.accessibilityLabel("朗读声音").accessibilityIdentifier("lamp-settings")
            Button(action: { stopForExit(); close() }) {
                Image(systemName: "xmark").frame(width: 44, height: 44)
            }.accessibilityLabel("回到书页").accessibilityIdentifier("lamp-close")
        }
        .font(.subheadline)
    }

    private var verse: some View {
        let line = text.lines[voice.index]
        var ink = AttributedString(line)
        if let range = voice.highlight ?? voice.spokenRange, let span = Range(range, in: line),
           let words = Range(span, in: ink) {
            ink[words].foregroundColor = voice.highlight == nil ? gold.opacity(0.85) : gold
            if voice.clipProgress == nil { ink[words].underlineStyle = .single }
        }
        return ScrollView {
            BalancedVerse {
                Text(ink)
                    .font(.system(size: viewport.layout.size.width > 560 ? 33 : 28, weight: .medium, design: .serif))
                    .lineSpacing(10).multilineTextAlignment(.center)
                    .shadow(color: .black.opacity(0.95), radius: 5, y: 2)
                    .accessibilityIdentifier("lamp-line")
            }
            .frame(maxWidth: .infinity)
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
                Button {
                    if voice.index > 0 { voice.move(to: voice.index - 1) }
                    else { changePage(-1, resume: voice.playing) }
                } label: {
                    Image(systemName: "backward.end.fill").frame(width: 44, height: 44)
                }.disabled(voice.index == 0 && adjacent(-1) == nil).accessibilityLabel("上一句")
                Button { voice.toggle(text.lines, profile: playbackProfile, imported: localImport) } label: {
                    Image(systemName: voice.playing ? "pause.fill" : (voice.notice == "本页已读完" ? "arrow.counterclockwise" : "play.fill"))
                        .frame(width: 48, height: 48).background(gold, in: Circle()).foregroundStyle(.black)
                        .frame(width: 56, height: 56)
                        .overlay {
                            Circle().stroke(.white.opacity(0.2), lineWidth: 1)
                            Circle().trim(from: 0, to: progress)
                                .stroke(gold, style: StrokeStyle(lineWidth: 2, lineCap: .round))
                                .rotationEffect(.degrees(-90))
                                .animation(reduced ? nil : .linear(duration: 0.14), value: progress)
                        }
                }.accessibilityLabel(voice.playing ? "暂停" : (voice.notice == "本页已读完" ? "重读本页" : "朗读")).accessibilityIdentifier("lamp-play")
                    .accessibilityValue("本页 " + String(voice.notice == "本页已读完" ? 100 : min(99, Int(progress * 100))) + "%")
                Button {
                    if voice.index + 1 < text.lines.count { voice.move(to: voice.index + 1) }
                    else { changePage(1, resume: voice.playing) }
                } label: {
                    Image(systemName: "forward.end.fill").frame(width: 44, height: 44)
                }.disabled(voice.index + 1 >= text.lines.count && adjacent(1) == nil).accessibilityLabel("下一句")
                    .accessibilityIdentifier("lamp-next")
            }
            .font(.title3).buttonStyle(.plain)
        }
    }
}

#if targetEnvironment(simulator)
// Shared clock for two independent recordings. Timestamp is the render request,
// not a guarantee of display latency. Keep the timer isolated from lamp state.
private struct LampVideoClock: View {
    var body: some View {
        TimelineView(.periodic(from: .now, by: 0.1)) { _ in
            let tick = Int(Date().timeIntervalSince1970 * 10) & 65535
            HStack(spacing: 0) {
                Color(red: 1, green: 0, blue: 1).frame(width: 8)
                ForEach(0..<16, id: \.self) { i in
                    Rectangle().fill((tick & (1 << (15 - i))) == 0 ? Color.black : Color.white)
                        .frame(width: 5)
                }
                Color.cyan.frame(width: 8)
                Text(String(tick)).font(.system(size: 9, design: .monospaced))
                    .foregroundStyle(.white).frame(width: 32)
            }
            .frame(width: 128, height: 12)
            .background(Color.black)
        }
    }
}
#endif
