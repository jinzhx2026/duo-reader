import Foundation
@main struct ODTRowWhitespaceChecks {
    static func meaningful(_ row: String) -> Bool {
        row.unicodeScalars.contains { !CharacterSet.whitespacesAndNewlines.contains($0) }
    }
    static func prior(_ row: String) -> Bool {
        !row.isEmpty && row.first != " " && row.last != " " && !row.contains("  ") && meaningful(row)
    }
    static func byteBoundary(_ row: String) -> Bool {
        let b = Array(row.utf8)
        return !b.isEmpty && b.first != 32 && b.last != 32 &&
            !zip(b,b.dropFirst()).contains { $0.0 == 32 && $0.1 == 32 } && meaningful(row)
    }
    static func main() {
        let edge = " \u{0301}x"
        precondition(prior(edge) && !byteBoundary(edge))
        precondition(!prior(" x") && !byteBoundary(" x"))
        precondition(!prior("x ") && !byteBoundary("x "))
        precondition(!prior("a  b") && !byteBoundary("a  b"))
        precondition(prior("a b") && byteBoundary("a b"))
        let nfc = "\u{00e9}", nfd = "e\u{0301}"
        precondition(nfc == nfd && !nfc.utf8.elementsEqual(nfd.utf8))
        precondition(prior(nfc) && prior(nfd) && byteBoundary(nfc) && byteBoundary(nfd))
        print("ODT_ROW_WHITESPACE_PRIOR_SCOPE_ONLY_OK")
    }
}
