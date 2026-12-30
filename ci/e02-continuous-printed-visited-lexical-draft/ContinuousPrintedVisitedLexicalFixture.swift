import Foundation

@main struct ContinuousPrintedVisitedLexicalFixture {
    typealias S = StrictReadingRecordJSON
    static func main() throws {
        let key = "reader.sample.mist", pages = LibraryText.harbor.pages
        let body = ContinuousText(pages)
        let end0 = pages[0].utf16.count
        let committed = end0 - 2
        let mark = body.mark(at: committed, edition: key)!
        let flow = try JSONEncoder().encode(mark)
        let prefix = #"  {"page":0,"bookmarks":[2,0],"continuous":true,"flowPosition":""# +
            flow.base64EncodedString() + #"","flowPoints":24,"vis\u0069ted":"#
        let suffix = #", "annotations":{"0":{"text":"旧 e\u0301","important":true,"quote":"原文","evidenceTerms":[]}} }  "#
        func bytes(_ s: String) -> Data { Data(s.utf8) }
        let raw = bytes(prefix + "[2,0  ]" + suffix)
        let expected = bytes(prefix + "[2,0  ,1]" + suffix)
        let original = try S.readingRecord(from: raw)
        // One contiguous renderer pair crosses the synthetic separator; each
        // leaf has actual original ink. Offset belongs to the first leaf.
        let left = NSRange(location: end0-3, length: 4)
        let right = NSRange(location: end0+1, length: 12)
        let leaves = [left,right]
        let actual = try S.proposeContinuousPrintedVisited(in: raw, key: key, pages: pages,
                                                           committedOffset: committed, leaves: leaves)
        precondition(actual == .replacement(expected))
        var stock = original
        stock.visitPrinted(leaves, in: body)
        let decoded = try S.readingRecord(from: expected)
        precondition(decoded == stock && decoded.seen == [0,1,2] &&
                     decoded.flowPosition == flow && decoded.page == 0)
        precondition(decoded.notes[0]?.text.utf8.elementsEqual("旧 e\u{301}".utf8) == true &&
                     decoded.notes[0]?.evidenceTerms?.isEmpty == true &&
                     decoded.bookmarks == [0,2] && decoded.flowPoints == 24)
        let same = try S.proposeContinuousPrintedVisited(in: expected, key: key, pages: pages,
                                                         committedOffset: committed, leaves: leaves)
        precondition(same == .unchanged)
        let combined = NSRange(location: left.location, length: left.length+right.length)
        let one = try S.proposeContinuousPrintedVisited(in: raw, key: key, pages: pages,
                                                        committedOffset: committed, leaves: [combined])
        precondition(one == .replacement(expected))

        let empty = bytes(prefix + "[]" + suffix)
        let two = try S.proposeContinuousPrintedVisited(in: empty, key: key, pages: pages,
                                                        committedOffset: committed, leaves: leaves)
        precondition(two == .replacement(bytes(prefix + "[0,1]" + suffix)))
        let onlyLeft = NSRange(location: end0 - 3, length: 3)
        let only = try S.proposeContinuousPrintedVisited(in: raw, key: key, pages: pages,
                                                         committedOffset: committed, leaves: [onlyLeft])
        precondition(only == .unchanged)

        func reject(_ ranges: [NSRange], _ input: Data? = nil, _ offset: Int? = nil,
                    _ source: [String]? = nil) {
            do {
                _ = try S.proposeContinuousPrintedVisited(in: input ?? raw, key: key, pages: source ?? pages,
                                                           committedOffset: offset ?? committed, leaves: ranges)
                preconditionFailure("expected rejection")
            } catch {}
        }
        reject([])
        reject([left,right,right])
        reject([left,NSRange(location: end0+2, length: 10)]) // gap
        reject([left,NSRange(location: end0, length: 10)]) // overlap
        reject([left,NSRange(location: end0+1, length: Int.max)]) // overflow preflight
        reject([NSRange(location: -1, length: 2)])
        reject([NSRange(location: body.text.utf16.count, length: 1)])
        let separator = NSRange(location: end0, length: 2)
        reject([separator])
        reject([onlyLeft,separator]) // never partially accept separator-only leaf
        reject([NSRange(location: body.starts[1], length: 2)]) // no current committed offset
        reject(leaves, nil, committed+1)
        var wrongPages = pages
        wrongPages[2] += "异"
        reject(leaves, nil, nil, wrongPages)
        let absent = bytes(#"{"page":0,"bookmarks":[],"continuous":true,"flowPosition":""# +
                           flow.base64EncodedString() + #""}"#)
        reject(leaves, absent)
        reject(leaves, bytes(prefix + "null" + suffix))
        reject(leaves, bytes(prefix + "[0,0]" + suffix))
        // Old stock silently skips a zero-length second range while still
        // visiting the first; new explicit geometry batch rejects atomically.
        let partial = [combined,NSRange(location: left.location + combined.length, length: 0)]
        var legacy = original
        legacy.visitPrinted(partial, in: body)
        precondition(legacy.seen == [0,1,2])
        reject(partial)
        precondition(raw == bytes(prefix + "[2,0  ]" + suffix))
        print("E02_CONTINUOUS_PRINTED_VISITED_LEXICAL_FIXTURE_OK")
    }
}
