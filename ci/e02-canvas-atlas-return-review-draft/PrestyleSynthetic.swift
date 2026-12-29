// Standalone synthetic fixture; not linked to App.
import Foundation

enum Verdict: Equatable { case wrongIdentity, wrongLiteral, none, ambiguous, exact(Range<Int>) }
struct Destination {
    let edition: Int
    let page: Int
    let quote: String
}

// Offsets refer to one original synthetic page, before any attributed styling.
func inspect(expected: Destination, forwarded: Destination, original: String) -> Verdict {
    guard expected.edition == forwarded.edition, expected.page == forwarded.page else { return .wrongIdentity }
    let needle = Array(expected.quote.utf8)
    guard !needle.isEmpty, needle.elementsEqual(forwarded.quote.utf8) else { return .wrongLiteral }
    let bytes = Array(original.utf8)
    var boundaries = [0]
    for i in original.indices { boundaries.append(boundaries.last! + String(original[i]).utf8.count) }
    let ends = Set(boundaries)
    var hit: Range<Int>?
    for start in boundaries where needle.count <= bytes.count - start {
        let end = start + needle.count
        guard ends.contains(end), needle.elementsEqual(bytes[start..<end]) else { continue }
        if hit != nil { return .ambiguous }
        hit = start..<end
    }
    return hit.map(Verdict.exact) ?? .none
}

@main struct Check {
    static func main() {
        let first = "雾从港口漫进来的时候，灯塔的光一圈一圈扫过水面。"
        let second = "信封上是她自己的字。收信的地址却是一座早已停用的灯塔。"
        // Exact public bundled Mist paragraph literals. The combined page is synthetic.
        let original = first + "\n\n" + second
        let expected = Destination(edition: 1, page: 1, quote: second)
        let wrong = Destination(edition: 1, page: 1, quote: first)
        let start = first.utf8.count + 2
        precondition(inspect(expected: expected, forwarded: expected, original: original) == .exact(start..<original.utf8.count))
        precondition(inspect(expected: expected, forwarded: wrong, original: original) == .wrongLiteral)
        precondition(inspect(expected: expected, forwarded: expected, original: original + "\n\n" + second) == .ambiguous)
        let base = Destination(edition: 1, page: 1, quote: "e")
        precondition(inspect(expected: base, forwarded: base, original: "e\u{301}") == .none)
        print("E02_SWIFT_SYNTHETIC_PRESTYLE_OK=4")
    }
}
