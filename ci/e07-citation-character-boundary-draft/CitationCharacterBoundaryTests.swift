import Foundation

// One new pure host fixture. The old Data substring admits invalid citations
// below; we never request Foundation Models or change consent/device state.
@main struct CitationCharacterBoundaryTests {
    static func main() {
        let combining = "甲e\u{301}乙丙丁"
        let partialStart = "\u{301}乙丙"
        precondition(partialStart.count == 3)
        precondition(Data(combining.utf8).range(of: Data(partialStart.utf8)) != nil)
        precondition(!LocalInsightPair.containsExact(combining, partialStart))
        precondition(!LocalInsightPair.containsExact(combining, "é乙丙")) // canonical equivalent, not original bytes
        precondition(LocalInsightPair.containsExact(combining, "e\u{301}乙丙"))
        let partialEnd = "甲乙e"
        let endSource = "甲乙e\u{301}丙"
        precondition(partialEnd.count == 3 && Data(endSource.utf8).range(of: Data(partialEnd.utf8)) != nil)
        precondition(!LocalInsightPair.containsExact(endSource, partialEnd))
        precondition(LocalInsightPair.containsExact(endSource, "甲乙e\u{301}"))

        let joined = "甲乙👨‍👩‍👧‍👦丙丁"
        let partialEmoji = "甲乙👨"
        precondition(partialEmoji.count == 3 && Data(joined.utf8).range(of: Data(partialEmoji.utf8)) != nil)
        precondition(!LocalInsightPair.containsExact(joined, partialEmoji))
        precondition(!LocalInsightPair.containsExact(joined, "👦丙丁"))
        precondition(LocalInsightPair.containsExact(joined, "甲乙👨‍👩‍👧‍👦"))
        // Do not reject a later legitimate occurrence just because the first
        // raw-byte occurrence has an invalid Character boundary.
        precondition(LocalInsightPair.containsExact(joined + "；甲乙👨。", partialEmoji))
        precondition(!LocalInsightPair.containsExact(joined, ""))
        precondition(LocalInsightPair.containsExact("甲乙丙", "甲乙丙"))

        func pair(_ first: String, _ second: String) -> LocalInsightPair {
            .init(topic: "原文", first: .init(key: "fixed.a", paragraph: 0, title: "甲", quote: first),
                  second: .init(key: "fixed.b", paragraph: 0, title: "乙", quote: second))
        }
        let actual = pair(combining, joined)
        precondition(actual.eligible)
        precondition(actual.formatted(first: partialStart, second: "甲乙👨‍👩‍👧‍👦", insight: "只核原文") == nil)
        precondition(actual.formatted(first: "e\u{301}乙丙", second: partialEmoji, insight: "只核原文") == nil)
        precondition(actual.formatted(first: "é乙丙", second: "甲乙👨‍👩‍👧‍👦", insight: "只核原文") == nil)
        let valid = actual.formatted(first: " e\u{301}乙丙 ", second: "甲乙👨‍👩‍👧‍👦", insight: "只核原文")
        precondition(valid?.utf8.elementsEqual("设备端归纳\n只核原文\n\n甲 · e\u{301}乙丙\n乙 · 甲乙👨‍👩‍👧‍👦".utf8) == true)

        // Existing 420-character prompt and 3...24/1...160 gates remain.
        let long = pair(String(repeating: "甲", count: 420) + "乙丙丁", "海风灯塔")
        precondition(long.firstPrompt.count == 420)
        precondition(long.formatted(first: "乙丙丁", second: "海风灯塔", insight: "核对") == nil)
        precondition(long.formatted(first: "甲甲甲", second: "海风灯塔", insight: "核对") != nil)
        precondition(long.formatted(first: "甲甲", second: "海风灯塔", insight: "核对") == nil)
        precondition(long.formatted(first: "甲甲甲", second: "海风灯塔", insight: "") == nil)
        precondition(long.formatted(first: String(repeating: "甲", count: 25), second: "海风灯塔", insight: "核对") == nil)
        precondition(long.formatted(first: "甲甲甲", second: "海风灯塔", insight: String(repeating: "核", count: 161)) == nil)
        print("E07_CITATION_CHARACTER_BOUNDARY_HOST_OK")
    }
}
