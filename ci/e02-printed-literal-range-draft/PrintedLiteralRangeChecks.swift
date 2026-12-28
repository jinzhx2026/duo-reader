import Foundation

// Scratch proposal only. Same literal/whole-Character admission as E02
// graph projection, but returns an actual styleable Foundation index range.
enum PrintedLiteralRange {
    static func first(in body: AttributedString, quote: String) -> Range<AttributedString.Index>? {
        guard !quote.isEmpty else { return nil }
        let text = String(body.characters)
        guard let match = firstUTF8(in: text, quote: quote) else { return nil }
        let chars = body.characters
        guard let start = chars.index(chars.startIndex, offsetBy: text.distance(from: text.startIndex, to: match.lowerBound), limitedBy: chars.endIndex),
              let end = chars.index(start, offsetBy: text.distance(from: match.lowerBound, to: match.upperBound), limitedBy: chars.endIndex),
              String(body[start..<end].characters).utf8.elementsEqual(quote.utf8) else { return nil }
        return start..<end
    }

    private static func firstUTF8(in text: String, quote: String) -> Range<String.Index>? {
        for start in text.indices where text[start...].utf8.starts(with: quote.utf8) {
            guard let end = text.utf8.index(start, offsetBy: quote.utf8.count, limitedBy: text.utf8.endIndex),
                  end == text.endIndex || text.indices.contains(end) else { continue }
            return start..<end
        }
        return nil
    }
}

@main struct PrintedLiteralRangeChecks {
    static func main() {
        typealias Test = (source: String, quote: String, prefix: String?)
        let cases: [Test] = [
            ("甲e\u{301}。乙", "é。", nil),
            ("甲e\u{301}。乙", "e\u{301}。", "甲"),
            ("甲👩‍💻乙", "👩", nil),
            ("甲👩‍💻乙", "👩‍💻", "甲"),
            ("甲👩‍💻乙👩", "👩", "甲👩‍💻乙"),
            ("甲e\u{301}。", "\u{301}。", nil),
            ("甲\r\n乙", "\r", nil),
            ("甲e\u{301}。乙e。", "e。", "甲e\u{301}。乙"),
            ("甲。乙。", "甲。乙。", ""),
            ("甲。乙。", "乙。", "甲。"),
            ("甲。乙。", "", nil),
        ]
        for test in cases {
            var body = AttributedString(test.source)
            guard let prefix = test.prefix else {
                precondition(PrintedLiteralRange.first(in: body, quote: test.quote) == nil)
                continue
            }
            guard let range = PrintedLiteralRange.first(in: body, quote: test.quote) else {
                preconditionFailure("missing verified Foundation range")
            }
            precondition(String(body[body.startIndex..<range.lowerBound].characters).utf8.elementsEqual(prefix.utf8))
            precondition(String(body[range].characters).utf8.elementsEqual(test.quote.utf8))
            let link = URL(string: "https://example.invalid/e02")!
            body[range].link = link
            precondition(body[range].link == link)
            precondition(String(body.characters).utf8.elementsEqual(test.source.utf8))
        }
        print("E02_PRINTED_LITERAL_RANGE_HOST_OK")
    }
}
