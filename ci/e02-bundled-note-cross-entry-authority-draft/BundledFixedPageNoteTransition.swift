import Foundation

/// Dormant pure transition for an existing fixed-page note.
/// No source authority or persistence: the owner must establish actual
/// edition/key/page count, verified source and one current editor reservation.
/// Raw equality rejects observed differences only, not ABA or concurrent writes.
/// A proposed replacement is not a write, committed result or durability proof.
enum BundledFixedPageNoteTransition {
    enum Intent {
        case save(text: String, important: Bool)
        case delete
    }

    enum Rejection: Equatable {
        case staleRecord, staleNote, inadmissibleRecord, incompatibleRecord
        case invalidBounds, missingNote, invalidIntent, inconsistentReplacement
    }

    enum Outcome: Equatable {
        case unchanged
        case rejected(Rejection)
        case proposedReplacement(Data)
    }

    /// openingNote must represent the note in the admitted opening snapshot,
    /// not a display quote or topic-derived annotation. Current bytes supplied
    /// at this boundary still require caller-owned validation and write fencing.
    static func propose(openingData: Data, currentData: Data, count: Int,
                        target: Int, openingNote: ReadingAnnotation,
                        intent: Intent) -> Outcome {
        guard openingData == currentData else { return .rejected(.staleRecord) }
        let original: ReadingRecord
        do { original = try StrictReadingRecordJSON.readingRecord(from: currentData) }
        catch { return .rejected(.inadmissibleRecord) }
        guard original.paragraphCount == nil else { return .rejected(.incompatibleRecord) }
        guard count > 0, (0..<count).contains(target),
              (0..<count).contains(original.page),
              original.bookmarks.allSatisfy({ (0..<count).contains($0) }),
              original.seen.allSatisfy({ (0..<count).contains($0) }),
              original.notes.keys.allSatisfy({ (0..<count).contains($0) }),
              (original.extracts ?? []).allSatisfy({ (0..<count).contains($0.index) })
        else { return .rejected(.invalidBounds) }
        guard let old = original.notes[target] else { return .rejected(.missingNote) }
        guard exactAnnotation(old, openingNote) else { return .rejected(.staleNote) }
        var revised = original
        var expectedText: String? = nil
        var expectedImportance: Bool? = nil
        switch intent {
        case .save(let text, let important):
            let normalized = text.trimmingCharacters(in: .whitespacesAndNewlines)
            guard normalized.count <= 800, important || !normalized.isEmpty
            else { return .rejected(.invalidIntent) }
            if exact(normalized, old.text), important == old.important {
                return .unchanged // No replacement Data, no encoding or write.
            }
            guard revised.editReaderNotePersonalFields(target, text: normalized, important: important)
            else { return .rejected(.inconsistentReplacement) }
            expectedText = normalized
            expectedImportance = important
        case .delete:
            guard revised.deleteReaderNoteOnly(target)
            else { return .rejected(.inconsistentReplacement) }
        }

        let replacement: Data
        let decoded: ReadingRecord
        do {
            replacement = try JSONEncoder().encode(revised)
            decoded = try StrictReadingRecordJSON.readingRecord(from: replacement)
        } catch { return .rejected(.inconsistentReplacement) }

        // Synthesized equality checks private optionals and other model
        // fields; explicit byte-level checks supplement String's canonical
        // equality for all stored public textual fields. The selected mutation
        // helpers change only annotations, not progress, extracted evidence or
        // passage bookmarks.
        guard revised == decoded,
              unchangedOutsideTarget(original, decoded, target: target)
        else { return .rejected(.inconsistentReplacement) }

        if let text = expectedText, let important = expectedImportance {
            guard let note = decoded.notes[target],
                  exact(text, note.text), important == note.important,
                  exactProvenance(old, note)
            else { return .rejected(.inconsistentReplacement) }
        } else {
            guard decoded.notes[target] == nil else { return .rejected(.inconsistentReplacement) }
        }
        return .proposedReplacement(replacement)
    }

    private static func exact(_ lhs: String, _ rhs: String) -> Bool {
        lhs.utf8.elementsEqual(rhs.utf8)
    }

    private static func exactOptional(_ lhs: String?, _ rhs: String?) -> Bool {
        switch (lhs, rhs) {
        case (nil, nil): return true
        case let (a?, b?): return exact(a, b)
        default: return false
        }
    }

    private static func exactTerms(_ lhs: [String]?, _ rhs: [String]?) -> Bool {
        switch (lhs, rhs) {
        case (nil, nil): return true
        case let (a?, b?):
            return a.count == b.count && zip(a, b).allSatisfy { exact($0.0, $0.1) }
        default: return false
        }
    }

    private static func exactProvenance(_ lhs: ReadingAnnotation, _ rhs: ReadingAnnotation) -> Bool {
        exact(lhs.quote, rhs.quote) && exactOptional(lhs.subject, rhs.subject) &&
        exactTerms(lhs.evidenceTerms, rhs.evidenceTerms) &&
        exactOptional(lhs.capturedRevision, rhs.capturedRevision)
    }

    private static func exactAnnotation(_ lhs: ReadingAnnotation, _ rhs: ReadingAnnotation) -> Bool {
        exact(lhs.text, rhs.text) && lhs.important == rhs.important && exactProvenance(lhs, rhs)
    }

    private static func exactExtracts(_ lhs: [ReadingRecord.Extract]?, _ rhs: [ReadingRecord.Extract]?) -> Bool {
        switch (lhs, rhs) {
        case (nil, nil): return true
        case let (a?, b?):
            return a.count == b.count && zip(a, b).allSatisfy { pair in
                pair.0.index == pair.1.index && exact(pair.0.text, pair.1.text) &&
                exactTerms(pair.0.terms, pair.1.terms) &&
                exactOptional(pair.0.capturedRevision, pair.1.capturedRevision) &&
                exactOptional(pair.0.dwellRevision, pair.1.dwellRevision)
            }
        default: return false
        }
    }

    private static func exactPassages(_ lhs: [PassageLocation], _ rhs: [PassageLocation]) -> Bool {
        lhs.count == rhs.count && zip(lhs, rhs).allSatisfy { pair in
            let a = pair.0, b = pair.1
            return a.offset == b.offset && exact(a.edition, b.edition) && exact(a.chapter, b.chapter) &&
                exact(a.revision, b.revision) && exact(a.quote, b.quote) &&
                exact(a.before, b.before) && exact(a.after, b.after)
        }
    }

    private static func unchangedOutsideTarget(_ before: ReadingRecord, _ after: ReadingRecord,
                                               target: Int) -> Bool {
        guard before.page == after.page, before.bookmarks == after.bookmarks,
              before.seen == after.seen,
              before.continuous == after.continuous, before.flowPosition == after.flowPosition,
              before.flowPoints == after.flowPoints, before.paragraphCount == after.paragraphCount,
              exactExtracts(before.extracts, after.extracts),
              exactPassages(before.passageBookmarks, after.passageBookmarks)
        else { return false }
        let left = before.notes.filter { $0.key != target }
        let right = after.notes.filter { $0.key != target }
        return Set(left.keys) == Set(right.keys) && left.allSatisfy { item in
            guard let other = right[item.key] else { return false }
            return exactAnnotation(item.value, other)
        }
    }
}
