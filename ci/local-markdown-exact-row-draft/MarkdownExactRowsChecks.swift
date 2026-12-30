import Foundation

@main
struct MarkdownExactRowsChecks {
    private struct Failed: Error {}
    private static func require(_ ok: Bool) throws {
        guard ok else { throw Failed() }
    }
    private static func rows(_ raw: Data, _ expected: [(String, Int?)]) throws {
        guard case .adaptive(let actual) = try MarkdownPreview.prepare(raw, mode: .adaptive) else { throw Failed() }
        try require(actual.count == expected.count)
        for (a, e) in zip(actual, expected) {
            try require(a.heading == e.1 && a.text.utf8.elementsEqual(e.0.utf8))
        }
    }
    private static func source(_ raw: Data) throws {
        guard case .source(let actual) = try MarkdownPreview.prepare(raw) else { throw Failed() }
        try require(actual.utf8.elementsEqual(raw))
    }
    private static func bounds(_ raw: Data, _ mode: MarkdownPreview.Mode) throws {
        do { _ = try MarkdownPreview.prepare(raw, mode: mode) }
        catch MarkdownPreview.Failure.bounds { return }
        throw Failed()
    }
    static func main() throws {
        let nfc = "\u{00E9}", nfd = "e\u{0301}"
        try require(nfc == nfd && !nfc.utf8.elementsEqual(nfd.utf8))
        let first = Data(("\u{FEFF}# " + nfc + "  \r\n## " + nfd + "\r" + nfc + " " + nfd + "\n\u{FEFF}" + nfd + "\n").utf8)
        try source(first)
        try rows(first, [(nfc + "  ", 1), (nfd, 2), (nfc + " " + nfd, nil), ("\u{FEFF}" + nfd, nil), ("", nil)])
        let fenced = ["````" + nfd, "# " + nfc, "~~~", "```", "```` not close", "## " + nfd, "````\t", "### " + nfd, "[" + nfc + "](" + nfd + ")", "<b>" + nfd + "</b>"]
        let expected: [(String, Int?)] = fenced.enumerated().map { i, s in i == 7 ? (nfd, 3) : (s, nil) }
        try rows(Data(fenced.joined(separator: "\n").utf8), expected)
        let byteEdge = Data(String(repeating: nfc, count: (1 << 19)).utf8)
        try require(byteEdge.count == MarkdownPreview.maxBytes)
        try source(byteEdge)
        try rows(byteEdge, [(String(repeating: nfc, count: (1 << 19)), nil)])
        let byteOver = byteEdge + Data([120])
        try bounds(byteOver, .source)
        try bounds(byteOver, .adaptive)
        let lineEdge = Data(("# " + nfd + String(repeating: "\r\n", count: 19_999)).utf8)
        let lineExpected: [(String, Int?)] = [(nfd, 1)] + Array(repeating: ("", nil), count: 19_999)
        try rows(lineEdge, lineExpected)
        let lineOver = lineEdge + Data([13, 10])
        try bounds(lineOver, .adaptive)
        try source(lineOver)
        guard case .source(let fallback)? = try MarkdownReaderModeDecision.initial(bytes: lineOver, completedID: "x", activeID: "x", cancelled: false, preference: true) else { throw Failed() }
        try require(fallback.utf8.elementsEqual(lineOver))
        do { _ = try MarkdownReaderModeDecision.choose(.adaptive, bytes: lineOver, loadedID: "x", activeID: "x", cancelled: false); throw Failed() }
        catch MarkdownPreview.Failure.bounds { }
        print("MARKDOWN_EXACT_ADAPTIVE_ROWS_ONLY_OK")
    }
}
