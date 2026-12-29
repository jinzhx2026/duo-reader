import Foundation

/// New A08 save-admission cases only. The old fixture retains source
/// selection, Character boundaries, old quote relink and Codable coverage.
@main enum CuratedNoteSaveAdmissionChecks {
    static func main() {
        let page = LibraryText.harbor.pages[0]
        let oldBytes = "未核对Cafe\u{301}。"
        let otherBytes = "未核对Caf\u{e9}。"
        let real = "雾从港口漫进来的时候，灯塔的光一圈一圈扫过水面。"
        var old = ReadingAnnotation(text: "Cafe\u{301}", important: true, quote: oldBytes, subject: nil)
        old.evidenceTerms = ["旧标签"]
        var record = ReadingRecord(page: 0)
        record.annotate(0, old)
        let captured = record.notes[0]!
        precondition(captured.capturedRevision == nil)
        precondition(CuratedNoteQuote.sameNote(nil, nil))
        precondition(CuratedNoteQuote.sameNote(captured, captured))
        precondition(!CuratedNoteQuote.sameNote(captured, nil))
        precondition(!CuratedNoteQuote.sameNote(nil, captured))

        var equivalentText = ReadingAnnotation(text: "Caf\u{e9}", important: true,
                                               quote: oldBytes, subject: nil)
        equivalentText.evidenceTerms = captured.evidenceTerms
        precondition(equivalentText == captured)
        precondition(!CuratedNoteQuote.sameNote(captured, equivalentText))
        var equivalentQuote = ReadingAnnotation(text: captured.text, important: true,
                                                quote: otherBytes, subject: nil)
        equivalentQuote.evidenceTerms = captured.evidenceTerms
        precondition(equivalentQuote == captured)
        precondition(!CuratedNoteQuote.sameNote(captured, equivalentQuote))
        var changedTerms = captured
        changedTerms.evidenceTerms = ["新标签"]
        precondition(!CuratedNoteQuote.sameNote(captured, changedTerms))
        var changedSubject = ReadingAnnotation(text: captured.text, important: true,
                                               quote: captured.quote, subject: "灯塔")
        changedSubject.evidenceTerms = captured.evidenceTerms
        precondition(!CuratedNoteQuote.sameNote(captured, changedSubject))

        precondition(CuratedNoteQuote.canSave(oldBytes, in: page, prior: captured))
        precondition(!CuratedNoteQuote.canSave(otherBytes, in: page, prior: captured))
        precondition(!CuratedNoteQuote.canSave(oldBytes, in: page, prior: nil))
        precondition(!CuratedNoteQuote.canSave("不是本页的新文字。", in: page, prior: captured))
        precondition(CuratedNoteQuote.canSave(real, in: page, prior: captured))
        precondition(CuratedNoteQuote.canSave(real, in: page, prior: nil))
        precondition(!CuratedNoteQuote.canSave("", in: page, prior: nil))
        let empty = ReadingAnnotation(text: "保留私人文字", important: true, quote: "", subject: nil)
        precondition(CuratedNoteQuote.canSave("", in: page, prior: empty))

        let editor = CuratedNoteQuote(page: page, tapped: nil, saved: captured.quote,
                                      citation: real, fallback: real, lines: [real])
        record.annotate(0, editor.annotation(text: "只改个人想法", important: false,
                                            quote: captured.quote, prior: captured, subjects: ["灯塔"]))
        let edited = record.notes[0]!
        precondition(edited.quote.utf8.elementsEqual(oldBytes.utf8))
        precondition(edited.subject == nil && edited.evidenceTerms == captured.evidenceTerms)
        precondition(edited.capturedRevision == nil && !edited.important)
        precondition(record.seen.isEmpty && record.page == 0)

        // Synthetic pre-existing provenance only. The helper must neither
        // mint a revision nor erase an unchanged prior revision.
        var priorRecord = ReadingRecord(page: 0)
        priorRecord.annotate(0, old, verifiedRevision: "synthetic-old")
        let prior = priorRecord.notes[0]!
        precondition(!CuratedNoteQuote.sameNote(captured, prior))
        priorRecord.annotate(0, editor.annotation(text: "仅改文字", important: true,
                                                 quote: prior.quote, prior: prior, subjects: ["灯塔"]))
        let retained = priorRecord.notes[0]!
        precondition(retained.capturedRevision == "synthetic-old")
        precondition(retained.quote.utf8.elementsEqual(oldBytes.utf8))
        precondition(retained.evidenceTerms == prior.evidenceTerms && retained.subject == nil)
        precondition(CuratedNoteQuote.canSave(real, in: page, prior: retained))
        priorRecord.annotate(0, editor.annotation(text: "明确选择本页", important: true,
                                                 quote: real, prior: retained, subjects: ["灯塔"]))
        let changed = priorRecord.notes[0]!
        precondition(changed.quote.utf8.elementsEqual(real.utf8))
        precondition(changed.capturedRevision == nil && changed.subject == "灯塔")
        print("A08_CURATED_SAVE_ADMISSION_CHECK_OK")
    }
}
