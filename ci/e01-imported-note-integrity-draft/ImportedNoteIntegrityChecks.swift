import Foundation

@main struct ImportedNoteIntegrityChecks {
    static func main() {
        let oldQuote = "旧原句。"
        let current = "当前完整段落。"
        var record = ReadingRecord(page: 1)
        record.paragraphCount = 3
        record.remember(1, text: oldQuote, terms: ["旧原句"], verifiedRevision: "old-revision", afterDwell: false)
        record.annotate(1, ReadingAnnotation(text: "旧笔记", important: true, quote: oldQuote, subject: "旧原句"),
                        verifiedRevision: "old-revision")
        let before = record
        let old = record.notes[1]!
        precondition(old.capturedRevision == "old-revision" && old.evidenceTerms == ["旧原句"])

        // Exact pre-fix imported save sequence: current full paragraph replaces
        // saved quote and loses old provenance on an ordinary metadata edit.
        var previousBehavior = record
        previousBehavior.remember(1, text: current, terms: ["当前"], verifiedRevision: nil, afterDwell: false)
        previousBehavior.annotate(1, ReadingAnnotation(text: "改字", important: false, quote: current, subject: "当前"))
        precondition(previousBehavior.notes[1]?.quote == current)
        precondition(previousBehavior.notes[1]?.capturedRevision == nil)

        let source = ImportedNoteSource(current: current, prior: old)
        precondition(source.preservePersonal && source.sourceUnavailable && source.quote.utf8.elementsEqual(oldQuote.utf8))
        precondition(record.editImportedPersonalNote(1, expected: old, text: " 改字 ", important: false))
        let edited = record.notes[1]!
        precondition(edited.text == "改字" && !edited.important)
        precondition(edited.quote.utf8.elementsEqual(old.quote.utf8))
        precondition(edited.subject == old.subject && edited.evidenceTerms == old.evidenceTerms && edited.capturedRevision == old.capturedRevision)
        precondition(record.page == before.page && record.seen == before.seen && record.extracts == before.extracts)
        precondition(record.bookmarks == before.bookmarks && record.passageBookmarks == before.passageBookmarks)

        let saved = record
        // Old editor session cannot overwrite a changed note.
        precondition(!record.editImportedPersonalNote(1, expected: old, text: "竞态", important: true))
        precondition(record == saved)
        precondition(!record.editImportedPersonalNote(-1, expected: edited, text: "bad", important: true))
        precondition(record == saved)
        precondition(record.editImportedPersonalNote(1, expected: edited, text: "", important: false))
        precondition(record.notes[1] == nil && record.extracts == before.extracts && record.seen == before.seen)

        // Synthesized Equatable accepts canonical aliases even though the
        // opened editor's exact prior bytes are no longer the actual record.
        let composed = "Caf\u{e9}"
        let decomposed = "Cafe\u{301}"
        precondition(composed == decomposed && !composed.utf8.elementsEqual(decomposed.utf8))
        var aliases = ReadingRecord(page: 1)
        aliases.paragraphCount = 3
        aliases.remember(1, text: composed, terms: [composed], verifiedRevision: composed, afterDwell: false)
        aliases.annotate(1, ReadingAnnotation(text: composed, important: true, quote: composed, subject: composed),
                         verifiedRevision: composed)
        let exact = aliases.notes[1]!
        precondition(exact.evidenceTerms == [composed] && exact.capturedRevision == composed)
        let savedBytes = try! JSONEncoder().encode(aliases)
        let fields = try! JSONSerialization.jsonObject(with: JSONEncoder().encode(exact)) as! [String: Any]
        for key in ["text", "quote", "subject", "evidenceTerms", "capturedRevision"] {
            var changed = fields
            changed[key] = key == "evidenceTerms" ? [decomposed] as Any : decomposed as Any
            let stale = try! JSONDecoder().decode(ReadingAnnotation.self,
                                                   from: JSONSerialization.data(withJSONObject: changed))
            precondition(stale == exact) // Explicit original counterexample.
            precondition(!aliases.editImportedPersonalNote(1, expected: stale, text: "must not save", important: false))
            precondition(aliases.notes[1]!.text.utf8.elementsEqual(exact.text.utf8))
            precondition(aliases.notes[1]!.quote.utf8.elementsEqual(exact.quote.utf8))
        }
        let beforeAlias = try! JSONDecoder().decode(ReadingRecord.self, from: savedBytes)
        precondition(aliases == beforeAlias)
        precondition(aliases.editImportedPersonalNote(1, expected: exact, text: "allowed", important: false))

        let full = ReadingAnnotation(text: "完整", important: true, quote: current, subject: "当前")
        let fullSource = ImportedNoteSource(current: current, prior: full)
        precondition(!fullSource.preservePersonal && !fullSource.sourceUnavailable && fullSource.quote == current)
        let literal = ReadingAnnotation(text: "旧短句", important: false, quote: "完整段落。", subject: "完整")
        let literalSource = ImportedNoteSource(current: current, prior: literal)
        precondition(literalSource.preservePersonal && !literalSource.sourceUnavailable && literalSource.quote == literal.quote)
        let canonical = ReadingAnnotation(text: "旧", important: false, quote: "Caf\u{e9}", subject: nil)
        let normalized = ImportedNoteSource(current: "Cafe\u{301}", prior: canonical)
        precondition(normalized.preservePersonal && normalized.sourceUnavailable)
        let partial = ReadingAnnotation(text: "旧", important: false, quote: "\u{301}", subject: nil)
        precondition(ImportedNoteSource(current: "Cafe\u{301}", prior: partial).sourceUnavailable)
        precondition(!ImportedNoteSource(current: current, prior: nil).preservePersonal)
        print("E01_IMPORTED_NOTE_PERSONAL_INTEGRITY_HOST_OK")
    }
}
