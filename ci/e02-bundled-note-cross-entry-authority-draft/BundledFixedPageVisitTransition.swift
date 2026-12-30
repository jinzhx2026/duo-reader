import Foundation

/// Dormant pure sample ReaderScreen *visit-only* intent. This is not a
/// generalized progress writer: it does not set page, bookmark, layout,
/// continuous mode, font, flow position, passage marks, notes or extracts.
/// The actual ReaderScreen owner must establish the exact current committed
/// fixed rendering (never preview), key/edition/source/window generation and
/// freshly read authoritative bytes; this helper cannot authenticate caller,
/// enforce a persistence fence, prevent ABA, or commit any output.
/// Do not use Library reservations or imported/continuous-reader paths here.
enum BundledFixedPageVisitTransition {
    struct Context {
        let readerOwnerID: UUID
        let presentationID: UUID
        let windowGeneration: UUID
        let key: String
        let editionIdentity: String
        let sourceIdentity: Data // caller-established exact current source
        let pageCount: Int
        let anchor: Int
        let spread: Bool
    }

    enum Rejection: Equatable {
        case staleContext, invalidContext, inadmissibleRecord, incompatibleRecord
        case invalidBounds, stalePage, inconsistentReplacement
    }

    enum Outcome: Equatable {
        case unchanged
        case rejected(Rejection)
        case proposedReplacement(Data)
    }

    /// Captured and current contexts describe a committed visible window only.
    /// The latest actual record is the sole mutation input. A stale local
    /// whole-record value (including its notes) is not accepted.
    static func propose(captured: Context, current: Context, latestData: Data) -> Outcome {
        guard exactContext(captured, current) else { return .rejected(.staleContext) }
        let prefix = "reader.sample.".utf8
        guard current.key.utf8.starts(with: prefix), current.key.utf8.count > prefix.count,
              !current.editionIdentity.isEmpty, !current.sourceIdentity.isEmpty,
              current.pageCount > 0, (0..<current.pageCount).contains(current.anchor)
        else { return .rejected(.invalidContext) }

        let original: ReadingRecord
        do { original = try StrictReadingRecordJSON.readingRecord(from: latestData) }
        catch { return .rejected(.inadmissibleRecord) }
        guard original.paragraphCount == nil, original.continuous != true
        else { return .rejected(.incompatibleRecord) }
        let count = current.pageCount
        guard (0..<count).contains(original.page),
              original.bookmarks.allSatisfy({ (0..<count).contains($0) }),
              original.seen.allSatisfy({ (0..<count).contains($0) }),
              original.notes.keys.allSatisfy({ (0..<count).contains($0) }),
              (original.extracts ?? []).allSatisfy({ (0..<count).contains($0.index) })
        else { return .rejected(.invalidBounds) }

        // A separate authoritative page change must already be settled.
        // Never use ReadingWindow's clamping to repair a stale or invalid page.
        guard original.page == current.anchor else { return .rejected(.stalePage) }
        let window = ReadingWindow(count: count, spread: current.spread, anchor: current.anchor)
        guard window.count == count, window.anchor == current.anchor,
              window.base <= Int.max - window.step else { return .rejected(.invalidBounds) }

        // Existing selected ReadingRecord.visit(window) owns the real window
        // semantics: union visible leaves only, odd final spread is clipped.
        var revised = original
        revised.visit(window)
        if revised.seen == original.seen { return .unchanged }

        let replacement: Data
        let decoded: ReadingRecord
        do {
            replacement = try JSONEncoder().encode(revised)
            decoded = try StrictReadingRecordJSON.readingRecord(from: replacement)
        } catch { return .rejected(.inconsistentReplacement) }
        let expectedSeen = original.seen.union(
            (window.base..<(window.base + window.step)).filter { $0 < count })
        guard revised == decoded, decoded.seen == expectedSeen,
              exactExceptSeen(original, decoded)
        else { return .rejected(.inconsistentReplacement) }
        return .proposedReplacement(replacement)
    }

    private static func exact(_ a: String, _ b: String) -> Bool { a.utf8.elementsEqual(b.utf8) }
    private static func exactContext(_ a: Context, _ b: Context) -> Bool {
        a.readerOwnerID == b.readerOwnerID && a.presentationID == b.presentationID &&
        a.windowGeneration == b.windowGeneration && exact(a.key, b.key) &&
        exact(a.editionIdentity, b.editionIdentity) && a.sourceIdentity == b.sourceIdentity &&
        a.pageCount == b.pageCount && a.anchor == b.anchor && a.spread == b.spread
    }
    private static func exactOptional(_ a: String?, _ b: String?) -> Bool {
        switch (a, b) {
        case (nil, nil): return true
        case let (x?, y?): return exact(x, y)
        default: return false
        }
    }
    private static func exactTerms(_ a: [String]?, _ b: [String]?) -> Bool {
        switch (a, b) {
        case (nil, nil): return true
        case let (x?, y?): return x.count == y.count && zip(x, y).allSatisfy { exact($0.0, $0.1) }
        default: return false
        }
    }
    private static func exactNote(_ a: ReadingAnnotation, _ b: ReadingAnnotation) -> Bool {
        exact(a.text, b.text) && a.important == b.important &&
        exact(a.quote, b.quote) && exactOptional(a.subject, b.subject) &&
        exactTerms(a.evidenceTerms, b.evidenceTerms) &&
        exactOptional(a.capturedRevision, b.capturedRevision)
    }
    private static func exactExtracts(_ a: [ReadingRecord.Extract]?, _ b: [ReadingRecord.Extract]?) -> Bool {
        switch (a, b) {
        case (nil, nil): return true
        case let (x?, y?):
            return x.count == y.count && zip(x, y).allSatisfy { pair in
                pair.0.index == pair.1.index && exact(pair.0.text, pair.1.text) &&
                exactTerms(pair.0.terms, pair.1.terms) &&
                exactOptional(pair.0.capturedRevision, pair.1.capturedRevision) &&
                exactOptional(pair.0.dwellRevision, pair.1.dwellRevision)
            }
        default: return false
        }
    }
    private static func exactPassages(_ a: [PassageLocation], _ b: [PassageLocation]) -> Bool {
        a.count == b.count && zip(a, b).allSatisfy { pair in
            let x = pair.0, y = pair.1
            return x.offset == y.offset && exact(x.edition, y.edition) &&
                exact(x.chapter, y.chapter) && exact(x.revision, y.revision) &&
                exact(x.quote, y.quote) && exact(x.before, y.before) && exact(x.after, y.after)
        }
    }
    private static func exactExceptSeen(_ before: ReadingRecord, _ after: ReadingRecord) -> Bool {
        guard before.page == after.page, before.bookmarks == after.bookmarks,
              before.continuous == after.continuous, before.flowPosition == after.flowPosition,
              before.flowPoints == after.flowPoints, before.paragraphCount == after.paragraphCount,
              exactExtracts(before.extracts, after.extracts),
              exactPassages(before.passageBookmarks, after.passageBookmarks),
              Set(before.notes.keys) == Set(after.notes.keys)
        else { return false }
        // Selected visit changes only visited. Synthesized round-trip equality
        // also checks inaccessible private optionals, and these byte checks
        // prevent canonical-equal but byte-distinct note evidence from passing.
        return before.notes.allSatisfy { item in
            guard let other = after.notes[item.key] else { return false }
            return exactNote(item.value, other)
        }
    }
}
