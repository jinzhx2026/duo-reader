import Foundation

// Printed quote locations must retain original bytes and Character boundaries.
// This is display-only: duplicate exact occurrences have no unique location.
enum PrintedQuoteRange {
    static func all(_ quote: String, in body: AttributedString) -> [Range<AttributedString.Index>]? {
        let needle = Array(quote.utf8)
        guard !needle.isEmpty else { return [] }
        let chars = body.characters
        var bytes: [UInt8] = []
        var boundaries: [Int: AttributedString.Index] = [:]
        for i in chars.indices {
            boundaries[bytes.count] = i
            bytes.append(contentsOf: String(chars[i]).utf8)
        }
        boundaries[bytes.count] = chars.endIndex
        guard bytes.elementsEqual(String(chars).utf8) else { return nil }
        guard needle.count <= bytes.count else { return [] }

        // Linear KMP over exact UTF-8, including overlapping candidates.
        var prefix = Array(repeating: 0, count: needle.count)
        var matched = 0
        for i in needle.indices.dropFirst() {
            while matched > 0 && needle[matched] != needle[i] { matched = prefix[matched - 1] }
            if needle[matched] == needle[i] { matched += 1 }
            prefix[i] = matched
        }
        matched = 0
        var found: [Range<AttributedString.Index>] = []
        for (i, byte) in bytes.enumerated() {
            while matched > 0 && needle[matched] != byte { matched = prefix[matched - 1] }
            if needle[matched] == byte { matched += 1 }
            if matched == needle.count {
                let end = i + 1
                if let lower = boundaries[end - needle.count], let upper = boundaries[end] {
                    let candidate = lower..<upper
                    guard String(chars[candidate]).utf8.elementsEqual(needle) else { return nil }
                    found.append(candidate)
                }
                matched = prefix[matched - 1]
            }
        }
        return found
    }
}


struct PrintedPage {
    let book: String
    let page: Int
    let blocks: [AttributedString]

    struct Anchor {
        let block: Int
        let utf8Offset: Int
        let prefix: String
        let suffix: String
    }

    struct Hit {
        let block: Int
        let range: Range<AttributedString.Index>
    }

    // Candidate ranges never span visual blocks. The destination still
    // resolves by book/page independently of this optional decoration.
    func highlight(book expectedBook: String, page expectedPage: Int, quote: String, anchor: Anchor? = nil) -> Hit? {
        guard expectedBook == book, expectedPage == page else { return nil }
        var found: Hit?
        for (index, body) in blocks.enumerated() {
            if let anchor, anchor.block != index { continue }
            guard let matches = PrintedQuoteRange.all(quote, in: body) else { return nil }
            for range in matches {
                if let anchor {
                    let left = String(body[body.startIndex..<range.lowerBound].characters)
                    let right = String(body[range.upperBound..<body.endIndex].characters)
                    guard left.utf8.count == anchor.utf8Offset,
                          left.utf8.suffix(anchor.prefix.utf8.count).elementsEqual(anchor.prefix.utf8),
                          right.utf8.starts(with: anchor.suffix.utf8) else { continue }
                }
                guard found == nil else { return nil }
                found = Hit(block: index, range: range)
            }
        }
        return found
    }
}

@main struct PrintedPageChecks {
    static func main() {
        func page(_ values: [String], _ number: Int = 0, book: String = "fixture") -> PrintedPage {
            PrintedPage(book: book, page: number, blocks: values.map { AttributedString($0) })
        }
        let quote = "e\u{301}。"
        let duplicate = page(["甲" + quote + "乙", "丙" + quote + "丁"])
        precondition(duplicate.highlight(book: "fixture", page: 0, quote: quote) == nil)
        precondition(page(["é。", "甲" + quote]).highlight(book: "fixture", page: 0, quote: quote)?.block == 1)
        precondition(page([quote, "末"]).highlight(book: "fixture", page: 0, quote: quote)?.block == 0)
        let separatePage = page([quote], 1)
        precondition(separatePage.highlight(book: "fixture", page: 0, quote: quote) == nil)
        precondition(separatePage.highlight(book: "fixture", page: 1, quote: quote)?.block == 0)
        precondition(page([quote], 0, book: "other").highlight(book: "fixture", page: 0, quote: quote) == nil)

        let anchor = PrintedPage.Anchor(block: 1, utf8Offset: 3, prefix: "丙", suffix: "丁")
        guard let selected = duplicate.highlight(book: "fixture", page: 0, quote: quote, anchor: anchor) else {
            preconditionFailure("verified second occurrence missing")
        }
        precondition(selected.block == 1)
        var styled = duplicate.blocks[selected.block]
        styled[selected.range].link = URL(string: "https://example.invalid/printed-page")
        precondition(styled[selected.range].link != nil && String(styled.characters) == "丙" + quote + "丁")
        let stale = PrintedPage.Anchor(block: 1, utf8Offset: 3, prefix: "丙", suffix: "异")
        precondition(duplicate.highlight(book: "fixture", page: 0, quote: quote, anchor: stale) == nil)
        precondition(page(["甲甲甲", "甲甲"]).highlight(book: "fixture", page: 0, quote: "甲甲") == nil)
        precondition(page(["甲", "乙"]).highlight(book: "fixture", page: 0, quote: "甲乙") == nil)
        print("E02_PRINTED_PAGE_SCOPE_HOST_OK")
    }
}
