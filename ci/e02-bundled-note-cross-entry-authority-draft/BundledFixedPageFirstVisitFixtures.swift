import Foundation

// Dormant source fixture only. No store/owner/native integration.
@main
struct BundledFixedPageFirstVisitFixtures {
    typealias T = BundledFixedPageVisitTransition
    static func data(_ s: String) -> Data { Data(s.utf8) }

    static func main() throws {
        let reader = UUID(), presentation = UUID(), window = UUID()
        func context(_ anchor: Int = 1, spread: Bool = true, epoch: UUID? = nil) -> T.Context {
            T.Context(readerOwnerID: reader, presentationID: presentation,
                      windowGeneration: epoch ?? window, key: "reader.sample.mist",
                      editionIdentity: "sample", sourceIdentity: Data([1,2,3]),
                      pageCount: 3, anchor: anchor, spread: spread)
        }
        let c = context()
        let prefix = #"  { "pa\u0067e":1,"bookmarks":[2,0],"flowPosition":"AQI=","flowPoints":24,"continuous":false,"annotations":{"0":{"text":"新 \"visited\" : [] }","important":true,"quote":"e\u0301","evidenceTerms":["灯塔","灯塔"],"capturedRevision":"old"}}  "#
        let suffix = "} \n\t"
        let raw = data(prefix + suffix)
        let expected = data(prefix + ",\"visited\":[0,1]" + suffix)
        let original = try StrictReadingRecordJSON.readingRecord(from: raw)
        precondition(original.seen.isEmpty)
        // Default remains the previously validated fail-closed path.
        precondition(T.propose(captured: c, current: c, latestData: raw) == .rejected(.unsupportedMissingVisited))
        let direct = try StrictReadingRecordJSON.proposeFixedVisitedAppend(
            in: raw, count: 3, expected: 1, spread: true, allowMissingVisited: true)
        precondition(direct == .replacement(expected))
        precondition(T.propose(captured: c, current: c, latestData: raw,
                               allowMissingVisited: true) == .proposedReplacement(expected))
        var typed = original
        typed.visit(ReadingWindow(count: 3, spread: true, anchor: 1))
        let admitted = try StrictReadingRecordJSON.readingRecord(from: expected)
        precondition(admitted == typed && admitted.seen == [0,1])
        precondition(expected.prefix(data(prefix).count) == data(prefix))
        precondition(expected.suffix(data(suffix).count) == data(suffix))
        precondition(admitted.notes[0]?.quote.utf8.elementsEqual("e\u{0301}".utf8) == true)
        precondition(admitted.notes[0]?.evidenceTerms == ["灯塔","灯塔"])
        precondition(T.propose(captured: c, current: c, latestData: expected,
                               allowMissingVisited: true) == .unchanged)
        let single = context(1, spread: false)
        let minimal = data(#"{"page":1,"bookmarks":[]}"#)
        precondition(T.propose(captured: single, current: single, latestData: minimal,
                               allowMissingVisited: true) == .proposedReplacement(data(#"{"page":1,"bookmarks":[],"visited":[1]}"#)))
        let tail = context(2)
        precondition(T.propose(captured: tail, current: tail, latestData: data(#"{"page":2,"bookmarks":[]}"#),
                               allowMissingVisited: true) == .proposedReplacement(data(#"{"page":2,"bookmarks":[],"visited":[2]}"#)))
        // Existing escaped member is still appended, never created twice.
        let existing = data(#"{"page":1,"bookmarks":[],"vis\u0069ted":[ ]}"#)
        precondition(T.propose(captured: c, current: c, latestData: existing,
                               allowMissingVisited: true) == .proposedReplacement(data(#"{"page":1,"bookmarks":[],"vis\u0069ted":[ 0,1]}"#)))
        for bad in [
            #"{"page":1,"bookmarks":[],"visited":null}"#,
            #"{"page":1,"bookmarks":[],"visited":[],"vis\u0069ted":[]}"#,
            #"{"page":1,"bookmarks":[],"visited":[0,0]}"#,
            #"{"page":1,"bookmarks":[],"unknown":"visited"}"#,
            #"{"page":1}"#,
            #"{"bookmarks":[]}"#,
            #"{}"#,
            #"{"page":1,"bookmarks":[],}"#,
        ] {
            precondition(T.propose(captured: c, current: c, latestData: data(bad),
                                   allowMissingVisited: true) == .rejected(.inadmissibleRecord))
        }
        precondition(T.propose(captured: c, current: c, latestData: data(#"{"page":1,"bookmarks":[],"continuous":true}"#),
                               allowMissingVisited: true) == .rejected(.incompatibleRecord))
        precondition(T.propose(captured: c, current: c, latestData: data(#"{"page":1,"bookmarks":[],"paragraphCount":3}"#),
                               allowMissingVisited: true) == .rejected(.incompatibleRecord))
        precondition(T.propose(captured: c, current: c, latestData: data(#"{"page":0,"bookmarks":[]}"#),
                               allowMissingVisited: true) == .rejected(.stalePage))
        precondition(T.propose(captured: c, current: context(1, epoch: UUID()), latestData: raw,
                               allowMissingVisited: true) == .rejected(.staleContext))
        precondition(raw == data(prefix + suffix))
        print("E02_BUNDLED_FIXED_PAGE_FIRST_VISIT_SOURCE_FIXTURE_OK")
    }
}
