import Foundation

@main struct ContinuousPairLexicalFixture {
    typealias S = StrictReadingRecordJSON
    static func main() throws {
        let key = "reader.sample.mist"
        let pages = LibraryText.harbor.pages
        let body = ContinuousText(pages)
        let oldOffset = body.starts[0] + 2
        let nextOffset = body.starts[1] + 3
        let oldMark = body.mark(at: oldOffset, edition: key)!
        let encoder = JSONEncoder()
        encoder.outputFormatting = [.prettyPrinted, .sortedKeys]
        let oldData = try encoder.encode(oldMark)
        let prefix = #" { "pa\u0067e":0,"bookmarks":[2,0],"visited":[1,0],"continuous":true,"flow\u0050osition":"#
        let suffix = #", "flowPoints":24,"annotations":{"0":{"text":"旧 e\u0301","important":true,"quote":"原文","evidenceTerms":[]}} }  "#
        func input(_ mark: Data) -> Data {
            Data((prefix + "\"" + mark.base64EncodedString() + "\"" + suffix).utf8)
        }
        let raw = input(oldData)
        let noChange = try S.proposeContinuousPair(in: raw, key: key, pages: pages, acceptedOffset: oldOffset)
        precondition(noChange == .unchanged)
        guard case .replacement(let next) = try S.proposeContinuousPair(in: raw, key: key, pages: pages, acceptedOffset: nextOffset)
        else { preconditionFailure() }
        let expectedPrefix = prefix.replacingOccurrences(of: #"":0,"bookmarks""#, with: #"":1,"bookmarks""#)
        precondition(next.prefix(Data(expectedPrefix.utf8).count) == Data(expectedPrefix.utf8))
        precondition(next.suffix(Data(suffix.utf8).count) == Data(suffix.utf8))
        let decoded = try S.readingRecord(from: next)
        let mark = try JSONDecoder().decode(PassageLocation.self, from: decoded.flowPosition!)
        precondition(decoded.page == 1 && mark.offset == nextOffset && body.locate(mark, edition: key) == nextOffset)
        precondition(decoded.notes[0]?.text.utf8.elementsEqual("旧 e\u{301}".utf8) == true &&
                     decoded.notes[0]?.evidenceTerms?.isEmpty == true &&
                     decoded.bookmarks == [0,2] && decoded.seen == [0,1] && decoded.flowPoints == 24)
        precondition(mark.edition == key && mark.chapter == "continuous" && mark.revision == "1")
        let same = try S.proposeContinuousPair(in: next, key: key, pages: pages, acceptedOffset: nextOffset)
        precondition(same == .unchanged)
        guard case .replacement(let local) = try S.proposeContinuousPair(in: raw, key: key, pages: pages, acceptedOffset: oldOffset + 1)
        else { preconditionFailure() }
        precondition(local.prefix(Data(prefix.utf8).count) == Data(prefix.utf8))
        precondition(local.suffix(Data(suffix.utf8).count) == Data(suffix.utf8))
        func reject(_ data: Data? = nil, _ edition: String? = nil, _ source: [String]? = nil,
                    _ offset: Int? = nil) {
            do {
                _ = try S.proposeContinuousPair(in: data ?? raw, key: edition ?? key,
                                                pages: source ?? pages, acceptedOffset: offset ?? nextOffset)
                preconditionFailure("expected rejection")
            } catch {}
        }
        var altered = pages
        altered[1] += "异"
        reject(raw, key, altered)
        reject(raw, "reader.sample.river", pages)
        reject(raw, key, pages, pages[0].utf16.count)
        reject(raw, key, pages, pages[0].utf16.count + 1)
        reject(raw, key, pages, -1)
        reject(raw, key, pages, body.text.utf16.count)
        reject(Data(#"{"page":0,"bookmarks":[],"continuous":true}"#.utf8))
        reject(Data(#"{"page":0,"bookmarks":[],"continuous":true,"flowPosition":null}"#.utf8))
        var alias = try JSONSerialization.jsonObject(with: oldData) as! [String:Any]
        alias["offset"] = oldOffset + 1
        let shifted = try JSONSerialization.data(withJSONObject: alias)
        let stale = try JSONDecoder().decode(PassageLocation.self, from: shifted)
        precondition(body.locate(stale, edition: key) == oldOffset) // permissive fallback is not authority
        reject(input(shifted))
        precondition(raw == input(oldData))
        print("E02_CONTINUOUS_EXISTING_PAIR_LEXICAL_FIXTURE_OK")
    }
}
