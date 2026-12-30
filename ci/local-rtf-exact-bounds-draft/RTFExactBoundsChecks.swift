import Foundation
@main struct RTFExactBoundsChecks {
    enum Failure: Error { case refused }
    static func require(_ ok: Bool) throws { guard ok else { throw Failure.refused } }
    static func doc(_ body: String, suffix: String = "") -> Data {
        Data(("{\\rtf1\\ansi\\ansicpg1252\\uc1 " + body + "}" + suffix).utf8)
    }
    static func rows(_ bytes: Data, _ expected: [String]) throws {
        let got = try LocalRTFPreview.adaptive(bytes)
        try require(got.count == expected.count)
        for (a,b) in zip(got, expected) { try require(a.utf8.elementsEqual(b.utf8)) }
    }
    static func adaptiveOverflow(_ bytes: Data) throws {
        do { _ = try LocalRTFPreview.adaptive(bytes); throw Failure.refused }
        catch LocalRTFPreview.Fault.bounds { }
        guard case .literal(let text) = try LocalRTFPreview.initial(bytes, requestedAdaptive: true) else { throw Failure.refused }
        try require(text.utf8.elementsEqual(bytes))
    }
    static func main() throws {
        let nfc = "\u{00e9}", nfd = "e\u{0301}"
        try require(nfc == nfd && !nfc.utf8.elementsEqual(nfd.utf8))
        let exact = doc("\\u233?\\par e\\u769?\\par \\u233?e\\u769? \r\n", suffix: " \t\r\n")
        try rows(exact, [nfc, nfd, nfc+nfd+" "])
        let literal = try LocalRTFPreview.source(exact)
        try require(literal.utf8.elementsEqual(exact))
        try rows(doc(String(repeating:"{",count:31)+"x"+String(repeating:"}",count:31)), ["x"])
        try adaptiveOverflow(doc(String(repeating:"{",count:32)+"x"+String(repeating:"}",count:32)))
        try rows(doc(String(repeating:"\\par ",count:19_999)+"x"), Array(repeating:"",count:19_999)+["x"])
        try adaptiveOverflow(doc(String(repeating:"\\par ",count:20_000)+"x"))
        try rows(doc(String(repeating:"x",count:99_999)), [String(repeating:"x",count:99_999)])
        try adaptiveOverflow(doc(String(repeating:"x",count:100_000)))
        let cap = Data(repeating:65,count:LocalRTFPreview.byteCap)
        let capLiteral = try LocalRTFPreview.source(cap)
        try require(capLiteral.utf8.elementsEqual(cap))
        do { _ = try LocalRTFPreview.source(cap + Data([65])); throw Failure.refused }
        catch LocalRTFPreview.Fault.oversized { }
        print("RTF_EXACT_ADAPTIVE_BOUNDS_ONLY_OK")
    }
}
