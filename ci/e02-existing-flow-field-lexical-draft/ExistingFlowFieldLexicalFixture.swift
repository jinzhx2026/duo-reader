import Foundation

@main struct ExistingFlowFieldLexicalFixture {
    typealias S = StrictReadingRecordJSON
    static func main() throws {
        let key = "reader.sample.mist", pages = LibraryText.harbor.pages
        let body = ContinuousText(pages)
        let offset = body.starts[1] + 3
        let mark = body.mark(at: offset, edition: key)!
        let encoder = JSONEncoder()
        encoder.outputFormatting = [.prettyPrinted, .sortedKeys]
        let flow = try encoder.encode(mark)
        let first = #" { "page":1,"bookmarks":[2,0],"visited":[1,0], "#
        let mode = #""cont\u0069nuous" : true"#
        let space = "  "
        let flowFields = #" "flowPosition":""# + flow.base64EncodedString() +
            #"","fl\u006fwPoints":20,"annotations":{"0":{"text":"旧 e\u0301","important":true,"quote":"原文","evidenceTerms":[]}} "#
        let end = "}  "
        func bytes(_ s: String) -> Data { Data(s.utf8) }
        let raw = bytes(first + mode + space + "," + flowFields + end)
        let before = try S.readingRecord(from: raw)
        precondition(before.page == 1 && before.continuous == true && before.flowPoints == 20)
        func run(_ intent: S.ExistingFlowIntent, _ input: Data? = nil) throws -> S.ContinuousPairProposal {
            try S.proposeExistingFlowField(in: input ?? raw, key: key, pages: pages, intent: intent)
        }
        func changed(_ intent: S.ExistingFlowIntent, _ input: Data? = nil) throws -> Data {
            guard case .replacement(let data) = try run(intent, input) else { preconditionFailure() }
            return data
        }
        let same = try run(.points(20))
        precondition(same == .unchanged)
        let points = try changed(.points(24))
        let expectedPoints = bytes(first + mode + space + "," +
            flowFields.replacingOccurrences(of: #""fl\u006fwPoints":20"#, with: #""fl\u006fwPoints":24"#) + end)
        precondition(points == expectedPoints)
        let falseMode = try changed(.leaveWithFalse)
        let expectedFalse = bytes(first + mode.replacingOccurrences(of: "true", with: "false") + space + "," + flowFields + end)
        precondition(falseMode == expectedFalse)
        let absentMode = try changed(.leaveWithAbsentMode)
        precondition(absentMode == bytes(first + space + flowFields + end))
        let falseRecord = try S.readingRecord(from: falseMode)
        let absentRecord = try S.readingRecord(from: absentMode)
        let pointRecord = try S.readingRecord(from: points)
        precondition(falseRecord.continuous == false && absentRecord.continuous == nil &&
                     pointRecord.continuous == true && pointRecord.flowPoints == 24)
        for r in [falseRecord, absentRecord, pointRecord] {
            precondition(r.page == 1 && r.flowPosition == flow && r.bookmarks == [0,2] &&
                         r.seen == [0,1] && r.notes[0]?.text.utf8.elementsEqual("旧 e\u{301}".utf8) == true)
            let previous = try JSONDecoder().decode(PassageLocation.self, from: r.flowPosition!)
            precondition(previous.offset == offset && body.locate(previous, edition: key) == offset)
        }

        // Last member removal takes previous comma; first member takes next.
        let lastPrefix = #"{"page":1,"bookmarks":[],"flowPosition":""# + flow.base64EncodedString() + "\"  "
        let last = bytes(lastPrefix + ", " + mode + space + end)
        let lastOut = try changed(.leaveWithAbsentMode, last)
        precondition(lastOut == bytes(lastPrefix + " " + space + end))
        let firstTail = #""page":1,"bookmarks":[],"flowPosition":""# + flow.base64EncodedString() + "\" }"
        let firstRaw = bytes("{" + mode + space + ", " + firstTail)
        let firstOut = try changed(.leaveWithAbsentMode, firstRaw)
        precondition(firstOut == bytes("{" + space + " " + firstTail))

        func reject(_ intent: S.ExistingFlowIntent, _ input: Data? = nil) {
            do { _ = try run(intent, input); preconditionFailure("expected rejection") }
            catch {}
        }
        reject(.points(15))
        reject(.points(29))
        reject(.points(24), falseMode)
        reject(.points(24), absentMode)
        reject(.leaveWithFalse, absentMode)
        reject(.points(24), bytes(lastPrefix + ", " + mode + space + end)) // no existing points
        reject(.points(24), bytes(first + mode + space + "," +
            flowFields.replacingOccurrences(of: #""fl\u006fwPoints":20"#, with: #""fl\u006fwPoints":null"#) + end))
        precondition(raw == bytes(first + mode + space + "," + flowFields + end))
        print("E02_EXISTING_FLOW_FIELD_LEXICAL_FIXTURE_OK")
    }
}
