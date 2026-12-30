import Foundation

// Pinned public LampText d21dc5115718a258a48e4c1dd0042a0b2a1669ea,
// ReadingLamp 015de513341eae3f961145cc8839bcb8fd7eee27,
// StudioPlayer 5eaeca5a2ca0a55179a7035f705b8bafbb2b3f73,
// NESTED_CLOSING_PUNCTUATION.review.md 2c644a2050f86f7fd332d83b2d7e2775b20e58eb.
// Isolated synthetic projection, never an App or Studio call site.
// Legacy mirrors pinned value logic, not compiled stock. New text opt-in only.
// Existing Studio corpus/mappings remain unverified. Uncompiled/unexecuted.
private enum SegmentationVersion: Equatable { case legacy, newTextV1 }
private struct Projection {
    let title: String
    let lines: [String]
}
private func project(_ page: String, version: SegmentationVersion = .legacy) -> Projection {
    let parts = page.components(separatedBy: "\n\n")
    let title = parts.count > 1 ? parts[0] : ""
    let body = title.isEmpty ? page : parts.dropFirst().joined(separator: "\n")
    let terminal = "。！？!?", closing = "”’」』"
    var result: [String] = [], line = "", pending = false
    func flush() {
        let value = line.trimmingCharacters(in: .whitespacesAndNewlines)
        if !value.isEmpty { result.append(value) }
        line = ""; pending = false
    }
    for char in body {
        if char.isNewline { flush(); continue }
        if pending {
            if terminal.contains(char) || closing.contains(char) {
                line.append(char); continue
            }
            flush()
        }
        if let last = line.last, "。！？!?；".contains(last),
           !"”’」』。！？!?".contains(char) { flush() }
        line.append(char)
        if closing.contains(char), line.dropLast().last.map({ terminal.contains($0) }) == true {
            if version == .newTextV1 { pending = true } else { flush() }
        }
    }
    flush()
    return Projection(title: title, lines: result)
}
private func check(_ label: String, _ page: String, title: String = "", legacy: [String], new: [String]) {
    let stock = project(page), candidate = project(page, version: .newTextV1)
    func bytes(_ xs: [String]) -> [[UInt8]] { xs.map { Array($0.utf8) } }
    precondition(Array(stock.title.utf8) == Array(title.utf8), label + " legacy title")
    precondition(Array(candidate.title.utf8) == Array(title.utf8), label + " candidate title")
    precondition(bytes(stock.lines) == bytes(legacy), label + " legacy")
    precondition(bytes(candidate.lines) == bytes(new), label + " candidate")
}
check("nested", "他说：“『好！』”然后。", legacy: ["他说：“『好！』", "”然后。"], new: ["他说：“『好！』”", "然后。"])
check("repeated", "「『好！？』」!再见。", legacy: ["「『好！？』", "」!", "再见。"], new: ["「『好！？』」!", "再见。"])
check("single", "“好！”再见。", legacy: ["“好！”", "再见。"], new: ["“好！”", "再见。"])
check("plain", "甲。乙！？丙；丁", legacy: ["甲。", "乙！？", "丙；", "丁"], new: ["甲。", "乙！？", "丙；", "丁"])
check("semicolon", "甲；”乙。", legacy: ["甲；”乙。"], new: ["甲；”乙。"])
check("newline", "『好！』”\n再见。", legacy: ["『好！』", "”", "再见。"], new: ["『好！』”", "再见。"])
check("end", "『好！』”", legacy: ["『好！』", "”"], new: ["『好！』”"])
check("title", "题\n\n『好！』”\n再见。", title: "题", legacy: ["『好！』", "”", "再见。"], new: ["『好！』”", "再见。"])
check("heading-only", "题\n\n", title: "题", legacy: [], new: [])
check("unmatched", "甲”乙。", legacy: ["甲”乙。"], new: ["甲”乙。"])
check("decomposed", "e\u{301}！甲", legacy: ["e\u{301}！", "甲"], new: ["e\u{301}！", "甲"])
print("LAMP_NESTED_CLOSING_SYNTHETIC_PROJECTION_ONLY_OK")
