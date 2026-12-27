import Foundation

// No actual FoundationModels, user data, consent persistence or network.
@main struct PromptAdmissionTests {
    static func main() {
        func pair(_ a: String, _ b: String) -> LocalInsightPair {
            .init(topic: "原文", first: .init(key: "a", paragraph: 0, title: "甲", quote: a),
                  second: .init(key: "b", paragraph: 0, title: "乙", quote: b))
        }
        let consent = UUID()
        func context(_ p: LocalInsightPair, token: UUID? = nil, cancelled: Bool = false) -> LocalInsightRequestState.Context {
            .init(consent: token ?? consent, pair: p, available: true, active: true, cancelled: cancelled)
        }
        let good = "海风灯塔"
        let impossible = ["甲", "甲乙", " \n\t ", "   甲乙  ", String(repeating: " ", count: 420) + "甲乙丙",
                          String(repeating: " ", count: 418) + "甲乙丙"]
        var state = LocalInsightRequestState()
        for bad in impossible {
            for p in [pair(bad, good), pair(good, bad)] {
                precondition(!p.eligible, "no possible >=3 original citation in actual supplied prefix")
                state.begin(context(p))
                precondition(state.pending == nil, "impossible source cannot admit a model ticket")
            }
        }
        let exact = pair("  甲乙丙  ", "海风灯")
        precondition(exact.eligible)
        precondition(exact.formatted(first: "甲乙丙", second: "海风灯", insight: "  \n\t ") == nil)
        precondition(exact.formatted(first: "甲乙丙", second: "海风灯", insight: "原文核对")?.contains("甲 · 甲乙丙") == true)
        let edge = pair(String(repeating: " ", count: 417) + "甲乙丙后", "海风灯")
        precondition(edge.eligible && edge.firstPrompt.count == 420)
        precondition(edge.formatted(first: "甲乙丙", second: "海风灯", insight: "核对") != nil)
        let unicode = pair("甲e\u{301}乙", "海风灯")
        precondition(unicode.eligible && unicode.formatted(first: "甲e\u{301}乙", second: "海风灯", insight: "核对") != nil)
        precondition(!pair("甲e\u{301}", good).eligible) // only two Characters, not three UTF8 bytes
        precondition(!pair("👨‍👩‍👧‍👦甲", good).eligible)
        precondition(pair("👨‍👩‍👧‍👦甲乙", good).eligible)
        state.begin(context(exact)); let old = state.pending!
        state.invalidate()
        state.begin(context(exact, token: UUID())); let newer = state.pending!
        state.complete(old, in: context(exact), evidence: true, text: "stale")
        precondition(state.pending == newer)
        state.begin(context(exact, cancelled: true))
        precondition(state.pending == nil)
        print("E07_PROMPT_ADMISSION_HOST_OK")
    }
}
