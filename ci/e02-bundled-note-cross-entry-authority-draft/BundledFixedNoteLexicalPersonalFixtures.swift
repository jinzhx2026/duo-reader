import Foundation

// Source-only fixture, no ownership/signing/storage/native integration.
@main
struct BundledFixedNoteLexicalPersonalFixtures {
    typealias T = BundledFixedPageNoteTransition
    static func main() throws {
        let prefix = #"  {"pa\u0067e":1,"bookmarks":[2,0],"visited":[2,1],"continuous":false,"flowPosition":"AQI=","anno\u0074ations":{"0":{"text":"a","important":false,"quote":"same"},"\u0031":{"impor\u0074ant": false , "quote":"e\u0301 \"text\": \"old\"","evidenceTerms":["灯","灯"],"capturedRevision":"old","te\u0078t": "o\u006cd"  }}}  "#
        let raw = Data(prefix.utf8)
        let original = try StrictReadingRecordJSON.readingRecord(from: raw)
        let old = original.notes[1]!
        func propose(_ text: String, _ star: Bool) -> T.Outcome {
            T.propose(openingData: raw, currentData: raw, count: 3, target: 1,
                      openingNote: old, intent: .save(text: text, important: star))
        }
        let star = prefix.replacingOccurrences(of: #"impor\u0074ant": false"#, with: #"impor\u0074ant": true"#)
        let changed = prefix.replacingOccurrences(of: #"te\u0078t": "o\u006cd""#, with: #"te\u0078t": "new\nx""#)
        let both = changed.replacingOccurrences(of: #"impor\u0074ant": false"#, with: #"impor\u0074ant": true"#)
        precondition(propose(" old ", false) == .unchanged)
        precondition(propose("old", true) == .proposedReplacement(Data(star.utf8)))
        precondition(propose("new\nx", false) == .proposedReplacement(Data(changed.utf8)))
        precondition(propose("new\nx", true) == .proposedReplacement(Data(both.utf8)))
        let actual = try StrictReadingRecordJSON.readingRecord(from: Data(both.utf8))
        precondition(actual.notes[1]?.quote.utf8.elementsEqual(old.quote.utf8) == true)
        precondition(actual.notes[1]?.evidenceTerms == old.evidenceTerms)
        precondition(actual.notes[0] == original.notes[0])
        precondition(propose("", false) == .rejected(.invalidIntent))
        precondition(propose(String(repeating: "x", count: 801), true) == .rejected(.invalidIntent))
        precondition(T.propose(openingData: raw, currentData: Data(star.utf8), count: 3, target: 1,
                           openingNote: old, intent: .save(text: "z", important: false)) == .rejected(.staleRecord))
        let wrong = prefix.replacingOccurrences(of: #"\u0031"#, with: "01")
        precondition(T.propose(openingData: Data(wrong.utf8), currentData: Data(wrong.utf8), count: 3, target: 1,
                           openingNote: old, intent: .save(text: "z", important: false)) == .rejected(.inadmissibleRecord))
        // Explicit deletion is still separately typed semantic re-encoding,
        // and must not be counted as raw-byte-preserving.
        let deletion = T.propose(openingData: raw, currentData: raw, count: 3, target: 1,
                                 openingNote: old, intent: .delete)
        guard case .proposedReplacement(let removed) = deletion else { preconditionFailure() }
        let afterDelete = try StrictReadingRecordJSON.readingRecord(from: removed)
        precondition(afterDelete.notes[1] == nil && afterDelete.notes[0] == original.notes[0])
        print("E02_BUNDLED_FIXED_NOTE_LEXICAL_PERSONAL_SOURCE_FIXTURE_OK")
    }
}
