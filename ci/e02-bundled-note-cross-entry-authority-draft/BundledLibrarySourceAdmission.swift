import Foundation

/// Dormant pure projection/admission only. The real Library owner must pass
/// direct sampleBooks projections and current mounted ReadingSources, not
/// display-supplied or externally reconstructed lists. This helper cannot
/// authenticate the caller. The Reservation V2 still validates the actual
/// owner-issued presentation token. Never use for ReaderScreen, imports,
/// new notes, write/readback, or navigation-source claims.
@MainActor
enum BundledLibrarySourceAdmission {
    typealias Reservation = BundledLibraryNoteReservation

    /// Direct projection intended from actual sampleBooks:
    /// storageKey, Book.id, title, author, text, owned != nil, preparedImport.
    struct Edition {
        let key: String
        let editionID: UUID
        let title: String
        let author: String
        let text: LibraryText
        let isOwned: Bool
        let isPreparedImport: Bool
    }

    /// Direct projection from current Library atlasSources. The lightweight
    /// ReadingSource record may have been loaded leniently; it is corroboration
    /// only. Exact raw current record Data must be admitted separately.
    struct Mounted {
        let key: String
        let title: String
        let text: LibraryText
        let record: ReadingRecord
        let isImported: Bool // actual paragraphIDs != nil
    }

    enum Rejection: Error, Equatable {
        case missingOrAmbiguousEdition, ineligibleEdition
        case missingOrAmbiguousMounted, sourceMismatch
        case inadmissibleRecord, invalidBounds, missingNote, staleNote
        case unavailableLiteral
    }

    struct Admitted {
        let context: Reservation.Context
        let openingData: Data // exact admitted input; caller reuses in begin
        let initial: ReadingAnnotation
        let exactNoteQuote: String
    }

    /// No navigation quote, topic or caller-supplied digest is accepted.
    /// Use the displayed existing note only as a required exact witness;
    /// authority is the strict raw record and actual sample edition.
    static func admit(editions: [Edition], mounted: [Mounted],
                      requestedKey: String, requestedTarget: Int,
                      displayedNote: ReadingAnnotation, currentData: Data,
                      libraryOwnerID: UUID, presentation: Reservation.Presentation)
            -> Result<Admitted, Rejection> {
        // Include canonically equivalent aliases in ambiguity rejection:
        // no first-match or accidentally canonical key comparison.
        let owners = editions.filter { $0.key == requestedKey }
        guard owners.count == 1, let edition = owners.first,
              exact(edition.key, requestedKey) else { return .failure(.missingOrAmbiguousEdition) }
        let prefix = "reader.sample.".utf8
        guard edition.key.utf8.starts(with: prefix), edition.key.utf8.count > prefix.count,
              !edition.isOwned, !edition.isPreparedImport, !edition.title.isEmpty,
              !edition.author.isEmpty, !edition.text.pages.isEmpty
        else { return .failure(.ineligibleEdition) }

        let views = mounted.filter { $0.key == requestedKey }
        guard views.count == 1, let live = views.first, exact(live.key, requestedKey)
        else { return .failure(.missingOrAmbiguousMounted) }
        guard !live.isImported, live.record.paragraphCount == nil,
              exact(live.title, edition.title),
              exactArray(live.text.pages, edition.text.pages),
              exactArray(live.text.subjects, edition.text.subjects)
        else { return .failure(.sourceMismatch) }

        let record: ReadingRecord
        do { record = try StrictReadingRecordJSON.readingRecord(from: currentData) }
        catch { return .failure(.inadmissibleRecord) }
        guard record.paragraphCount == nil else { return .failure(.sourceMismatch) }
        let count = edition.text.pages.count, page = requestedTarget
        guard (0..<count).contains(page), (0..<count).contains(record.page),
              record.bookmarks.allSatisfy({ (0..<count).contains($0) }),
              record.seen.allSatisfy({ (0..<count).contains($0) }),
              record.notes.keys.allSatisfy({ (0..<count).contains($0) }),
              (record.extracts ?? []).allSatisfy({ (0..<count).contains($0.index) })
        else { return .failure(.invalidBounds) }
        guard let note = record.notes[page], let mountedNote = live.record.notes[page]
        else { return .failure(.missingNote) }
        guard exactNote(note, displayedNote), exactNote(note, mountedNote)
        else { return .failure(.staleNote) }
        guard let quote = uniqueLiteral(note.quote, in: edition.text.pages[page])
        else { return .failure(.unavailableLiteral) }

        let context = Reservation.Context(libraryOwnerID: libraryOwnerID,
            generation: presentation.generation, key: edition.key,
            editionIdentity: edition.editionID.uuidString,
            sourceIdentity: sourceIdentity(edition), pageCount: count, target: page)
        return .success(Admitted(context: context, openingData: currentData,
                                 initial: note, exactNoteQuote: quote))
    }

    /// Exact UTF-8 source slice with both ends on Character boundaries. Reject
    /// a second valid occurrence, even when bytes are identical. No normalized
    /// text, no first match, no fallback to an adjacent/topic sentence.
    private static func uniqueLiteral(_ quote: String, in page: String) -> String? {
        guard !quote.isEmpty else { return nil }
        var found: String?
        for start in page.indices where page[start...].utf8.starts(with: quote.utf8) {
            guard let end = page.utf8.index(start, offsetBy: quote.utf8.count,
                                            limitedBy: page.utf8.endIndex),
                  end == page.endIndex || page.indices.contains(end) else { continue }
            let actual = String(page[start..<end])
            guard exact(actual, quote) else { continue }
            guard found == nil else { return nil }
            found = actual
        }
        return found
    }

    /// Collision-free framed bytes for this exact projection, *not* a digest,
    /// signature or evidence of owner authenticity. Count, order, exact UTF-8
    /// content and edition metadata are retained; no arbitrary caller hash.
    private static func sourceIdentity(_ edition: Edition) -> Data {
        var output = Data()
        func append(_ value: String) {
            output.append(contentsOf: String(value.utf8.count).utf8)
            output.append(58) // colon; each field has its exact byte length
            output.append(contentsOf: value.utf8)
        }
        append("BundledLibrarySourceAdmission.v1")
        append(edition.key)
        append(edition.editionID.uuidString)
        append(edition.title)
        append(edition.author)
        append(String(edition.text.subjects.count))
        edition.text.subjects.forEach { append($0) }
        append(String(edition.text.pages.count))
        edition.text.pages.forEach { append($0) }
        return output
    }

    private static func exact(_ a: String, _ b: String) -> Bool {
        a.utf8.elementsEqual(b.utf8)
    }

    private static func exactArray(_ a: [String], _ b: [String]) -> Bool {
        a.count == b.count && zip(a, b).allSatisfy { exact($0.0, $0.1) }
    }

    private static func exactOptional(_ a: String?, _ b: String?) -> Bool {
        switch (a, b) {
        case (nil, nil): return true
        case let (x?, y?): return exact(x, y)
        default: return false
        }
    }

    private static func exactOptionalArray(_ a: [String]?, _ b: [String]?) -> Bool {
        switch (a, b) {
        case (nil, nil): return true
        case let (x?, y?): return exactArray(x, y)
        default: return false
        }
    }

    private static func exactNote(_ a: ReadingAnnotation, _ b: ReadingAnnotation) -> Bool {
        exact(a.text, b.text) && a.important == b.important &&
        exact(a.quote, b.quote) && exactOptional(a.subject, b.subject) &&
        exactOptionalArray(a.evidenceTerms, b.evidenceTerms) &&
        exactOptional(a.capturedRevision, b.capturedRevision)
    }
}
