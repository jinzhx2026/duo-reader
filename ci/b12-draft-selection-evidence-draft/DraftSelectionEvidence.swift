import Foundation

/// Exact read-only evidence parser for a completed UIKit selection.
/// No input, focus, selection, or marked-text mutation is performed.
struct DraftSelectionEvidence {
    enum Focus: String { case active = "true", inactive = "false", unknown }
    let page: Int
    let status: String
    let focus: Focus
    let cursor: NSRange?
    let marked: Bool?
    let word: (Double, Double)?

    init?(_ raw: String) {
        var fields: [String: String] = [:]
        for token in raw.split(separator: " ") {
            let pair = token.split(separator: "=", omittingEmptySubsequences: false)
            guard pair.count == 2, !pair[0].isEmpty, !pair[1].isEmpty,
                  fields.updateValue(String(pair[1]), forKey: String(pair[0])) == nil else { return nil }
        }
        guard Set(fields.keys).isSubset(of: ["page", "status", "focus", "cursor", "marked", "lang", "word"]),
              let pageText = fields["page"], let page = Self.integer(pageText), page > 0,
              let status = fields["status"], let focusText = fields["focus"], let focus = Focus(rawValue: focusText) else { return nil }
        self.page = page
        self.status = status
        self.focus = focus
        if focus == .unknown {
            guard Set(fields.keys) == ["page", "status", "focus"] else { return nil }
            cursor = nil; marked = nil; word = nil
            return
        }
        guard let cursorText = fields["cursor"], let markedText = fields["marked"], fields["lang"] != nil,
              ["true", "false"].contains(markedText) else { return nil }
        let pieces = cursorText.split(separator: ":", omittingEmptySubsequences: false)
        guard pieces.count == 2, let start = Self.integer(String(pieces[0])),
              let length = Self.integer(String(pieces[1])) else { return nil }
        cursor = NSRange(location: start, length: length)
        marked = markedText == "true"
        if let value = fields["word"] {
            let parts = value.split(separator: ":", omittingEmptySubsequences: false)
            guard parts.count == 2, let x = Double(parts[0]), let y = Double(parts[1]), x.isFinite, y.isFinite else { return nil }
            word = (x, y)
        } else { word = nil }
    }

    /// Only unmarked committed text supports an exact Character-boundary
    /// assertion. IME marked composition deliberately remains unverified.
    func committedRange(in text: String) -> NSRange? {
        guard focus == .active, marked == false, let cursor,
              cursor.location <= text.utf16.count,
              cursor.length <= text.utf16.count - cursor.location,
              let range = Range(cursor, in: text),
              range.lowerBound == text.endIndex || text.indices.contains(range.lowerBound),
              range.upperBound == text.endIndex || text.indices.contains(range.upperBound) else { return nil }
        return cursor
    }

    private static func integer(_ value: String) -> Int? {
        guard !value.isEmpty, value.utf8.allSatisfy({ $0 >= 48 && $0 <= 57 }),
              let number = Int(value), number >= 0 else { return nil }
        return number
    }
}
