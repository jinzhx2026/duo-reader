import Foundation

@main struct ContinuousPinLexicalFixtures {
    static func data(_ s: String) -> Data { Data(s.utf8) }
    static func reject(_ f: () throws -> Data) {
        do { _ = try f(); preconditionFailure("expected rejection") }
        catch { }
    }
    static func main() throws {
        let key = "reader.sample.mist"
        let pages = LibraryText.harbor.pages
        let body = ContinuousText(pages)
        let a = #"{"edition":"reader.sample.mist","chapter":"continuous","revision":"1","offset":0,"quote":"e\u0301","before":"","after":""}"#
        let b = #"{"edition" : "reader.sample.mist","chapter":"continuous","revision":"1","offset":0,"quote":"é","before":"","after":""}"#
        let prefix = #"{"page":1,"bookmarks":[0,2],"visited":[1],"continuous":true,"flowPoints":24, "savedPassages" : ["#
        let suffix = #"],"annotations":{"2":{"text":"保留","important":true,"quote":"另一段"}}}"#
        let raw = prefix + " \n " + a + " ,\t " + b + " \n " + suffix
        let left = try JSONDecoder().decode(PassageLocation.self, from: data(a))
        let right = try JSONDecoder().decode(PassageLocation.self, from: data(b))
        precondition(left == right && !left.sameStoredPin(right))
        let before = try StrictReadingRecordJSON.readingRecord(from: data(raw))
        precondition(before.passageBookmarks.count == 2)

        let first = try StrictReadingRecordJSON.proposeContinuousPin(in: data(raw), key: key, pages: pages, intent: .delete(mark:left))
        let expectedFirst = prefix + " \n  \t " + b + " \n " + suffix
        precondition(first == data(expectedFirst))
        let afterFirst = try StrictReadingRecordJSON.readingRecord(from: first)
        precondition(afterFirst.passageBookmarks.count == 1 && afterFirst.passageBookmarks[0].sameStoredPin(right))
        let last = try StrictReadingRecordJSON.proposeContinuousPin(in: first, key:key, pages:pages, intent:.delete(mark:right))
        // Entire optional root member and one of its separators are removed; retain surrounding root whitespace.
        let expectedLast = #"{"page":1,"bookmarks":[0,2],"visited":[1],"continuous":true,"flowPoints":24, "annotations":{"2":{"text":"保留","important":true,"quote":"另一段"}}}"#
        precondition(last == data(expectedLast))
        let afterLast = try StrictReadingRecordJSON.readingRecord(from: last)
        precondition(afterLast.passageBookmarks.isEmpty)

        let offset = body.starts[1]
        let mark = body.mark(at: offset, edition:key)!
        precondition(body.admitsCurrentPin(mark, edition:key, offset:offset, page:1))
        let inserted = try StrictReadingRecordJSON.proposeContinuousPin(in:data(raw), key:key,pages:pages,intent:.insert(mark:mark, offset:offset,page:1))
        let insertedText = String(decoding: inserted, as: UTF8.self)
        precondition(insertedText.hasPrefix(prefix))
        precondition(insertedText.hasSuffix(" \n " + a + " ,\t " + b + " \n " + suffix))
        let admitted = try StrictReadingRecordJSON.readingRecord(from: inserted)
        precondition(admitted.passageBookmarks.count == 3 && admitted.passageBookmarks[0].sameStoredPin(mark))
        let restored = try StrictReadingRecordJSON.proposeContinuousPin(in:inserted,key:key,pages:pages,intent:.delete(mark:mark))
        precondition(restored == data(raw))
        let duplicate = prefix + a + "," + a + "," + b + suffix
        reject { try StrictReadingRecordJSON.proposeContinuousPin(in:data(duplicate),key:key,pages:pages,intent:.delete(mark:left)) }
        reject { try StrictReadingRecordJSON.proposeContinuousPin(in:inserted,key:key,pages:pages,intent:.insert(mark:mark,offset:offset,page:1)) }
        reject { try StrictReadingRecordJSON.proposeContinuousPin(in:data(raw),key:key,pages:pages,intent:.insert(mark:mark,offset:offset,page:0)) }
        reject { try StrictReadingRecordJSON.proposeContinuousPin(in:last,key:key,pages:pages,intent:.insert(mark:mark,offset:offset,page:1)) }
        reject { try StrictReadingRecordJSON.proposeContinuousPin(in:data(raw),key:"reader.sample.river",pages:pages,intent:.delete(mark:left)) }
        precondition(afterLast.page==before.page && afterLast.bookmarks==before.bookmarks && afterLast.notes==before.notes &&
                     afterLast.seen==before.seen && afterLast.flowPoints==before.flowPoints)
        print("DUO_CONTINUOUS_PIN_LEXICAL_EXISTING_ARRAY_FIXTURE_OK")
    }
}
