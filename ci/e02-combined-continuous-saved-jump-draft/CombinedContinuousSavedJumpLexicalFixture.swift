import Foundation

// Combined actual-source lexical proposal regression; no store, owner or app.
@main struct CombinedContinuousLexicalFixture {
    typealias S = StrictReadingRecordJSON
    static func main() throws {
        let key = "reader.sample.mist", pages = LibraryText.harbor.pages
        let body = ContinuousText(pages)
        let a = body.starts[0] + 2
        let b = body.starts[1] + 3
        let old = body.mark(at: a, edition: key)!
        let new = body.mark(at: b, edition: key)!
        let encoder = JSONEncoder()
        encoder.outputFormatting = [.prettyPrinted,.sortedKeys]
        let oldFlow = try encoder.encode(old)
        let oldPin = String(data: try encoder.encode(old), encoding: .utf8)!
        let pinSnippet = oldPin.utf8
        let raw = Data((#"  { "page":0,"bookmarks":[2,0],"visited":[0],"continuous":true,"flowPoints":20,"flowPosition":""# +
            oldFlow.base64EncodedString() + #"","savedPassages":[ "# + oldPin +
            #" ],"annotations":{"0":{"text":"旧 e\u0301","important":true,"quote":"信封上是她自己的字。","evidenceTerms":["信封"],"capturedRevision":"旧"}} }  "#).utf8)
        func bytes(_ value: Data) -> String { String(data: value, encoding: .utf8)! }
        func replacement(_ result: S.ContinuousPairProposal) -> Data {
            guard case .replacement(let value) = result else { preconditionFailure() }
            return value
        }
        func checkSiblingBytes(_ data: Data) {
            let text = bytes(data)
            precondition(text.hasPrefix("  { ") && text.hasSuffix(" }  "))
            precondition(text.contains(#""bookmarks":[2,0]"#))
            // Pretty-printed old pin remains byte-identical across unrelated changes.
            precondition(text.range(of: String(decoding: pinSnippet, as: UTF8.self), options: .literal) != nil)
        }
        let first = replacement(try S.proposeContinuousPair(in: raw, key: key, pages: pages, acceptedOffset: b))
        checkSiblingBytes(first)
        let moved = try S.readingRecord(from: first)
        let movingFlow = moved.flowPosition!
        precondition(moved.page == 1 && moved.passageBookmarks.count == 1 && moved.passageBookmarks[0].sameStoredPin(old))
        precondition(try! JSONDecoder().decode(PassageLocation.self, from: movingFlow).sameStoredPin(new))
        let currentPair = try S.proposeContinuousPair(in: first, key: key, pages: pages, acceptedOffset: b)
        precondition(currentPair == .unchanged)

        let end0 = pages[0].utf16.count
        let left = NSRange(location: end0-3, length: 4)
        let right = NSRange(location: end0+1, length: 12)
        let visited = replacement(try S.proposeContinuousPrintedVisited(in: first, key: key, pages: pages,
                                                                         committedOffset: b, leaves: [left,right]))
        checkSiblingBytes(visited)
        let points = replacement(try S.proposeExistingFlowField(in: visited, key: key, pages: pages, intent: .points(24)))
        checkSiblingBytes(points)
        let pinned = try S.proposeContinuousPin(in: points, key: key, pages: pages, intent: .insert(mark: new, offset: b, page: 1))
        checkSiblingBytes(pinned)
        let pinRecord = try S.readingRecord(from: pinned)
        precondition(pinRecord.passageBookmarks.count == 2 && pinRecord.passageBookmarks[0].sameStoredPin(new) &&
                     pinRecord.passageBookmarks[1].sameStoredPin(old))
        let unpinned = try S.proposeContinuousPin(in: pinned, key: key, pages: pages, intent: .delete(mark: new))
        checkSiblingBytes(unpinned)
        let unpinRecord = try S.readingRecord(from: unpinned)
        precondition(unpinRecord.passageBookmarks.count == 1 && unpinRecord.passageBookmarks[0].sameStoredPin(old))

        // Exit through actual explicit false route before editing a fixed-page note.
        let fixed = replacement(try S.proposeExistingFlowField(in: unpinned, key: key, pages: pages, intent: .leaveWithFalse))
        checkSiblingBytes(fixed)
        let edited = try S.proposeFixedNotePersonalTokens(in: fixed, count: pages.count,
                                                          target: 0, text: "新 e\u{301}", important: false)
        checkSiblingBytes(edited)
        let result = try S.readingRecord(from: edited)
        precondition(result.page == 1 && result.continuous == false && result.flowPoints == 24 &&
                     result.flowPosition == movingFlow && result.seen == [0,1] && result.bookmarks == [0,2])
        precondition(result.passageBookmarks.count == 1 && result.passageBookmarks[0].sameStoredPin(old))
        let note = result.notes[0]!
        precondition(note.text.utf8.elementsEqual("新 e\u{301}".utf8) && !note.important &&
                     note.quote.utf8.elementsEqual("信封上是她自己的字。".utf8) &&
                     note.evidenceTerms == ["信封"] && note.capturedRevision == "旧")
        let noteNoop = try S.proposeFixedNotePersonalTokens(in: edited, count: pages.count,
                                                            target: 0, text: "新 e\u{301}", important: false)
        precondition(noteNoop == edited)
        // An exact retained mark is not authority to re-enter continuous mode.
        do {
            _ = try S.proposeContinuousPair(in: edited, key: key, pages: pages, acceptedOffset: b)
            preconditionFailure("fixed record must reject implicit mode entry")
        } catch {}
        precondition((try! S.readingRecord(from: raw)).page == 0)
        // The explicitly saved-pin intent (distinct from ordinary pair movement)
        // may now perform the exact atomic page/mode/flow change from false.
        let jumped = replacement(try S.proposeSavedPinJump(in: edited, key: key, pages: pages, selected: old))
        checkSiblingBytes(jumped)
        let jumpedRecord = try S.readingRecord(from: jumped)
        let jumpFlow = jumpedRecord.flowPosition!
        precondition(try! JSONDecoder().decode(PassageLocation.self, from: jumpFlow).sameStoredPin(old))
        precondition(jumpedRecord.page == 0 && jumpedRecord.continuous == true && jumpedRecord.flowPoints == 24 &&
                     jumpedRecord.seen == result.seen && jumpedRecord.bookmarks == result.bookmarks)
        precondition(jumpedRecord.passageBookmarks.count == 1 && jumpedRecord.passageBookmarks[0].sameStoredPin(old))
        let tokenBefore = bytes(try JSONEncoder().encode(movingFlow))
        let tokenAfter = bytes(try JSONEncoder().encode(jumpFlow))
        let rawBeforeJump = bytes(edited)
        for token in [#""page":1"#, #""continuous":false"#, tokenBefore] {
            precondition(rawBeforeJump.components(separatedBy: token).count == 2)
        }
        let expectedJump = rawBeforeJump.replacingOccurrences(of: #""page":1"#, with: #""page":0"#)
            .replacingOccurrences(of: #""continuous":false"#, with: #""continuous":true"#)
            .replacingOccurrences(of: tokenBefore, with: tokenAfter)
        precondition(jumped == Data(expectedJump.utf8))
        let jumpNoop = try S.proposeSavedPinJump(in: jumped, key: key, pages: pages, selected: old)
        precondition(jumpNoop == .unchanged)
        // New was explicitly deleted; a canonical current-source but unsaved
        // target cannot regain authority after composition.
        do {
            _ = try S.proposeSavedPinJump(in: jumped, key: key, pages: pages, selected: new)
            preconditionFailure("deleted pin must remain unavailable")
        } catch {}
        print("E02_COMBINED_CONTINUOUS_SAVED_JUMP_LEXICAL_FIXTURE_OK")
    }
}
