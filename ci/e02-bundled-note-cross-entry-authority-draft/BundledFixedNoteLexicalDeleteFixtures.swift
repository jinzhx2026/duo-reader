import Foundation

// Dormant proposed byte-preserving deletion only; no actual storage or authority.
@main
struct BundledFixedNoteLexicalDeleteFixtures {
    typealias T = BundledFixedPageNoteTransition
    static func main() throws {
        let n0 = #""0":{"text":"zero","important":false,"quote":"{ \"annotations\": {}, \"1\":0 }"}"#
        let n1 = #""\u0031" : {"text":"o\u006ce","important":true,"quote":"e\u0301","evidenceTerms":["灯","灯"],"capturedRevision":"old"}"#
        let n2 = #""2":{"text":"two","important":false,"quote":"two"}"#
        let head = #"  { "pa\u0067e":1, "bookmarks":[2,0], "visited":[2,1], "anno\u0074ations":{ "#
        let tail = #" }, "continuous":false, "flowPosition":"AQI=" }  "#
        let raw = Data((head + n0 + " , " + n1 + " , " + n2 + tail).utf8)
        let original = try StrictReadingRecordJSON.readingRecord(from: raw)
        func verify(_ bytes: Data, _ target: Int, _ expected: Data) throws {
            let before = try StrictReadingRecordJSON.readingRecord(from: bytes)
            guard let old = before.notes[target] else { preconditionFailure() }
            var revised = before
            precondition(revised.deleteReaderNoteOnly(target))
            let direct = try StrictReadingRecordJSON.proposeFixedNoteDeletion(in: bytes, count: 3, target: target)
            precondition(direct == expected)
            precondition(T.propose(openingData: bytes, currentData: bytes, count: 3, target: target,
                                   openingNote: old, intent: .delete) == .proposedReplacement(expected))
            let admitted = try StrictReadingRecordJSON.readingRecord(from: expected)
            precondition(admitted == revised && admitted.notes[target] == nil)
        }
        try verify(raw, 0, Data((head + "  " + n1 + " , " + n2 + tail).utf8))
        try verify(raw, 1, Data((head + n0 + " , " + "  " + n2 + tail).utf8))
        try verify(raw, 2, Data((head + n0 + " , " + n1 + "  " + tail).utf8))
        // Only note: remove optional root annotations member, wherever it is.
        let annotations = #""anno\u0074ations" : { "# + n1 + " }"
        let page = #""page":1"#
        let marks = #""bookmarks":[2,0]"#
        let lead = " { "
        let end = " } "
        for (contents, expected) in [
            (annotations + " , " + page + " , " + marks, "  " + page + " , " + marks),
            (page + " , " + annotations + " , " + marks, page + " , " + "  " + marks),
            (page + " , " + marks + " , " + annotations, page + " , " + marks + "  ")
        ] {
            try verify(Data((lead + contents + end).utf8), 1, Data((lead + expected + end).utf8))
        }
        let old = original.notes[1]!
        let removed = Data((head + n0 + " , " + "  " + n2 + tail).utf8)
        precondition(T.propose(openingData: raw, currentData: removed, count: 3, target: 1,
                               openingNote: old, intent: .delete) == .rejected(.staleRecord))
        precondition(T.propose(openingData: removed, currentData: removed, count: 3, target: 1,
                               openingNote: old, intent: .delete) == .rejected(.missingNote))
        let malformed = Data((head + n0 + "," + n1 + "," + n1 + tail).utf8)
        precondition(T.propose(openingData: malformed, currentData: malformed, count: 3, target: 1,
                               openingNote: old, intent: .delete) == .rejected(.inadmissibleRecord))
        precondition(T.propose(openingData: raw, currentData: raw, count: 3, target: 3,
                               openingNote: old, intent: .delete) == .rejected(.invalidBounds))
        // Personal-field update remains its independent exact lexical path.
        precondition(T.propose(openingData: raw, currentData: raw, count: 3, target: 1,
                               openingNote: old, intent: .save(text: old.text, important: old.important)) == .unchanged)
        print("E02_BUNDLED_FIXED_NOTE_LEXICAL_DELETE_SOURCE_FIXTURE_OK")
    }
}
