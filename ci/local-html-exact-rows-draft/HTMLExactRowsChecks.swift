import Foundation

// Pure adaptive row bytes and exact parser caps; no files or rendering engine.
@main struct HTMLExactRowsChecks {
    static func html(_ body: String) -> String { "<html><body>" + body + "</body></html>" }
    static func rows(_ raw: String) throws -> [LocalHTMLPreview.Row] {
        let bytes = Data(raw.utf8)
        guard case .source(let source) = try LocalHTMLPreview.prepare(bytes),
              source.utf8.elementsEqual(bytes),
              case .adaptive(let rows) = try LocalHTMLPreview.prepare(bytes, mode:.adaptive)
        else { preconditionFailure("source or representation mismatch") }
        return rows
    }
    static func check(_ raw: String, _ expected: [(String,Int?)]) throws {
        let actual = try rows(raw)
        precondition(actual.count == expected.count)
        for (row, want) in zip(actual,expected) {
            precondition(row.heading == want.1 && row.text.utf8.elementsEqual(want.0.utf8))
        }
    }
    static func bounds(_ raw: String) throws {
        do {
            _ = try rows(raw)
            preconditionFailure("unexpected bound acceptance")
        } catch LocalHTMLPreview.Failure.bounds {
            guard case .source(let literal) = try LocalHTMLPreview.initial(Data(raw.utf8),adaptive:true),
                  literal.utf8.elementsEqual(raw.utf8)
            else { preconditionFailure("fallback changed original") }
        }
    }
    static func main() throws {
        let nfc = "caf\u{e9}", nfd = "cafe\u{301}"
        precondition(nfc == nfd && !nfc.utf8.elementsEqual(nfd.utf8))
        try check(html("<h2>" + nfc + "<span>cafe</span><em>\u{301}</em>&amp;lt;</h2><p>" +
                       nfd + "&nbsp;" + nfc + "</p>"),
                  [(nfc+nfd+"&lt;",2),(nfd+" "+nfc,nil)])
        let maxNested = String(repeating:"<div>",count:30) + "x" +
                        String(repeating:"</div>",count:30)
        try check(html(maxNested),[("x",nil)])
        try bounds(html("<div>"+maxNested+"</div>"))
        let exactRows = String(repeating:"<p>x</p>",count:LocalHTMLPreview.maxRows)
        let all = try rows(html(exactRows))
        precondition(all.count == LocalHTMLPreview.maxRows &&
                     all.allSatisfy({ $0.heading == nil && $0.text.utf8.elementsEqual("x".utf8) }))
        try bounds(html(exactRows+"<p>x</p>"))
        print("HTML_EXACT_ADAPTIVE_ROWS_ONLY_OK")
    }
}
