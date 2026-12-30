import Foundation

// Pure, default-off projection for an already-admitted same-source PDF pair.
// Supplied page/line counts and source identity are independent premises, not
// authority this function can establish. No state writes or visible-pixel claim.
enum PDFShelfMarkProjection {
    enum Result: Equatable {
        case hold
        case unopened
        case positioned(ReadingRecord.ShelfBookmark)
    }

    static func project(admitted: IsolatedPDFPairEnvelope, currentFrame: Data,
                        expectedDigest: String, pageCount: Int, lineCount: Int?) -> Result {
        guard pageCount > 0, admitted.sourceDigest.utf8.elementsEqual(expectedDigest.utf8),
              let admittedFrame = try? admitted.frame(), admittedFrame == currentFrame,
              let checked = try? IsolatedPDFPairEnvelope.decode(currentFrame, expectedDigest: expectedDigest,
                    pageCount: pageCount, lineCount: lineCount),
              let exact = try? checked.frame(), exact == currentFrame,
              checked.record.paragraphCount == nil, checked.record.page == checked.anchor.page,
              (0..<pageCount).contains(checked.record.page)
        else { return .hold }
        let record = checked.record
        let page = record.page
        func meaningful(_ annotation: ReadingAnnotation) -> Bool {
            annotation.important || !annotation.text.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty
        }
        let fixedNotes = record.notes.filter { meaningful($0.value) }
        let exactPositionEvidence = record.seen.contains(page) || record.bookmarks.contains(page) || fixedNotes[page] != nil
        guard exactPositionEvidence else {
            // No real fixed-page mark can be manufactured from a passage,
            // another page, a nondefault position, or uncertain metadata.
            let neutral = page == 0 && record.seen.isEmpty && record.bookmarks.isEmpty &&
                record.notes.isEmpty && record.passageBookmarks.isEmpty &&
                (record.extracts ?? []).isEmpty && record.continuous != true &&
                record.flowPosition == nil && record.flowPoints == nil &&
                checked.anchor.line == nil && !checked.anchor.reflow && checked.anchor.points == 20
            return neutral ? .unopened : .hold
        }
        // Keep meaningful global fixed mark priority; an unrelated unknown flow
        // or passage never downgrades independently supported current position.
        let mark: ReadingRecord.ShelfMark
        if fixedNotes.values.contains(where: { $0.important }) { mark = .starred }
        else if !fixedNotes.isEmpty { mark = .annotated }
        else { mark = .visited }
        // Exact admitted bounds already verified; reuse actual stock travel
        // formula, never its global passage-only mark classification.
        let position = record.shelfBookmark(count: pageCount).position
        return .positioned(.init(mark: mark, position: position))
    }
}
