import Foundation

// Future standalone Apple-host fixture. Not yet compiled. The shape mirrors
// the exact stock PDFVolume.Anchor; it does not access the actual app type.
@main
struct PDFAnchorLexicalFixtures {
    struct FixtureAnchor: Codable {
        var page = 0
        var reflow = false
        var line: Int?
        var points = 20
    }

    static func accepted(_ raw: Data, page: Int, mode: Bool, line: Int?, points: Int) throws {
        let x = try StrictReadingRecordJSON.pdfAnchorFields(from: raw)
        precondition(x.page == page && x.reflow == mode && x.line == line && x.points == points)
    }

    static func denied(_ raw: Data, _ name: String) {
        do {
            _ = try StrictReadingRecordJSON.pdfAnchorFields(from: raw)
            fatalError("Unexpected acceptance: " + name)
        } catch {
            // Any strict failure is acceptable; this is admission, not repair.
        }
    }

    static func main() throws {
        try accepted(Data(#"{"page":2,"reflow":false,"points":22}"#.utf8), page: 2, mode: false, line: nil, points: 22)
        try accepted(Data(#"{"page":1,"reflow":true,"points":26}"#.utf8), page: 1, mode: true, line: nil, points: 26)
        try accepted(Data(#"{"line":2,"points":21,"reflow":false,"page":1}"#.utf8), page: 1, mode: false, line: 2, points: 21)
        try accepted(Data(#"{"\u0070age":0,"reflow":true,"points":20}"#.utf8), page: 0, mode: true, line: nil, points: 20)
        let nilLine = try JSONEncoder().encode(FixtureAnchor(page: 1, reflow: false, line: nil, points: 22))
        try accepted(nilLine, page: 1, mode: false, line: nil, points: 22)
        let hasLine = try JSONEncoder().encode(FixtureAnchor(page: 0, reflow: true, line: 3, points: 26))
        try accepted(hasLine, page: 0, mode: true, line: 3, points: 26)

        let negatives: [(String, String)] = [
            ("duplicate", #"{"page":0,"page":1,"reflow":true,"points":20}"#),
            ("escaped duplicate", #"{"page":0,"\u0070age":1,"reflow":false,"points":20}"#),
            ("duplicate line", #"{"page":0,"reflow":false,"points":20,"line":1,"line":2}"#),
            ("unknown", #"{"page":0,"reflow":true,"points":20,"extra":1}"#),
            ("nested unknown", #"{"page":0,"reflow":true,"points":20,"extra":{"x":1,"x":2}}"#),
            ("null line", #"{"page":0,"reflow":true,"points":20,"line":null}"#),
            ("missing required", #"{"page":0,"reflow":true,"line":2}"#),
            ("bool page", #"{"page":true,"reflow":false,"points":20}"#),
            ("int mode", #"{"page":0,"reflow":0,"points":20}"#),
            ("bool font", #"{"page":0,"reflow":true,"points":true}"#),
            ("bool line", #"{"page":0,"reflow":true,"points":20,"line":false}"#),
            ("decimal", #"{"page":0.0,"reflow":true,"points":20}"#),
            ("exponent", #"{"page":0,"reflow":true,"points":2e1}"#),
            ("negative zero", #"{"page":-0,"reflow":true,"points":20}"#),
            ("overflow", #"{"page":9223372036854775808,"reflow":true,"points":20}"#),
            ("leading zero", #"{"page":01,"reflow":true,"points":20}"#),
            ("trailing", #"{"page":0,"reflow":true,"points":20}true"#),
            ("invalid surrogate", #"{"page":0,"reflow":true,"points":20,"\uD800":2}"#),
            ("wrong root", #"[0,true,20]"#),
            ("extra comma", #"{"page":0,"reflow":true,"points":20,}"#),
        ]
        for (name, data) in negatives { denied(Data(data.utf8), name) }
        // Deliberately malformed raw UTF8, decoded before any dictionary view.
        for (name, bytes) in [("overlong", [UInt8(0xc0), 0xaf]),
                              ("surrogate", [UInt8(0xed), 0xa0, 0x80]),
                              ("above maximum", [UInt8(0xf4), 0x90, 0x80, 0x80])] {
            var raw = Data(#"{"#.utf8)
            raw.append(0x22)
            raw.append(contentsOf: bytes)
            raw.append(contentsOf: Data(#"":0,"page":0,"reflow":false,"points":20}"#.utf8))
            denied(raw, name)
        }
        denied(Data(repeating: 0x20, count: (16 << 10) + 1), "oversize")
        print("30 strict PDF lexical fixtures passed; no actual app/PDFKit/UserDefaults")
    }
}
