import Foundation

// Offline review candidate, not wired into the iOS import route.
// No Markdown engine, active links, remote resource or HTML renderer.
enum MarkdownPreview {
    static let maxBytes = 1 << 20
    static let maxLines = 20_000

    enum Failure: Error { case bounds, invalid, empty }
    enum Mode: Equatable { case source, adaptive }
    struct Row: Equatable {
        let text: String
        let heading: Int?
    }
    enum ViewData: Equatable {
        case source(String)
        case adaptive([Row])
    }

    static func prepare(_ bytes: Data, mode: Mode = .source) throws -> ViewData {
        guard !bytes.isEmpty, bytes.count <= maxBytes else { throw Failure.bounds }
        let original = String(decoding: bytes, as: UTF8.self)
        // Round-trip rejects all invalid sequences without silently replacing them.
        guard original.utf8.elementsEqual(bytes),
              !original.unicodeScalars.contains(where: { $0.value == 0 }) else { throw Failure.invalid }
        guard original.unicodeScalars.contains(where: {
            !CharacterSet.whitespacesAndNewlines.contains($0) && $0.value != 0xFEFF
        }) else { throw Failure.empty }
        if mode == .source { return .source(original) }
        // No write-back: line ending/BOM normalization here is adaptive-view only.
        let text = original.replacingOccurrences(of: "\r\n", with: "\n").replacingOccurrences(of: "\r", with: "\n")
        let normalized = text.replacingOccurrences(of: "\u{FEFF}", with: "", options: [.anchored, .literal])
        let newlineCount = normalized.utf8.lazy.filter { $0 == 10 }.prefix(maxLines).count
        guard newlineCount < maxLines else { throw Failure.bounds }
        var inFence: (char: Character, length: Int)?
        let rows = normalized.split(separator: "\n", omittingEmptySubsequences: false).map { part -> Row in
            let line = String(part)
            // Conservative image-free subset: keep any fence literal; don't
            // style headings in active fence regions, even nonstandard indents.
            let markerCandidate = line.trimmingCharacters(in: .whitespaces)
            if let char = markerCandidate.first, char == "`" || char == "~" {
                let count = markerCandidate.prefix { $0 == char }.count
                if count >= 3 {
                    if let fence = inFence {
                        if char == fence.char && count >= fence.length &&
                            markerCandidate.dropFirst(count).allSatisfy({ $0 == " " || $0 == "\t" }) {
                            inFence = nil
                        }
                    } else {
                        inFence = (char, count)
                    }
                    return Row(text: line, heading: nil)
                }
            }
            guard inFence == nil else { return Row(text: line, heading: nil) }
            let count = line.prefix { $0 == "#" }.count
            if (1...6).contains(count), line.dropFirst(count).first == " " {
                let label = String(line.dropFirst(count + 1))
                if label.contains(where: { !$0.isWhitespace }) {
                    return Row(text: label, heading: count)
                }
            }
            return Row(text: line, heading: nil)
        }
        return .adaptive(rows)
    }
}
