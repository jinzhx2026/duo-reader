import Foundation

@main struct PDFCountPremiseChecks {
    typealias P = PDFShelfMarkProjection
    enum Failure: Error { case refused }
    static func main() throws {
        let digest = String(repeating: "a", count: 64)
        var record = ReadingRecord(page: 1)
        record.visit(ReadingWindow(count: 4, spread: false, anchor: 1))
        let raw = try JSONEncoder().encode(record)
        let side = Data("{\"page\":1,\"reflow\":false,\"points\":20}".utf8)
        let admitted = try IsolatedPDFPairEnvelope.admit(primary: raw, sidecar: side,
            expectedDigest: digest, pageCount: 4, lineCount: nil)
        let frame = try admitted.frame()
        func check(_ count: Int, _ expected: P.Result) throws {
            let result = P.project(admitted: admitted, currentFrame: frame,
                expectedDigest: digest, pageCount: count, lineCount: nil)
            guard result == expected, try admitted.frame() == frame else { throw Failure.refused }
        }
        func position(_ count: Int) -> P.Result {
            .positioned(.init(mark: .visited, position: 1 - 2 * Float(1) / Float(count - 1)))
        }
        try check(4, position(4))
        try check(2, position(2))
        try check(8, position(8))
        try check(1, .hold)
        print("PDF_COUNT_PREMISE_PRIOR_SCOPE_ONLY_OK")
    }
}
