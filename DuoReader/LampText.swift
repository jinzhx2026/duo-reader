import Foundation

struct LampText {
    let title: String
    let lines: [String]

    init(_ page: String) {
        let parts = page.components(separatedBy: "\n\n")
        title = parts.count > 1 ? parts[0] : ""
        let body = title.isEmpty ? page : parts.dropFirst().joined(separator: "\n")
        var result: [String] = []
        var line = ""
        func flush() {
            let value = line.trimmingCharacters(in: .whitespacesAndNewlines)
            if !value.isEmpty { result.append(value) }
            line = ""
        }
        for char in body {
            if char.isNewline { flush(); continue }
            if let last = line.last, "。！？!?；".contains(last), !"”’」』。！？!?".contains(char) { flush() }
            line.append(char)
            if "”’」』".contains(char), line.dropLast().last.map({ "。！？!?".contains($0) }) == true { flush() }
        }
        flush()
        lines = result
    }

    // Skip blank or heading-only leaves without crossing the book boundary.
    static func neighbor(in pages: [String], from index: Int, step: Int) -> (Int, LampText)? {
        guard step == 1 || step == -1, pages.indices.contains(index) else { return nil }
        var target = index + step
        while pages.indices.contains(target) {
            let candidate = LampText(pages[target])
            if !candidate.lines.isEmpty { return (target, candidate) }
            target += step
        }
        return nil
    }
}
