import Foundation

@main
struct ContinuousPinIdentityFixtures {
    static func bytes(_ s: String) -> [UInt8] { Array(s.utf8) }
    static func seed(_ pins: [PassageLocation]) throws -> ReadingRecord {
        let raw = #"{"page":1,"bookmarks":[0,2],"visited":[0,1],"continuous":true,"flowPoints":24,"flowPosition":"AQI=","extracts":[{"index":2,"text":"其他","terms":["词"]}],"annotations":{"2":{"text":"保留","important":true,"quote":"另一段"}}}"#
        var data = try JSONSerialization.jsonObject(with: Data(raw.utf8)) as! [String: Any]
        data["savedPassages"] = try JSONSerialization.jsonObject(with: JSONEncoder().encode(pins))
        return try JSONDecoder().decode(ReadingRecord.self, from: JSONSerialization.data(withJSONObject: data))
    }
    static func unchanged(_ a: ReadingRecord, _ b: ReadingRecord) {
        precondition(a.page == b.page && a.bookmarks == b.bookmarks && a.seen == b.seen)
        precondition(a.flowPosition == b.flowPosition && a.flowPoints == b.flowPoints && a.continuous == b.continuous)
        precondition(a.paragraphCount == b.paragraphCount && a.notes == b.notes && a.extracts == b.extracts)
        precondition(b.notes[2]?.quote.utf8.elementsEqual("另一段".utf8) == true)
        precondition(b.extracts?.first?.text.utf8.elementsEqual("其他".utf8) == true)
    }
    static func main() throws {
        let key = "reader.sample.mist"
        let a = PassageLocation(edition: key, chapter: "continuous", revision: "1",
                                text: "e\u{0301}", selection: NSRange(location: 0, length: 2))!
        let b = PassageLocation(edition: key, chapter: "continuous", revision: "1",
                                text: "\u{00E9}", selection: NSRange(location: 0, length: 1))!
        precondition(a == b && bytes(a.quote) != bytes(b.quote))
        let initial = try seed([a,b])
        precondition(initial.passageBookmarks.count == 2)
        #if PIN_STOCK_WITNESS
        var old = initial
        old.removePassage(a)
        precondition(old.passageBookmarks.isEmpty) // actual old canonical collapse
        unchanged(initial, old)
        print("DUO_CONTINUOUS_PIN_STOCK_CANONICAL_COLLAPSE_WITNESS_OK")
        #else
        precondition(!a.sameStoredPin(b) && a.sameStoredPin(a))
        var revised = initial
        precondition(!revised.addPassage(a))
        precondition(revised.removePassage(a))
        precondition(revised.passageBookmarks.count == 1)
        precondition(revised.passageBookmarks[0].sameStoredPin(b))
        precondition(bytes(revised.passageBookmarks[0].quote) == bytes("\u{00E9}"))
        unchanged(initial, revised)
        var ambiguous = try seed([a,a,b])
        let oldAmbiguous = ambiguous.passageBookmarks
        precondition(!ambiguous.removePassage(a))
        precondition(zip(ambiguous.passageBookmarks,oldAmbiguous).allSatisfy { $0.0.sameStoredPin($0.1) })
        precondition(ambiguous.passageBookmarks.count == 3)
        let source = ContinuousText(["首段", "e\u{0301} 阅读原句", "末段"])
        let offset = source.starts[1]
        let mark = source.mark(at: offset, edition: key)!
        precondition(source.sourcePage(at: offset) == 1)
        precondition(source.locate(mark, edition: key) == offset)
        precondition(bytes(mark.quote) == bytes("e\u{0301} 阅读原句\n\n末段"))
        precondition(source.admitsCurrentPin(mark, edition: key, offset: offset, page: 1))
        precondition(!source.admitsCurrentPin(mark, edition: key, offset: offset, page: 0))
        precondition(!source.admitsCurrentPin(mark, edition: "reader.sample.river", offset: offset, page: 1))
        precondition(!source.admitsCurrentPin(mark, edition: key, offset: offset+1, page: 1))
        let revisedSource = ContinuousText(["首段","\u{00E9} 阅读原句","末段"])
        precondition(!revisedSource.admitsCurrentPin(mark, edition: key, offset: offset, page: 1))
        precondition(revised.addPassage(mark))
        precondition(revised.passageBookmarks.count == 2 && revised.passageBookmarks[0].sameStoredPin(mark))
        precondition(!revised.addPassage(mark))
        precondition(revised.removePassage(mark))
        precondition(revised.passageBookmarks.count == 1 && revised.passageBookmarks[0].sameStoredPin(b))
        unchanged(initial, revised)
        print("DUO_CONTINUOUS_PIN_EXACT_IDENTITY_SOURCE_FIXTURE_OK")
        #endif
    }
}
