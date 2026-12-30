import Foundation

/// Dormant Library-specific reservation state only, with no persistence,
/// UserDefaults, SwiftUI or source lookup. Caller must establish true Library
/// ownership, exact bundled key/edition/source identity, fixed-page count,
/// existing note provenance, and current presentation before opening and again
/// before submitting. Never use this for ReaderScreen/live record or imports.
/// The one-use guarantee is scoped to this MainActor reference instance; it
/// is not an inter-owner lock, CAS, ABA prevention, or a write/readback result.
@MainActor
final class BundledLibraryNoteReservation {
    typealias Transition = BundledFixedPageNoteTransition

    struct Context {
        let libraryOwnerID: UUID
        let generation: UUID
        let key: String
        let editionIdentity: String
        let sourceIdentity: Data // opaque caller-established exact identity
        let pageCount: Int
        let target: Int
    }

    /// Issued only by the owning Library's synchronous presentation decision,
    /// never by a delayed admission callback or view-supplied UUID.
    struct Presentation {
        fileprivate let instanceID: UUID
        fileprivate let ordinal: UInt64
        let generation: UUID
    }

    struct Ticket {
        fileprivate let instanceID: UUID
        fileprivate let ordinal: UInt64
        fileprivate let generation: UUID
        fileprivate let nonce: UUID
    }

    struct Opening {
        let ticket: Ticket
        let initial: ReadingAnnotation // exact stored note, not display quote
    }

    enum AdmissionRejection: Error, Equatable {
        case wrongOwner, libraryRetired, notDesignated, reusedGeneration, invalidContext, inadmissibleRecord
        case incompatibleRecord, invalidBounds, missingNote
    }

    enum SubmissionRejection: Equatable {
        case notCurrent, contextMismatch
    }

    enum Submission: Equatable {
        case rejected(SubmissionRejection)
        case transition(Transition.Outcome) // proposed bytes only, never write
    }

    private struct Designation {
        let presentation: Presentation
        var attempted: Bool
    }

    private struct Active {
        let ticket: Ticket
        let context: Context
        let openingData: Data
        let openingNote: ReadingAnnotation
    }

    private let libraryOwnerID: UUID
    private let instanceID = UUID()
    // Constant-space high-water ordinal; never recycle an issued ordinal.
    // At exhaustion this instance permanently retires instead of wrapping.
    private var ordinal: UInt64 = 0
    private var designation: Designation?
    private var active: Active?
    private var retired = false

    init(libraryOwnerID: UUID) {
        self.libraryOwnerID = libraryOwnerID
    }

    /// Owner-only synchronous designation at the moment the Library chooses
    /// the current presentation. Do not expose this to asynchronous callbacks;
    /// the pure model cannot prove the caller is the actual Library owner.
    /// A new genuine designation retires the previous ticket immediately.
    func designatePresentation() -> Presentation? {
        guard !retired else { return nil }
        guard ordinal < UInt64.max else { retireLibrary(); return nil }
        ordinal += 1
        active = nil
        let issued = Presentation(instanceID: instanceID, ordinal: ordinal, generation: UUID())
        designation = Designation(presentation: issued, attempted: false)
        return issued
    }

    /// A delayed first begin for an older designation cannot displace the
    /// newer ticket. Only the exact current owner-issued presentation can be
    /// attempted, at most once even on failure. No set of spent UUIDs grows.
    func begin(_ presentation: Presentation, context: Context,
               openingData: Data) -> Result<Opening, AdmissionRejection> {
        guard context.libraryOwnerID == libraryOwnerID else { return .failure(.wrongOwner) }
        guard !retired else { return .failure(.libraryRetired) }
        guard var current = designation,
              matchesPresentation(presentation, current.presentation)
        else { return .failure(.notDesignated) }
        guard !current.attempted else { return .failure(.reusedGeneration) }
        current.attempted = true
        designation = current
        guard context.generation == presentation.generation else { return .failure(.invalidContext) }
        let prefix = "reader.sample.".utf8
        guard context.key.utf8.starts(with: prefix), context.key.utf8.count > prefix.count,
              !context.editionIdentity.isEmpty, !context.sourceIdentity.isEmpty
        else { return .failure(.invalidContext) }
        let record: ReadingRecord
        do { record = try StrictReadingRecordJSON.readingRecord(from: openingData) }
        catch { return .failure(.inadmissibleRecord) }
        guard record.paragraphCount == nil else { return .failure(.incompatibleRecord) }
        let count = context.pageCount
        guard count > 0, (0..<count).contains(context.target),
              (0..<count).contains(record.page),
              record.bookmarks.allSatisfy({ (0..<count).contains($0) }),
              record.seen.allSatisfy({ (0..<count).contains($0) }),
              record.notes.keys.allSatisfy({ (0..<count).contains($0) }),
              (record.extracts ?? []).allSatisfy({ (0..<count).contains($0.index) })
        else { return .failure(.invalidBounds) }
        guard let note = record.notes[context.target] else { return .failure(.missingNote) }

        let ticket = Ticket(instanceID: instanceID, ordinal: presentation.ordinal, generation: context.generation, nonce: UUID())
        active = Active(ticket: ticket, context: context, openingData: openingData, openingNote: note)
        return .success(Opening(ticket: ticket, initial: note))
    }

    /// Retiring an old/foreign ticket cannot retire a newer one.
    func revoke(_ ticket: Ticket) {
        guard let current = active, matches(ticket, current.ticket) else { return }
        active = nil
    }

    /// Cancels a designated presentation even before its delayed first begin.
    /// An old presentation cannot revoke the current one.
    func revokePresentation(_ presentation: Presentation) {
        guard let current = designation,
              matchesPresentation(presentation, current.presentation) else { return }
        designation = nil
        active = nil
    }

    /// Explicit teardown by the owning Library instance only.
    func retireLibrary() {
        retired = true
        active = nil
        designation = nil // ordinal is never reset
    }

    /// A valid current ticket is spent before *any* context/record validation,
    /// including no-op, failure and malformed input. No actor suspension.
    /// Stale or foreign ticket must not consume a legitimate current one.
    func submit(_ ticket: Ticket, currentContext: Context, currentData: Data,
                intent: Transition.Intent) -> Submission {
        guard let current = active, matches(ticket, current.ticket)
        else { return .rejected(.notCurrent) }
        active = nil
        guard equivalentContext(current.context, currentContext)
        else { return .rejected(.contextMismatch) }
        return .transition(Transition.propose(openingData: current.openingData,
            currentData: currentData, count: current.context.pageCount,
            target: current.context.target, openingNote: current.openingNote, intent: intent))
    }

    private func matchesPresentation(_ candidate: Presentation, _ current: Presentation) -> Bool {
        candidate.instanceID == instanceID && candidate.instanceID == current.instanceID &&
            candidate.ordinal == current.ordinal && candidate.generation == current.generation
    }

    private func matches(_ candidate: Ticket, _ current: Ticket) -> Bool {
        candidate.instanceID == instanceID && candidate.instanceID == current.instanceID &&
            candidate.ordinal == current.ordinal && candidate.generation == current.generation && candidate.nonce == current.nonce
    }

    private func equivalentContext(_ a: Context, _ b: Context) -> Bool {
        a.libraryOwnerID == libraryOwnerID && a.libraryOwnerID == b.libraryOwnerID &&
            a.generation == b.generation &&
            a.key.utf8.elementsEqual(b.key.utf8) &&
            a.editionIdentity.utf8.elementsEqual(b.editionIdentity.utf8) &&
            a.sourceIdentity == b.sourceIdentity &&
            a.pageCount == b.pageCount && a.target == b.target
    }
}
