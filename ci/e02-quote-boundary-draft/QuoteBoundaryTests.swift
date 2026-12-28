import Foundation

@main
struct QuoteBoundaryTests {
    private static func literalAnnotationQuote(_ quote: String?, in text: String) -> String? {
        guard let quote, !quote.isEmpty else { return nil }
        for start in text.indices where text[start...].utf8.starts(with: quote.utf8) {
            guard let end = text.utf8.index(start, offsetBy: quote.utf8.count, limitedBy: text.utf8.endIndex),
                  end == text.endIndex || text.indices.contains(end) else { continue }
            return quote
        }
        return nil
    }

    static func main() {
        let paragraph = "雾从港口漫进来的时候，灯塔的光一圈一圈扫过水面。林晚舟站在栈桥尽头，手里捏着一封迟到了三年的信。"
        let page = "迟到的信\n\n" + paragraph + "\n\n另一段。"
        let text = page as NSString
        let selected = text.substring(with: text.paragraphRange(for: NSRange(location: 12, length: 0)))
            .trimmingCharacters(in: .whitespacesAndNewlines)
        precondition(Array(selected.utf8) == Array(paragraph.utf8))
        let cases: [(String, String?, String, Bool)] = [
            ("actual UTF16 selection", selected, page, true),
            ("wrong page", selected, "另一段。", false),
            ("nil", nil, page, false), ("empty", "", page, false),
            ("whole page", page, page, true), ("ends at end", "尾", "开始尾", true),
            ("first occurrence partial, later full", "e", "e\u{301}e", true),
            ("end inside combining", "e", "e\u{301}", false),
            ("start inside combining", "\u{301}", "e\u{301}", false),
            ("decomposed exact", "e\u{301}", "A e\u{301} Z", true),
            ("canonical mismatch", "é", "e\u{301}", false),
            ("reverse canonical mismatch", "e\u{301}", "é", false),
            ("full ZWJ", "👩‍💻", "A👩‍💻Z", true),
            ("partial ZWJ", "👩", "A👩‍💻Z", false),
            ("partial flag", "🇺", "🇺🇸", false),
            ("full flag", "🇺🇸", "A🇺🇸Z", true),
            ("partial CRLF", "\r", "A\r\nZ", false),
            ("full CRLF", "\r\n", "A\r\nZ", true),
        ]
        precondition(cases.count == 18)
        for (name, quote, body, expected) in cases {
            let actual = literalAnnotationQuote(quote, in: body)
            if expected {
                precondition(actual.map { Array($0.utf8) } == quote.map { Array($0.utf8) } && actual != nil, name)
            } else {
                precondition(actual == nil, name)
            }
        }
        print("E02 reconstructed quote boundaries: 18/18 passed")
    }
}
