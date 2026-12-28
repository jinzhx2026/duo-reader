import Foundation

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

final class Token {}
var active: Token?
var reply: ((NSRange?, String?) -> Void)?
var seen: [String] = []
func admit(_ token: Token) {
    active = token
    reply = { range, error in
        precondition(range == nil)
        seen.append(error ?? "finish")
    }
}
func terminal(_ token: Token, _ error: String?) {
    LampSpeechTerminal.take(token, current: &active, reply: &reply)?(nil, error)
}
let preceding = Token(), next = Token(), afterStop = Token()
admit(preceding)
terminal(preceding, "cancel")
terminal(preceding, nil)
precondition(seen == ["cancel"] && active == nil && reply == nil)
admit(next)
terminal(preceding, "stale")
precondition(seen == ["cancel"] && active === next && reply != nil)
terminal(next, nil)
terminal(next, "duplicate")
precondition(seen == ["cancel", "finish"] && active == nil && reply == nil)
admit(afterStop)
// Match the unchanged explicit stop order before the system can enqueue a callback.
active = nil
reply = nil
terminal(afterStop, "stop callback")
precondition(seen == ["cancel", "finish"])
print("LAMP_TERMINAL_IDENTITY_OK")
