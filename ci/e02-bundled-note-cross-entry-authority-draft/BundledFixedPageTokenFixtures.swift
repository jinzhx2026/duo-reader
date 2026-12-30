import Foundation

// Actual selected codec/helper fixture. No store/owner/UI or writes.
@main
struct BundledFixedPageTokenFixtures {
    static func reject(_ raw: String, count: Int = 11, expected: Int = 9, target: Int = 10) {
        do {
            _ = try StrictReadingRecordJSON.proposeFixedPageToken(in: Data(raw.utf8),
                count: count, expected: expected, target: target)
            preconditionFailure("unexpected proposal")
        } catch { }
    }

    static func main() throws {
        typealias S = StrictReadingRecordJSON
        let left = #" { "bookmarks" : [8,0], "annotations" : {"9":{"quote":"e\u0301 nested \"page\":9","text":"甲","important":true,"subject":"","evidenceTerms":[]}}, "\u0070age" : "#
        let right = #" , "visited" : [9,2], "savedPassages" : [], "extracts" : [], "flowPosition":"AQI=", "flowPoints":24, "continuous":false } "#
        let rawText = left + "9" + right
        let raw = Data(rawText.utf8)
        let initial = try S.readingRecord(from: raw)
        precondition(initial.page == 9 && initial.notes[9]?.text == "甲")
        guard case .replacement(let replacement) = try S.proposeFixedPageToken(
            in: raw, count: 11, expected: 9, target: 10) else { preconditionFailure("no page proposal") }
        precondition(replacement == Data((left + "10" + right).utf8))
        let result = try S.readingRecord(from: replacement)
        var expected = initial
        expected.page = 10
        precondition(result == expected)
        precondition(result.notes[9]?.quote.utf8.elementsEqual("e\u{0301} nested \"page\":9".utf8) == true)
        precondition(result.flowPosition == Data([1,2]) && result.flowPoints == 24)
        let noOp = try S.proposeFixedPageToken(in: raw, count: 11, expected: 9, target: 9)
        precondition(noOp == .unchanged)
        let replacementNoOp = try S.proposeFixedPageToken(in: replacement, count: 11, expected: 10, target: 10)
        precondition(replacementNoOp == .unchanged)
        precondition(raw == Data(rawText.utf8))
        reject(rawText, expected: 8)
        reject(rawText, target: 11)
        reject(rawText, count: 0)
        reject(rawText.replacingOccurrences(of: #""continuous":false"#, with: #""continuous":true"#))
        reject(rawText.replacingOccurrences(of: #""continuous":false"#, with: #""continuous":null"#))
        reject(rawText.replacingOccurrences(of: #""continuous":false"#, with: #""continuous":false,"future":0"#))
        reject(rawText.replacingOccurrences(of: #""continuous":false"#, with: #""continuous":false,"paragraphCount":11"#))
        reject(rawText.replacingOccurrences(of: #""continuous":false"#, with: #""continuous":false,"page":9"#))
        reject(rawText.replacingOccurrences(of: #" "\u0070age" : 9"#, with: #" "\u0070age" : 9.0"#))
        reject(rawText.replacingOccurrences(of: #""subject":"""#, with: #""subject":null"#))
        reject(rawText.replacingOccurrences(of: #""subject":"""#, with: #""subject":"","unknown":0"#))
        reject(rawText.replacingOccurrences(of: "[8,0]", with: "[8,8]"))
        reject(rawText.replacingOccurrences(of: "[8,0]", with: "[11,0]"))
        print("E02_BUNDLED_FIXED_PAGE_TOKEN_SOURCE_FIXTURE_OK")
    }
}
