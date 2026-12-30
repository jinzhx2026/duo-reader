import Foundation

// Pure source/lexeme byte checks, no IO or reconstruction of JSON objects.
@main struct JSONExactLexemeChecks {
    static func tokens(_ raw: String) throws -> [LocalJSONPreview.Row] {
        let bytes = Data(raw.utf8)
        guard case .source(let source) = try LocalJSONPreview.prepare(bytes),
              source.utf8.elementsEqual(bytes),
              case .adaptive(let rows) = try LocalJSONPreview.prepare(bytes, mode:.adaptive)
        else { preconditionFailure("preview mode or source mismatch") }
        return rows
    }
    static func check(_ raw: String, _ expected: [(Int, LocalJSONPreview.Kind, String)]) throws {
        let rows = try tokens(raw)
        precondition(rows.count == expected.count)
        for (row, want) in zip(rows, expected) {
            precondition(row.indent == want.0 && row.kind == want.1 &&
                         row.lexeme.utf8.elementsEqual(want.2.utf8))
        }
    }
    static func bounds(_ raw: String) throws {
        do {
            _ = try tokens(raw)
            preconditionFailure("unexpected token acceptance")
        } catch LocalJSONPreview.Failure.bounds {
            guard case .source(let source) = try LocalJSONPreview.initial(Data(raw.utf8), adaptive:true),
                  source.utf8.elementsEqual(raw.utf8)
            else { preconditionFailure("bound fallback changed original") }
        }
    }
    static func main() throws {
        let nfc = "caf\u{e9}", nfd = "cafe\u{301}"
        precondition(nfc == nfd && !nfc.utf8.elementsEqual(nfd.utf8))
        let q: (String) -> String = { "\"" + $0 + "\"" }
        // Canonically equal key spellings are allowed in separate objects, not one.
        let escaped = #""caf\u00e9""#
        let raw = "[ { " + q(nfc) + " : " + q(nfd) + " }, { " +
                  q(nfd) + " : " + q(nfc) + " }, " + escaped + " ]"
        try check(raw, [
            (0,.punctuation,"["),(1,.punctuation,"{"),
            (2,.key,q(nfc)),(2,.punctuation,":"),(2,.string,q(nfd)),
            (1,.punctuation,"}"),(1,.punctuation,","),
            (1,.punctuation,"{"),(2,.key,q(nfd)),(2,.punctuation,":"),
            (2,.string,q(nfc)),(1,.punctuation,"}"),(1,.punctuation,","),
            (1,.string,escaped),(0,.punctuation,"]")
        ])
        let cap = LocalJSONPreview.maxTokenBytes
        let validString = q(String(repeating:"x",count:cap-2))
        try check(validString, [(0,.string,validString)])
        try bounds(q(String(repeating:"x",count:cap-1)))
        let validNumber = String(repeating:"9",count:cap)
        try check(validNumber, [(0,.number,validNumber)])
        try bounds(validNumber + "9")
        print("JSON_EXACT_LEXEME_BOUNDS_ONLY_OK")
    }
}
