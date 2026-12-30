import Foundation

// Standalone dormant fixture, no write/store, actual owner, UI or native.
@main
struct BundledFixedPageVisitTransitionFixtures {
    typealias T = BundledFixedPageVisitTransition

    static func read(_ data: Data) throws -> ReadingRecord {
        try StrictReadingRecordJSON.readingRecord(from: data)
    }
    static func replacement(_ result: T.Outcome) -> Data {
        guard case .proposedReplacement(let bytes) = result
        else { preconditionFailure("expected pure visit replacement") }
        return bytes
    }

    static func main() throws {
        let owner = UUID(), presentation = UUID(), generation = UUID()
        func context(ownerID: UUID? = nil, presentationID: UUID? = nil, windowID: UUID? = nil,
                     key: String = "reader.sample.mist", edition: String = "edition e\u{0301}",
                     source: Data = Data([1,2,3]), count: Int = 3, anchor: Int = 1,
                     spread: Bool = true) -> T.Context {
            T.Context(readerOwnerID: ownerID ?? owner, presentationID: presentationID ?? presentation,
                      windowGeneration: windowID ?? generation, key: key, editionIdentity: edition,
                      sourceIdentity: source, pageCount: count, anchor: anchor, spread: spread)
        }

        let old = #"{"page":1,"bookmarks":[0],"visited":[0],"continuous":false,"flowPoints":24,"flowPosition":"AQI=","savedPassages":[{"edition":"reader.sample.mist","chapter":"continuous","revision":"1","offset":0,"quote":"e\u0301","before":"","after":"甲"}],"extracts":[{"index":2,"text":"旁文 e\u0301","terms":["旁文","e\u0301","旁文"],"capturedRevision":"old"}],"annotations":{"0":{"text":"旧","important":false,"quote":"灯塔 e\u0301","evidenceTerms":["灯塔","e\u0301"],"capturedRevision":"legacy"},"2":{"text":"乙","important":true,"quote":"河流 é","subject":"","evidenceTerms":[]}}}"#
        // Independent edit has updated the actual note after local Reader
        // captured its view. The old whole record is deliberately NOT an API
        // argument. Its only use here demonstrates the stale-note contrast.
        let fresh = old.replacingOccurrences(of: "\"text\":\"旧\",\"important\":false",
                                             with: "\"text\":\"新\",\"important\":true")
        let oldData = Data(old.utf8), raw = Data(fresh.utf8)
        let stale = try read(oldData), latest = try read(raw)
        precondition(stale.notes[0]?.text == "旧" && latest.notes[0]?.text == "新")
        let captured = context()
        let proposed = replacement(T.propose(captured: captured, current: captured, latestData: raw))
        let after = try read(proposed)
        precondition(after.page == 1 && after.seen == [0,1] && after.bookmarks == [0])
        precondition(after.notes[0]?.text == "新" && after.notes[0]?.important == true)
        precondition(after.notes[0]?.quote.utf8.elementsEqual("灯塔 e\u{0301}".utf8) == true)
        precondition(after.notes[0]?.evidenceTerms?.map { Array($0.utf8) } ==
                     [Array("灯塔".utf8), Array("e\u{0301}".utf8)])
        precondition(after.notes[0]?.subject == nil && after.notes[0]?.capturedRevision == "legacy")
        precondition(after.notes[2]?.text == "乙" && after.notes[2]?.subject?.isEmpty == true &&
                     after.notes[2]?.evidenceTerms?.isEmpty == true)
        precondition(after.continuous == false && after.flowPoints == 24 &&
                     after.flowPosition == Data([1,2]))
        precondition(after.passageBookmarks == latest.passageBookmarks &&
                     after.passageBookmarks[0].quote.utf8.elementsEqual("e\u{0301}".utf8))
        precondition(after.extracts?.first?.text.utf8.elementsEqual("旁文 e\u{0301}".utf8) == true &&
                     after.extracts?.first?.terms.map { Array($0.utf8) } ==
                        [Array("旁文".utf8), Array("e\u{0301}".utf8), Array("旁文".utf8)])
        precondition(after.extracts?.first?.capturedRevision == "old" &&
                     after.extracts?.first?.dwellRevision == nil)

        // A previously visited committed window produces no replacement bytes.
        precondition(T.propose(captured: captured, current: captured, latestData: proposed) == .unchanged)
        let single = context(spread: false)
        let singleAfter = try read(replacement(T.propose(captured: single, current: single, latestData: raw)))
        precondition(singleAfter.seen == [0,1] && singleAfter.page == 1)
        let tail = context(anchor: 2)
        let tailRaw = Data(fresh.replacingOccurrences(of: "\"page\":1", with: "\"page\":2").utf8)
        let tailAfter = try read(replacement(T.propose(captured: tail, current: tail, latestData: tailRaw)))
        precondition(tailAfter.seen == [0,2] && tailAfter.page == 2 && !tailAfter.seen.contains(3))

        // Identity / committed-window drift rejects before any proposal, even
        // records and canonical-equivalent key/edition values coincide.
        for current in [context(ownerID: UUID()), context(presentationID: UUID()),
                        context(windowID: UUID()), context(key: "reader.sample.other"),
                        context(edition: "edition \u{00E9}"), context(source: Data([1,2,4])),
                        context(count: 4), context(anchor: 2), context(spread: false)] {
            precondition(T.propose(captured: captured, current: current,
                                   latestData: raw) == .rejected(.staleContext))
        }
        precondition(T.propose(captured: captured, current: captured,
                               latestData: tailRaw) == .rejected(.stalePage))
        let invalidTarget = context(anchor: 3)
        precondition(T.propose(captured: invalidTarget, current: invalidTarget,
                               latestData: raw) == .rejected(.invalidContext))
        let wrongKey = context(key: "owned.book")
        precondition(T.propose(captured: wrongKey, current: wrongKey,
                               latestData: raw) == .rejected(.invalidContext))
        let wrongBounds = Data(fresh.replacingOccurrences(of: "\"2\":{", with: "\"3\":{").utf8)
        precondition(T.propose(captured: captured, current: captured,
                               latestData: wrongBounds) == .rejected(.invalidBounds))
        let flowing = Data(fresh.replacingOccurrences(of: "\"continuous\":false", with: "\"continuous\":true").utf8)
        let imported = Data(fresh.replacingOccurrences(of: "\"page\":1", with: "\"page\":1,\"paragraphCount\":3").utf8)
        for invalid in [flowing, imported] {
            precondition(T.propose(captured: captured, current: captured,
                                   latestData: invalid) == .rejected(.incompatibleRecord))
        }
        let duplicate = Data(fresh.replacingOccurrences(of: "\"page\":1", with: "\"page\":1,\"page\":1").utf8)
        precondition(T.propose(captured: captured, current: captured,
                               latestData: duplicate) == .rejected(.inadmissibleRecord))

        // ReadingWindow would overflow base+step on pathological caller input;
        // fail closed before calling visit even if strict record admitted.
        let extreme = context(count: Int.max, anchor: Int.max - 1)
        let extremeData = Data("{\"page\":\(Int.max - 1),\"bookmarks\":[]}".utf8)
        precondition(T.propose(captured: extreme, current: extreme,
                               latestData: extremeData) == .rejected(.invalidBounds))
        precondition(raw == Data(fresh.utf8) && oldData == Data(old.utf8))
        print("E02_BUNDLED_FIXED_PAGE_VISIT_TRANSITION_SOURCE_FIXTURE_OK")
    }
}
