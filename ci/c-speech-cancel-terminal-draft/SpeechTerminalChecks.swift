import Foundation

@main struct SpeechTerminalChecks {
    final class Token {}
    static func main() {
        // Opaque identity tokens only; no AVSpeechSynthesizer/provider/audio.
        let old = Token(), live = Token()
        var current: Token? = live
        var events = [String]()
        var reply: ((NSRange?, String?) -> Void)? = { range, error in
            precondition(range == nil)
            events.append(error ?? "finished")
        }
        // A delayed terminal for old cannot consume current/reply.
        precondition(LampSpeechTerminal.take(old, current: &current, reply: &reply) == nil)
        precondition(current === live && reply != nil && events.isEmpty)
        let cancel = LampSpeechTerminal.take(live, current: &current, reply: &reply)
        precondition(current == nil && reply == nil)
        cancel?(nil, "语音已中断，点击播放继续")
        precondition(events == ["语音已中断，点击播放继续"])
        precondition(LampSpeechTerminal.take(live, current: &current, reply: &reply) == nil)
        // A new current with explicit stop mirrors the actual queue clearing
        // both properties. Old finish and cancellation are equally ignored.
        current = old
        reply = { _, _ in preconditionFailure("explicit stop must ignore terminal") }
        current = nil
        reply = nil
        precondition(LampSpeechTerminal.take(old, current: &current, reply: &reply) == nil)
        // Normal completion consumes exactly once without an error.
        current = live
        reply = { range, error in
            precondition(range == nil && error == nil)
            events.append("finished")
        }
        let finish = LampSpeechTerminal.take(live, current: &current, reply: &reply)
        finish?(nil, nil)
        precondition(events == ["语音已中断，点击播放继续", "finished"])
        precondition(current == nil && reply == nil)
        precondition(LampSpeechTerminal.take(live, current: &current, reply: &reply) == nil)
        print("C_SPEECH_TERMINAL_IDENTITY_HOST_OK")
    }
}
