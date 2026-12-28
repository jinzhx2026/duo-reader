import Foundation

@main struct PrintedPageDecorationChecks {
    static func main() {
        // Mirror the exact stock fixedPage text split/compact join. The
        // source transform pins these original expressions byte-for-byte.
        func layout(_ source: String, compact: Bool) -> (String, [String]) {
            let text = source.components(separatedBy: "\n\n")
            let heading = text.count > 1 ? text[0] : ""
            let paragraphs = heading.isEmpty ? source : text.dropFirst().joined(separator: compact ? "\n" : "\n\n")
            return (heading, paragraphs.components(separatedBy: compact ? "\n" : "\n\n"))
        }
        func admitted(_ source: String, compact: Bool = false) -> PrintedPageDecoration {
            let (heading, blocks) = layout(source, compact: compact)
            guard let scope = PrintedPageDecoration(source: source, heading: heading, compact: compact, blocks: blocks) else {
                preconditionFailure("stock exact block map unavailable")
            }
            return scope
        }
        for compact in [false, true] {
            precondition(admitted("标题\n\n甲。乙。", compact: compact).block(for: "乙。") == 0)
            precondition(admitted("标题句。\n\n甲标题句。乙", compact: compact).block(for: "标题句。") == nil)
            precondition(admitted("标题句。\n\n正文。", compact: compact).block(for: "标题句。") == nil)
            precondition(admitted("标题\n\n甲。\n\n乙。", compact: compact).block(for: "甲。\n\n乙。") == nil)
            precondition(admitted("标题\n\n甲句。\n\n乙句。", compact: compact).block(for: "句。") == nil)
            precondition(admitted("标题\n\n甲。\n\n甲。", compact: compact).block(for: "甲。") == nil)
            precondition(admitted("标题\n\né。\n\n甲e\u{301}。", compact: compact).block(for: "e\u{301}。") == 1)
            precondition(admitted("\n\n甲。\n\n乙。", compact: compact).block(for: "乙。") == (compact ? 4 : 2))
            precondition(admitted("标题\n\n甲。\n\n\n乙。\n\n", compact: compact).block(for: "乙。") == (compact ? 2 : 1))
            precondition(admitted("标题\n\n甲👩‍💻乙👩", compact: compact).block(for: "👩") == 0)
            precondition(admitted("标题\n\n甲👩‍💻乙", compact: compact).block(for: "👩") == nil)
            precondition(admitted("标题\n\n甲\r\n乙", compact: compact).block(for: "\r") == nil)
            precondition(admitted("标题\n\n甲乙", compact: compact).block(for: "") == nil)
        }
        precondition(admitted("标题\n\n甲。\n乙。").block(for: "甲。\n乙。") == 0)
        precondition(admitted("标题\n\n甲。\n乙。", compact: true).block(for: "甲。\n乙。") == nil)
        precondition(admitted("甲乙", compact: true).block(for: "甲乙") == 0)
        precondition(admitted("标题\n\n甲甲甲").block(for: "甲甲") == nil)
        precondition(PrintedPageDecoration(source: "标题\n\n甲。\n\n乙。", heading: "标题", compact: false,
                                          blocks: ["乙。","甲。"]) == nil)
        precondition(PrintedPageDecoration(source: "标题\n\n甲。", heading: "标题", compact: false,
                                          blocks: ["甲"]) == nil)
        precondition(PrintedPageDecoration(source: "标题\n\n 甲。 ", heading: "标题", compact: false,
                                          blocks: ["甲。"]) == nil)
        precondition(PrintedPageDecoration(source: "标题\n\n甲。", heading: "题", compact: false,
                                          blocks: ["甲。"]) == nil)
        precondition(PrintedPageDecoration(source: "标题\n\n甲e\u{301}。", heading: "标题", compact: false,
                                          blocks: ["甲é。"]) == nil)
        var styled = AttributedString("甲e\u{301}。乙")
        let start = styled.characters.index(after: styled.startIndex)
        let end = styled.characters.index(after: start)
        let link = URL(string: "https://example.invalid/fixture")!
        styled[start..<end].link = link
        let copy = styled
        guard let range = PrintedPageDecoration.range(for: "e\u{301}。", in: styled, source: "甲e\u{301}。乙") else {
            preconditionFailure("actual styled-body recomputation missing")
        }
        precondition(String(styled[range].characters).utf8.elementsEqual("e\u{301}。".utf8))
        precondition(styled == copy && styled[start..<end].link == link)
        precondition(PrintedPageDecoration.range(for: "e\u{301}。", in: styled, source: "甲é。乙") == nil)
        print("E02_PRINTED_PAGE_DECORATION_SOURCE_SCOPE_OK")
    }
}
