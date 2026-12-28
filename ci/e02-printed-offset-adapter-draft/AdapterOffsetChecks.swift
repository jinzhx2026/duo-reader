import Foundation

@main enum AdapterOffsetChecks {
    // These placeholders are replaced by the verbatim checked candidate's two local functions.
    static func exerciseFormatting(_ original: [AttributedString], hit: PrintedPage.Hit) {
OFFSET_FUNCTION
        let selected = offsets(hit)!
        precondition(selected.block == 1 && selected.start == 3 && selected.count == 2)
        for (number, block) in original.enumerated() {
            var body = block
RANGE_FUNCTION
            if number == 1 {
                // Attributes split runs without changing Characters. Re-map
                // offsets on each mutation, never import a foreign range.
                body[body.startIndex..<body.characters.index(after: body.startIndex)].link = URL(string: "https://example.invalid/prior")
                let chosen = range(selected)!
                precondition(String(body[chosen].characters).utf8.elementsEqual("e\u{301}。".utf8))
                body[chosen].link = URL(string: "https://example.invalid/citation")
                let remapped = range(selected)!
                precondition(body[remapped].link?.lastPathComponent == "citation")
                precondition(String(body.characters).utf8.elementsEqual(String(block.characters).utf8))
            } else { precondition(range(selected) == nil) }
        }
    }

    static func main() {
        func page(_ blocks: [String], n: Int = 0) -> PrintedPage {
            PrintedPage(book: "stock", page: n, blocks: blocks.map { AttributedString($0) })
        }
        let actual = "e\u{301}。"
        let fixture = page(["é。", "甲👩‍💻乙" + actual + "尾"])
        exerciseFormatting(fixture.blocks, hit: fixture.highlight(book: "stock", page: 0, quote: actual)!)
        precondition(page([actual, actual]).highlight(book: "stock", page: 0, quote: actual) == nil)
        precondition(page(["甲甲甲", "甲甲"]).highlight(book: "stock", page: 0, quote: "甲甲") == nil)
        precondition(page(["甲甲甲", "其他"]).highlight(book: "stock", page: 0, quote: "甲甲") == nil)
        precondition(fixture.highlight(book: "stock", page: 0, quote: "") == nil)
        precondition(page(["甲\r\n乙"]).highlight(book: "stock", page: 0, quote: "\r") == nil)
        precondition(page(["甲\r\n乙"]).highlight(book: "stock", page: 0, quote: "\r\n") != nil)
        precondition(fixture.highlight(book: "stock", page: 0, quote: "\u{301}。") == nil)
        precondition(fixture.highlight(book: "stock", page: 0, quote: "👩") == nil)
        precondition(fixture.highlight(book: "stock", page: 0, quote: "👩‍💻") != nil)
        precondition(page([actual], n: 1).highlight(book: "stock", page: 0, quote: actual) == nil)
        precondition(page([actual], n: 1).highlight(book: "stock", page: 1, quote: actual) != nil)
        print("E02_ADAPTER_EXACT_SUPPORT_AND_OFFSET_HOST_OK")
    }
}
