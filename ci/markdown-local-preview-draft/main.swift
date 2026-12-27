import Foundation

private struct CheckFailure: Error {}
private func check(_ condition: Bool) throws {
    guard condition else { throw CheckFailure() }
}
private func reject(_ bytes: Data, _ mode: MarkdownPreview.Mode = .source) throws {
    do { _ = try MarkdownPreview.prepare(bytes, mode: mode) }
    catch is MarkdownPreview.Failure { return }
    throw CheckFailure()
}
private func readRows(_ s: String) throws -> [MarkdownPreview.Row] {
    guard case .adaptive(let rows) = try MarkdownPreview.prepare(Data(s.utf8), mode: .adaptive) else { throw CheckFailure() }
    return rows
}
private func row(_ text: String, _ level: Int? = nil) -> MarkdownPreview.Row {
    MarkdownPreview.Row(text: text, heading: level)
}
private func verify() throws {
    // The actual byte fixture includes BOM, CRLF, a blank line, trailing
    // whitespace, Unicode, combining characters, and its own final LF.
    let raw = Data([0xEF, 0xBB, 0xBF] + Array("# 港口 e\u{0301}  \r\n\r\n正文\r结尾\n".utf8))
    let dir = FileManager.default.temporaryDirectory.appendingPathComponent("markdown-synthetic-" + UUID().uuidString, isDirectory: true)
    try FileManager.default.createDirectory(at: dir, withIntermediateDirectories: false, attributes: [.posixPermissions: 0o700])
    defer { try? FileManager.default.removeItem(at: dir) }
    let original = dir.appendingPathComponent("source.md")
    try raw.write(to: original, options: .withoutOverwriting)
    let first = try Data(contentsOf: original)
    try check(first == raw)
    guard case .source(let plain) = try MarkdownPreview.prepare(first) else { throw CheckFailure() }
    try check(Array(plain.utf8) == Array(first))
    guard case .source(let explicit) = try MarkdownPreview.prepare(first, mode: .source) else { throw CheckFailure() }
    try check(Array(explicit.utf8) == Array(first))
    guard case .adaptive(let transformed) = try MarkdownPreview.prepare(first, mode: .adaptive) else { throw CheckFailure() }
    try check(transformed == [row("港口 e\u{0301}  ", 1),row(""),row("正文"),row("结尾"),row("")])
    try check(try Data(contentsOf: original) == raw)

    let literals = ["![p](https://example.invalid/n.png)", "[x](javascript:alert(1))",
                    "[local](file:///private/document)", "<img src=x>", "<script>throw 1</script>", "**no inline rendering**"]
    try check(try readRows(literals.joined(separator: "\n")) == literals.map { row($0) })

    let fenced: [String] = ["    ~~~~fixture", "# literal", "~~~", "## still literal",
        "~~~~ not a close", "# also literal", "~~~~\t", "## heading",
        "    # indent code", "####### too many", "#   ", "```swift", "# source",
        "```", "### after fence", "```", "# unclosed literal"]
    let e: [MarkdownPreview.Row] = fenced.enumerated().map {
        $0.offset == 7 ? row("heading", 2) : ($0.offset == 14 ? row("after fence", 3) : row($0.element))
    }
    try check(try readRows(fenced.joined(separator: "\n")) == e)

    for invalid in [Data(), Data([0xFF]), Data([0xF0, 0x9F]), Data([0xC0, 0xAF]),
                    Data([0xED, 0xA0, 0x80]), Data([0xFF, 0xFE, 65, 0]),
                    Data([65, 0, 66]), Data(" \r\n\u{FEFF}".utf8)] {
        try reject(invalid)
        try reject(invalid, .adaptive)
    }
    let legitimateReplacement = Data("literal \u{FFFD}".utf8)
    guard case .source(let validScalars) = try MarkdownPreview.prepare(legitimateReplacement) else { throw CheckFailure() }
    try check(Array(validScalars.utf8) == Array(legitimateReplacement))
    let edge = Data(repeating: 120, count: MarkdownPreview.maxBytes)
    guard case .source(let full) = try MarkdownPreview.prepare(edge) else { throw CheckFailure() }
    try check(full.utf8.count == MarkdownPreview.maxBytes)
    try reject(Data(repeating: 120, count: MarkdownPreview.maxBytes + 1))
    try check(try readRows("x" + String(repeating: "\n", count: MarkdownPreview.maxLines - 1)).count == MarkdownPreview.maxLines)
    let manyLines = Data(("x" + String(repeating: "\n", count: MarkdownPreview.maxLines)).utf8)
    try reject(manyLines, .adaptive)
    guard case .source(let retainedLines) = try MarkdownPreview.prepare(manyLines) else { throw CheckFailure() }
    try check(Array(retainedLines.utf8) == Array(manyLines))

    print("MARKDOWN SYNTHETIC SWIFT CONTRACT PASSED; APP NOT RUN")
}
try verify()
