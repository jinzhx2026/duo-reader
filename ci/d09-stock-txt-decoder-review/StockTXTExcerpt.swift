import Foundation
// Verbatim stock TXT branch and paragraph gate within a fixture wrapper.
// Not whole ImportedBook, CollectionStore, URI access or app acceptance.
enum StockTXTExcerpt {
    enum Failure: Error { case invalid, tooLarge, empty }
    static func read(_ url: URL, snapshot: Data?) throws -> [String] {
        let size = try snapshot?.count ?? url.resourceValues(forKeys: [.fileSizeKey]).fileSize ?? Int.max
        var blocks = [String]()
        guard size <= 128 << 20 else { throw Failure.tooLarge }
            guard size <= 8 << 20 else { throw Failure.tooLarge }
            let data = try snapshot ?? Data(contentsOf: url)
            let utf16 = data.starts(with: [255,254]) || data.starts(with: [254,255])
            guard let text = String(data: data, encoding: utf16 ? .utf16 : .utf8),
                  !text.contains("\u{0}") else { throw Failure.invalid }
            text.enumerateLines { line, _ in blocks.append(line) }
        var paragraphs = [String]()
        for block in blocks {
            let trimmed = block.trimmingCharacters(in: .whitespacesAndNewlines.union(CharacterSet(charactersIn: "\u{FEFF}")))
            guard trimmed.rangeOfCharacter(from: .alphanumerics) != nil else { continue }
            var rest = trimmed[...]
            while !rest.isEmpty {
                let prefix = rest.prefix(350)
                let end: String.Index
                if prefix.endIndex != rest.endIndex, let stop = prefix.suffix(230).lastIndex(where: {
                    $0.isWhitespace || "。！？.?!،，；।".contains($0)
                }) {
                    end = rest.index(after: stop)
                } else { end = prefix.endIndex }
                let line = rest[..<end].trimmingCharacters(in: .whitespacesAndNewlines)
                if !line.isEmpty { paragraphs.append(line) }
                guard paragraphs.count <= 100000 else { throw Failure.tooLarge }
                rest = rest[end...]
            }
        }
        guard !paragraphs.isEmpty else { throw Failure.empty }
        return paragraphs
    }
}
