import Foundation

// Pure admission-only fixture, no private store or process harness.
@main struct PDFPairPrimaryRangeFixtures {
    static let digest = "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
    static let anchor = Data(#"{"page":0,"reflow":false,"points":22}"#.utf8)
    static func admit(_ text: String) throws -> IsolatedPDFPairEnvelope {
        try IsolatedPDFPairEnvelope.admit(primary: Data(text.utf8), sidecar: anchor,
                                           expectedDigest: digest, pageCount: 3, lineCount: nil)
    }
    static func denyBounds(_ text: String) throws {
        do {
            _ = try admit(text)
            preconditionFailure("unexpected primary range acceptance")
        } catch IsolatedPDFPairEnvelope.Fault.bounds {
            return
        } catch {
            throw error
        }
    }
    static func main() throws {
        let legacy = #"{"page":0,"bookmarks":[2,0],"visited":[0,2]}"#
        let bounded = #"{"page":0,"bookmarks":[2],"visited":[0,2],"annotations":{"2":{"text":"note","important":false,"quote":"line"}},"paragraphCount":3,"extracts":[{"index":0,"text":"a","terms":[]},{"index":2,"text":"b","terms":[]}]}"#
        let first = try admit(legacy)
        let second = try admit(bounded)
        precondition(first.primary == Data(legacy.utf8) && second.primary == Data(bounded.utf8))
        let bad = [
            #"{"page":0,"bookmarks":[3]}"#,
            #"{"page":0,"bookmarks":[-1]}"#,
            #"{"page":0,"bookmarks":[],"visited":[3]}"#,
            #"{"page":0,"bookmarks":[],"visited":[-1]}"#,
            #"{"page":0,"bookmarks":[],"annotations":{"3":{"text":"note","important":false,"quote":"line"}}}"#,
            #"{"page":0,"bookmarks":[],"annotations":{"-1":{"text":"note","important":false,"quote":"line"}}}"#,
            #"{"page":0,"bookmarks":[],"paragraphCount":2}"#,
            #"{"page":0,"bookmarks":[],"paragraphCount":-1}"#,
            #"{"page":0,"bookmarks":[],"paragraphCount":3,"extracts":[{"index":3,"text":"a","terms":[]}]}"#,
            #"{"page":0,"bookmarks":[],"paragraphCount":3,"extracts":[{"index":-1,"text":"a","terms":[]}]}"#,
            #"{"page":0,"bookmarks":[],"paragraphCount":3,"extracts":[{"index":1,"text":"a","terms":[]},{"index":1,"text":"b","terms":[]}]}"#
        ]
        for text in bad { try denyBounds(text) }
        print("PDF_PAIR_PRIMARY_RANGE_ADMISSION_ONLY_OK")
    }
}
