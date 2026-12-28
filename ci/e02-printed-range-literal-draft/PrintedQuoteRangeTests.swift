import Foundation

@main struct PrintedQuoteRangeTests {
    static func main() {
        func check(_ name: String, _ source: String, _ quote: String, _ expectedStart: Int?) {
            let body = AttributedString(source)
            let result = PrintedQuoteRange.unique(quote, in: body)
            if let start = expectedStart {
                guard let result else { preconditionFailure(name + ": exact range missing") }
                precondition(String(body[result].characters).utf8.elementsEqual(quote.utf8), name + ": wrong bytes")
                precondition(body.characters.distance(from: body.startIndex, to: result.lowerBound) == start, name + ": wrong occurrence")
            } else {
                precondition(result == nil, name + ": invalid or ambiguous quote")
            }
            precondition(String(body.characters).utf8.elementsEqual(source.utf8), name + ": source changed")
        }
        check("canonical-alias", "甲e\u{301}。乙", "é。", nil)
        check("exact-decomposed", "甲e\u{301}。乙", "e\u{301}。", 1)
        check("exact-composed", "甲é。乙", "é。", 1)
        check("alias-before-exact", "é。e\u{301}。", "e\u{301}。", 2)
        check("exact-before-alias", "e\u{301}。é。", "e\u{301}。", 0)
        check("partial-ZWJ", "甲👩‍💻乙", "👩", nil)
        check("whole-ZWJ", "甲👩‍💻乙", "👩‍💻", 1)
        check("partial-before-exact", "甲👩‍💻乙👩", "👩", 3)
        check("partial-combining", "甲e\u{301}乙", "e", nil)
        check("partial-CRLF", "甲\r\n乙", "\r", nil)
        check("whole-CRLF", "甲\r\n乙", "\r\n", 1)
        check("empty-quote", "甲乙", "", nil)
        check("empty-body", "", "甲", nil)
        check("too-long", "甲", "甲乙", nil)
        check("case-sensitive", "甲A乙a", "a", 3)
        check("duplicate-literal", "甲句。乙句。", "句。", nil)
        check("overlapping-duplicate", "aaaa", "aaa", nil)
        check("end-boundary", "甲乙", "乙", 1)
        check("whole-body", "甲乙", "甲乙", 0)
        let long = String(repeating: "a", count: 12000) + "b"
        check("long-prefix", long, String(repeating: "a", count: 6000) + "b", 6000)
        var styled = AttributedString("甲e\u{301}。乙")
        let begin = styled.characters.index(after: styled.startIndex)
        let end = styled.characters.index(after: begin)
        let url = URL(string: "https://example.invalid/fixture")!
        styled[begin..<end].link = url
        let original = styled
        guard let result = PrintedQuoteRange.unique("e\u{301}。", in: styled) else {
            preconditionFailure("style boundaries")
        }
        precondition(String(styled[result].characters).utf8.elementsEqual("e\u{301}。".utf8))
        precondition(styled[begin..<end].link == url && styled == original)
        print("E02_PRINTED_QUOTE_LITERAL_RANGE_OK 21")
    }
}
