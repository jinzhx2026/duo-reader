import Foundation

// Dormant standalone Swift fixture. No real source files, App, or Files.
@main
struct CanonicalGuardCheck {
    typealias Outcome = (old: Bool, exact: Bool)
    static func guards(_ source: String, _ cached: String, _ phrase: String,
                       _ span: NSRange) -> Outcome {
        guard let range = Range(span, in: source) else { return (false, false) }
        return (
            source == cached && source[range] == phrase,
            source.utf8.elementsEqual(cached.utf8) &&
                source[range].utf8.elementsEqual(phrase.utf8)
        )
    }
    static func literal(_ text: String, _ term: String) -> NSRange {
        let span = (text as NSString).range(of: term, options: .literal)
        precondition(span.location != NSNotFound, "fixture literal not found")
        return span
    }
    static func main() {
        let term = "木船绕过浅滩"
        let composed = term + " caf\u{00e9}"
        let decomposed = term + " cafe\u{0301}"
        let cacheA = "\u{212b}潮汐 · 港口"
        let originalA = "\u{00c5}潮汐 · 港口"
        let phraseA = "\u{212b}潮汐"
        precondition(composed == decomposed && !composed.utf8.elementsEqual(decomposed.utf8))
        precondition(cacheA == originalA && !cacheA.utf8.elementsEqual(originalA.utf8))
        let cases: [(String, String, String, NSRange, Bool, Bool)] = [
            (composed, composed, term, literal(composed, term), true, true),
            (decomposed, decomposed, term, literal(decomposed, term), true, true),
            (composed, decomposed, term, literal(decomposed, term), true, false),
            (originalA, cacheA, phraseA, literal(cacheA, phraseA), true, false),
            (originalA, originalA, phraseA, NSRange(location: 0,length: 3), true, false),
            ("🌊" + term, "🌊" + term, term, literal("🌊" + term, term), true, true),
            (term + " A", term + " B", term, literal(term, term), false, false),
            ("海港" + term, "海港" + term, term, NSRange(location: 0,length: (term as NSString).length), false, false),
            (cacheA, cacheA, phraseA, literal(cacheA, phraseA), true, true)
        ]
        for (source, cached, phrase, span, old, exact) in cases {
            let result = guards(source, cached, phrase, span)
            precondition(result.old == old && result.exact == exact, "guard mismatch")
        }
        print("Standalone canonical guard: \(cases.count) synthetic Swift cases passed; no App or Files")
    }
}
