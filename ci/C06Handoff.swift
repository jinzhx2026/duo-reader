import Foundation
import Dispatch

// Main actor, no actual timers. Enqueued callbacks survive observer invalidation.
@MainActor enum Clock {
    static var jobs: [() -> Void] = []
    static var timers: [() -> Void] = []
    static func enqueue(_ f: @escaping () -> Void) { jobs.append(f) }
    static func async(_ f: @escaping () -> Void) { enqueue(f) }
    static func asyncAfter(deadline: DispatchTime, execute f: @escaping () -> Void) { timers.append(f) }
    static func drain() { while !jobs.isEmpty { jobs.removeFirst()() } }
}
final class NSKeyValueObservation {
    var valid = true
    func invalidate() { valid = false }
}
@MainActor final class AVAudioSession {
    enum Setting { case playback, spokenAudio, notifyOthersOnDeactivation, initial, new }
    static let session = AVAudioSession()
    static func sharedInstance() -> AVAudioSession { session }
    private(set) var outputVolume: Float = 0
    var active = false
    private var notify: (() -> Void)?
    func setCategory(_ category: Setting, mode: Setting) throws {}
    func setActive(_ value: Bool, options: Setting? = nil) throws { active = value }
    func observe(_ key: KeyPath<AVAudioSession, Float>, options: [Setting],
                 changeHandler: @escaping (AVAudioSession, Int) -> Void) -> NSKeyValueObservation {
        let token = NSKeyValueObservation()
        notify = { [weak self] in
            if let self, token.valid { changeHandler(self, 0) }
        }
        if options.contains(.initial) { notify?() }
        return token
    }
    func level(_ value: Float) { outputVolume = value; notify?() }
}
struct LampProfile { var identifier = ""; var pause = 0.3 }
struct LampChoice {}
enum StudioEdition {
    static func isStudio(_ id: String) -> Bool { false }
    static func covers(_ lines: [String]) -> Bool { false }
}
struct StudioPlayer { func stop(reset: Bool) {} }
@MainActor private final class LampSpeaker {
    static var replies: [(NSRange?, String?) -> Void] = []
    static var reads: [String] = []
    static var sent: [String] = []
    static var pending: [() -> Void] = []
    static func flush() { while !pending.isEmpty { pending.removeFirst()() } }
    func stop() {} // intentionally keep any work already enqueued
    func read(_ line: String, context: String, languageHint: String?, forcedLanguage: String?,
              profile: LampProfile, request: LampRequest, selectedVoice: @escaping (String) -> Void,
              update: @escaping (NSRange?, String?) -> Void) {
        precondition(context.hasSuffix(line))
        Self.replies.append(update)
        Self.reads.append(line)
        Self.pending.append {
            /*GATE*/
            Self.sent.append(line)
        }
    }
}

/*VOICE*/


struct Viewport {
    let hinge: ReaderHinge
    let layout: ReaderLayout
    let source: String
    init(_ posture: ReaderHinge.Status, _ angle: Double?, _ size: CGSize) {
        let hinge = ReaderHinge(posture, degrees: angle)
        let received = true
        /*SOURCE*/
        self.hinge = hinge
        self.source = source
        layout = ReaderLayout(size: size, posture: hinge.status)
    }
}

@MainActor final class RetainedLamp {
    let voice = LampVoice()
    let page = 3
    let text = LampText("渡船靠岸。潮退后，灯塔亮起。远处传来钟声。")
    let importedHeading: String? = nil
    let localImport = true
    let startOnEntry = true
    let playbackProfile = LampProfile()
    enum Phase { case active, background }
    let phase = Phase.active
    var requestedStart = false
    var innerLayout: ReaderLayout?
    var viewport = Viewport(.partial, 90, CGSize(width: 960, height: 760))
    var lampLayout: ReaderLayout { /*LAYOUT*/ }
    var chapterLabel: String { /*LABEL*/ }
    func appear() { /*APPEAR*/ }
    func changed() { /*VIEWPORT*/ }
    func tap() {
        voice.toggle(text.lines, profile: playbackProfile, imported: localImport)
    }
}

@main @MainActor struct HandoffProbe {
    static func main() {
        AVAudioSession.session.level(0.5)
        let lamp = RetainedLamp()
        lamp.changed()
        lamp.appear()
        LampSpeaker.flush()
        precondition(lamp.lampLayout.spread && lamp.voice.playing)
        lamp.voice.move(to: 1)
        LampSpeaker.flush()
        let expected = ["渡船靠岸。", "潮退后，灯塔亮起。"]
        precondition(LampSpeaker.sent == expected)
        let old = LampSpeaker.replies[1]
        let range = NSRange(location: 4, length: 2)
        old(range, nil)
        Clock.drain()
        let inner = lamp.viewport.layout.size
        let outer = CGSize(width: 390, height: 810)
        func checkPosition() {
            precondition(lamp.page == 3 && lamp.chapterLabel == "第 3 段")
            precondition(lamp.voice.index == 1 && lamp.text.lines[lamp.voice.index] == expected[1])
            precondition(lamp.voice.spokenRange == range && lamp.voice.pageCompletions == 0)
        }
        func deliver(_ status: ReaderHinge.Status, _ angle: Double?, _ size: CGSize,
                     spread: Bool, playing: Bool) {
            lamp.viewport = Viewport(status, angle, size)
            lamp.changed()
            lamp.appear() // deliberately repeat the lifecycle callback on the same owner
            Clock.drain()
            LampSpeaker.flush()
            precondition(lamp.lampLayout.size == size && lamp.lampLayout.spread == spread)
            precondition(lamp.voice.playing == playing)
            precondition(LampSpeaker.reads == expected && LampSpeaker.sent == expected)
            checkPosition()
        }
        deliver(.open, 180, inner, spread: true, playing: true)
        deliver(.closed, 0, inner, spread: true, playing: true)
        deliver(.closed, 0, outer, spread: false, playing: true)
        precondition(lamp.innerLayout == nil)
        print("C06 retained listener: synthetic partial/open/closed/resize, no duplicate PASS")
        lamp.tap()
        old(NSRange(location: 1, length: 1), nil)
        old(nil, nil)
        Clock.drain()
        deliver(.unknown, .nan, outer, spread: false, playing: false)
        precondition(lamp.viewport.hinge.degrees == nil)
        deliver(.unavailable, nil, outer, spread: false, playing: false)
        deliver(.partial, 90, inner, spread: true, playing: false)
        deliver(.open, 180, inner, spread: true, playing: false)
        precondition(lamp.voice.highlight == nil)
        print("C06 paused: late range/end ignored, synthetic unknown/nil/reopen retained anchor PASS")
        lamp.tap()
        LampSpeaker.flush()
        precondition(lamp.voice.playing && LampSpeaker.sent == expected + ["灯塔亮起。"])
        old(nil, nil)
        Clock.drain()
        checkPosition()
        precondition(lamp.voice.playing && LampSpeaker.reads.count == 3)
        lamp.voice.stop()
        print("C06 explicit resume: same sentence at last spoken range once PASS")
    }
}
