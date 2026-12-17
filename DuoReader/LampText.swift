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
}
