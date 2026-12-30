import Foundation

// Standalone dormant fixture for both strict lexical helper and exact
// byte-preserving visit wrapper. No owner/store/app/CI or native execution.
@main
struct BundledFixedPageLexicalVisitedFixtures {
    typealias T = BundledFixedPageVisitTransition

    static func data(_ value: String) -> Data { Data(value.utf8) }

    static func main() throws {
        let owner = UUID(), presentation = UUID(), generation = UUID()
        func context(source: Data = Data([1,2,3]), anchor: Int = 1, spread: Bool = true) -> T.Context {
            T.Context(readerOwnerID: owner, presentationID: presentation,
                      windowGeneration: generation, key: "reader.sample.mist",
                      editionIdentity: "sample", sourceIdentity: source,
                      pageCount: 3, anchor: anchor, spread: spread)
        }
        let c = context()
        let rawText = #"  { "page":1, "bookmarks":[2,0], "vis\u0069ted" : [2,0  ], "continuous":false, "flowPosition":"AQI=", "flowPoints":24, "annotations":{"0":{"text":"新 visited [2,0]","important":true,"quote":"e\u0301","evidenceTerms":["灯塔","灯塔"],"capturedRevision":"legacy"},"2":{"text":"乙","important":false,"quote":"邻页","subject":"","evidenceTerms":[]}}, "extracts":[{"index":2,"text":"旁文","terms":["旁文"]}] }  "#
        let raw = data(rawText)
        let expectedText = rawText.replacingOccurrences(of: #" [2,0  ],"#, with: #" [2,0  ,1],"#)
        let expected = data(expectedText)
        // Exact decoded root escaped key; old order 2,0 and spaces before
        // close remain byte-identical. Nested string "visited [2,0]" untouched.
        let direct = try StrictReadingRecordJSON.proposeFixedVisitedAppend(in: raw, count: 3, expected: 1, spread: true)
        precondition(direct == .replacement(expected))
        precondition(T.propose(captured: c, current: c, latestData: raw) == .proposedReplacement(expected))
        let readback = try StrictReadingRecordJSON.readingRecord(from: expected)
        precondition(readback.seen == [0,1,2] && readback.page == 1 && readback.bookmarks == [0,2])
        precondition(readback.flowPosition == Data([1,2]) && readback.flowPoints == 24 && readback.continuous == false)
        precondition(readback.notes[0]?.text == "新 visited [2,0]" &&
                     readback.notes[0]?.quote.utf8.elementsEqual("e\u{0301}".utf8) == true)
        precondition(readback.notes[0]?.evidenceTerms == ["灯塔","灯塔"] &&
                     readback.notes[0]?.capturedRevision == "legacy")
        precondition(readback.notes[2]?.subject?.isEmpty == true && readback.notes[2]?.evidenceTerms?.isEmpty == true)
        precondition(readback.extracts?.first?.text == "旁文")
        precondition(T.propose(captured: c, current: c, latestData: expected) == .unchanged)
        let noChange = try StrictReadingRecordJSON.proposeFixedVisitedAppend(in: expected, count: 3, expected: 1, spread: true)
        precondition(noChange == .unchanged)

        // Existing empty array is unambiguous. No inserted comma before first
        // integer. Both leaves appended in visible order; final odd spread
        // appends only its real last leaf.
        let empty = #"{"page":1,"bookmarks":[],"visited":[]}"#
        let both = #"{"page":1,"bookmarks":[],"visited":[0,1]}"#
        precondition(T.propose(captured: c, current: c, latestData: data(empty)) == .proposedReplacement(data(both)))
        let single = context(spread: false)
        let one = #"{"page":1,"bookmarks":[],"visited":[1]}"#
        precondition(T.propose(captured: single, current: single, latestData: data(empty)) == .proposedReplacement(data(one)))
        let tail = context(anchor: 2)
        let tailRaw = #"{"page":2,"visited":[1,0],"bookmarks":[]}"#
        let tailExpected = #"{"page":2,"visited":[1,0,2],"bookmarks":[]}"#
        precondition(T.propose(captured: tail, current: tail, latestData: data(tailRaw)) == .proposedReplacement(data(tailExpected)))

        // Missing member is deliberately unsupported; no synthesized object
        // insertion, no lenient/default reconstruction. Explicit null,
        // duplicate root key/set member and malformed/out-of-range rejected.
        let absent = #"{"page":1,"bookmarks":[]}"#
        precondition(T.propose(captured: c, current: c, latestData: data(absent)) == .rejected(.unsupportedMissingVisited))
        do {
            _ = try StrictReadingRecordJSON.proposeFixedVisitedAppend(in: data(absent), count: 3, expected: 1, spread: true)
            preconditionFailure("must reject absent member")
        } catch StrictReadingRecordJSON.FixedVisitedFailure.absentVisited {
            // Expected.
        }
        let invalid = [
            #"{"page":1,"bookmarks":[],"visited":null}"#,
            #"{"page":1,"bookmarks":[],"visited":[0],"vis\u0069ted":[1]}"#,
            #"{"page":1,"bookmarks":[],"visited":[0,0]}"#,
            #"{"page":1,"bookmarks":[],"visited":[false]}"#,
            #"{"page":1,"bookmarks":[],"visited":[1.0]}"#,
            #"{"page":1,"bookmarks":[],"visited":[01]}"#,
            #"{"page":1,"bookmarks":[],"visited":[-0]}"#
        ]
        for bad in invalid {
            precondition(T.propose(captured: c, current: c, latestData: data(bad)) == .rejected(.inadmissibleRecord))
        }
        for value in ["-1","3"] {
            let bad = "{\"page\":1,\"bookmarks\":[],\"visited\":[\(value)]}"
            precondition(T.propose(captured: c, current: c, latestData: data(bad)) == .rejected(.invalidBounds))
        }
        // The existing strict Parser consumes whitespace after '[' and
        // admits a whitespace-only empty array. Preserve that original space.
        let whitespaceEmpty = #"{"page":1,"bookmarks":[],"visited":[ ]}"#
        let whitespaceExpected = #"{"page":1,"bookmarks":[],"visited":[ 0,1]}"#
        let whitespaceDirect = try StrictReadingRecordJSON.proposeFixedVisitedAppend(
            in: data(whitespaceEmpty), count: 3, expected: 1, spread: true)
        precondition(whitespaceDirect == .replacement(data(whitespaceExpected)))
        precondition(T.propose(captured: c, current: c, latestData: data(whitespaceEmpty)) == .proposedReplacement(data(whitespaceExpected)))

        // Wrapper remains exact current-view gated; direct byte helper is not
        // owner authority. Reject stale source/commit before lexical update.
        precondition(T.propose(captured: c, current: context(source: Data([9])),
                               latestData: raw) == .rejected(.staleContext))
        precondition(T.propose(captured: c, current: c,
                               latestData: data(tailRaw)) == .rejected(.stalePage))
        precondition(raw == data(rawText))
        print("E02_BUNDLED_FIXED_PAGE_LEXICAL_VISITED_SOURCE_FIXTURE_OK")
    }
}
