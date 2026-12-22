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
    static var reads: [String] = []
    static var sent: [String] = []
    static var pending: [() -> Void] = []
    static func flush() { while !pending.isEmpty { pending.removeFirst()() } }
    func stop() {} // intentionally keep any work already enqueued
    func read(_ line: String, context: String, languageHint: String?, forcedLanguage: String?,
              profile: LampProfile, request: LampRequest, selectedVoice: @escaping (String) -> Void,
              update: @escaping (NSRange?, String?) -> Void) {
        precondition(context == line)
        Self.reads.append(line)
        Self.pending.append {
            /*GATE*/
            Self.sent.append(line)
        }
    }
}

/*VOICE*/

@main @MainActor struct Probe {
    static func main() {
        let session = AVAudioSession.session
        let lines = ["清晨，第一艘船靠岸。", "第二艘船随后抵达。"]
        @MainActor func start() -> LampVoice {
            session.level(0)
            Clock.drain()
            Clock.timers.removeAll()
            LampSpeaker.reads = []
            LampSpeaker.sent = []
            let v = LampVoice()
            v.toggle(lines, profile: LampProfile(), imported: true)
            precondition(v.playing && session.active && v.index == 0 && v.spokenRange == nil)
            precondition(v.notice.contains("音量为零") && Clock.timers.isEmpty && LampSpeaker.reads.isEmpty)
            return v
        }
        @MainActor func lift() {
            session.level(0.25)
            session.level(0.5)
            Clock.drain()
            session.level(0.75)
            Clock.drain()
            LampSpeaker.flush()
            precondition(session.outputVolume == 0.75)
        }
        let first = start()
        Clock.drain()
        precondition(LampSpeaker.reads.isEmpty)
        lift()
        precondition(LampSpeaker.reads == [lines[0]] && LampSpeaker.sent == [lines[0]])
        first.stop()
        print("C02 PASS zero -> nonzero + duplicate notifications: first sentence once")

        let paused = start()
        session.level(0.25)
        paused.toggle(lines, profile: LampProfile(), imported: true)
        lift()
        precondition(!paused.playing && !session.active && LampSpeaker.reads.isEmpty)
        let gone = start()
        gone.stop()
        lift()
        precondition(!gone.playing && !session.active && LampSpeaker.reads.isEmpty)
        print("C02 PASS paused with queued callback and disappeared")

        let moved = start()
        moved.move(to: 1)
        lift()
        precondition(LampSpeaker.reads == [lines[1]] && LampSpeaker.sent == [lines[1]])
        moved.stop()
        print("C02 PASS rearmed with old callback queued: current only")

        let expired = start()
        session.level(0.25)
        Clock.drain()
        precondition(Clock.timers.count == 2 && LampSpeaker.pending.count == 1)
        Clock.timers.last!()
        lift()
        precondition(!expired.playing && !session.active && LampSpeaker.sent.isEmpty && LampSpeaker.reads.count == 1)
        print("C02 PASS watchdog before delayed submission")

        let voice = start()
        var closed = false
        let close = { closed = true }
        let action: () -> Void = /*CLOSE*/
        action()
        precondition(closed)
        lift() // after the button action, before SwiftUI onDisappear
        print("C02 close before disappear: reads=\(LampSpeaker.reads.count) submissions=\(LampSpeaker.sent.count) playing=\(voice.playing)")
        guard !voice.playing, !session.active, LampSpeaker.reads.isEmpty, LampSpeaker.sent.isEmpty else { exit(1) }
        voice.stop()
        lift()
        precondition(LampSpeaker.reads.isEmpty)
        print("C02 PASS close and subsequent disappearance")
    }
}
