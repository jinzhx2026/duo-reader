import Foundation

@main struct ExplicitContinuousEntryLexicalFixture {
    typealias S = StrictReadingRecordJSON
    static func main() throws {
        let key = "reader.sample.mist", pages = LibraryText.harbor.pages
        let body = ContinuousText(pages)
        let currentPage = 1, start = body.starts[1]
        let encoder = JSONEncoder()
        encoder.outputFormatting = [.prettyPrinted,.sortedKeys]
        let retained = try encoder.encode(body.mark(at: start+3, edition: key)!)
        func bytes(_ s: String) -> Data { Data(s.utf8) }
        func propose(_ input: Data, points: Int?, current: Data? = nil,
                     edition: String? = nil, source: [String]? = nil) throws -> S.ContinuousPairProposal {
            try S.proposeExplicitContinuousEntry(openingRaw: input, currentRaw: current ?? input,
                                                  key: edition ?? key, pages: source ?? pages,
                                                  initialPoints: points)
        }
        func replacement(_ r: S.ContinuousPairProposal) -> Data {
            guard case .replacement(let d) = r else { preconditionFailure() }
            return d
        }
        let prefix = #"  { "pa\u0067e":1,"bookmarks":[2,0],"visited":[0,1],"annotations":{"0":{"text":"旧 e\u0301","important":true,"quote":"原文","evidenceTerms":[]}}  "#
        let suffix = "} \n"
        let raw = bytes(prefix+suffix)
        let initialized = replacement(try propose(raw, points: 24))
        precondition(initialized.prefix(bytes(prefix).count) == bytes(prefix))
        precondition(initialized.suffix(bytes(suffix).count) == bytes(suffix))
        let record = try S.readingRecord(from: initialized)
        let flow = try JSONDecoder().decode(PassageLocation.self, from: record.flowPosition!)
        precondition(record.page == currentPage && record.continuous == true && record.flowPoints == 24 &&
                     flow.sameStoredPin(body.mark(at: start, edition: key)!))
        precondition(record.bookmarks == [0,2] && record.seen == [0,1] &&
                     record.notes[0]?.text.utf8.elementsEqual("旧 e\u{301}".utf8) == true &&
                     record.notes[0]?.evidenceTerms?.isEmpty == true)
        let pair = try S.proposeContinuousPair(in: initialized, key: key, pages: pages, acceptedOffset: start)
        precondition(pair == .unchanged)

        // Existing valid mark and points stay byte-identical; only explicit
        // false mode token changes to true. No default point overwrite.
        let savedPart = #""flowPosition":""# + retained.base64EncodedString() + #"","flowPoints":22"#
        let existingPrefix = #"{"page":1,"bookmarks":[],"cont\u0069nuous" : "#
        let existingSuffix = ", " + savedPart + " }"
        let existing = bytes(existingPrefix+"false"+existingSuffix)
        let entered = replacement(try propose(existing, points: nil))
        precondition(entered == bytes(existingPrefix+"true"+existingSuffix))
        let reused = try S.readingRecord(from: entered)
        precondition(reused.page == currentPage && reused.flowPosition == retained && reused.flowPoints == 22)
        let reusedPair = try S.proposeContinuousPair(in: entered, key: key, pages: pages, acceptedOffset: start+3)
        precondition(reusedPair == .unchanged)

        // Missing flow only with existing false mode and explicit retained
        // points. Missing mode and points with retained flow is independent.
        let noFlowPrefix = #"{"page":1,"bookmarks":[],"continuous":false,"flowPoints":20 "#
        let noFlow = bytes(noFlowPrefix+"}")
        let noFlowResult = replacement(try propose(noFlow, points: nil))
        let noFlowRead = try S.readingRecord(from: noFlowResult)
        precondition(noFlowRead.page == currentPage && noFlowRead.continuous == true && noFlowRead.flowPoints == 20)
        precondition((try! JSONDecoder().decode(PassageLocation.self, from: noFlowRead.flowPosition!)).offset == start)
        let withoutPointsPrefix = #"{"page":1,"bookmarks":[],"flowPosition":""# + retained.base64EncodedString() + "\" "
        let withoutPoints = bytes(withoutPointsPrefix+"}")
        let withoutPointsResult = replacement(try propose(withoutPoints, points: 26))
        let withoutPointsRecord = try S.readingRecord(from: withoutPointsResult)
        precondition(withoutPointsRecord.continuous == true && withoutPointsRecord.flowPoints == 26 &&
                     withoutPointsRecord.flowPosition == retained && withoutPointsRecord.page == currentPage)
        precondition(withoutPointsResult.prefix(bytes(withoutPointsPrefix).count) == bytes(withoutPointsPrefix))

        func reject(_ input: Data, _ points: Int?, current: Data? = nil,
                    edition: String? = nil, source: [String]? = nil) {
            do {
                _ = try propose(input, points: points, current: current, edition: edition, source: source)
                preconditionFailure("expected hold")
            } catch {}
        }
        reject(raw,nil)
        reject(raw,15)
        reject(raw,29)
        reject(raw,24,current: bytes(" "+prefix+suffix))
        reject(raw,24,edition:"reader.sample.river")
        var changed = pages
        changed[0] += "异"
        reject(raw,24,source:changed)
        reject(existing,22)
        reject(initialized,nil)
        reject(bytes(#"{"page":1,"bookmarks":[],"continuous":null}"#),24)
        reject(bytes(#"{"page":1,"bookmarks":[],"flowPosition":null}"#),24)
        reject(bytes(#"{"page":1,"bookmarks":[],"flowPoints":null}"#),24)
        reject(bytes("{}"),24)
        // Stock continuous reader would start current original page when
        // its retained mark resolves elsewhere; this explicit entry holds.
        let foreignPage = try encoder.encode(body.mark(at: body.starts[0]+3, edition: key)!)
        let foreignPrefix = #"{"page":1,"bookmarks":[],"flowPosition":""# + foreignPage.base64EncodedString() + #""}"#
        let stale = try JSONDecoder().decode(PassageLocation.self, from: foreignPage)
        precondition(body.sourcePage(at: body.locate(stale, edition: key)!) == 0)
        reject(bytes(foreignPrefix),24)
        var shifted = try JSONSerialization.jsonObject(with: retained) as! [String:Any]
        shifted["offset"] = start+4
        let alias = try JSONSerialization.data(withJSONObject: shifted)
        let badMark = #"{"page":1,"bookmarks":[],"flowPosition":""# + alias.base64EncodedString() + #""}"#
        let staleOffset = try JSONDecoder().decode(PassageLocation.self, from: alias)
        precondition(body.locate(staleOffset, edition: key) == start+3)
        reject(bytes(badMark),24)
        precondition(raw == bytes(prefix+suffix))
        print("E02_EXPLICIT_CONTINUOUS_ENTRY_LEXICAL_FIXTURE_OK")
    }
}
