import Foundation

/// Dormant command projection, to be called only synchronously inside the
/// future genuine root owner fence. No owner issuance, persistence, or raw
/// replacement input. This module is not an App writer and grants no authority.
@MainActor
enum BundledRootCommandDispatcher {
    typealias S = StrictReadingRecordJSON
    typealias R = BundledLibraryNoteReservation
    typealias A = BundledLibrarySourceAdmission
    typealias T = BundledFixedPageNoteTransition

    enum Unsupported: Equatable {
        case readerNoteOwner, modeEntry, missingFlowBootstrap, missingPinArray
        case fixedBookmark, savedPinJump, originalJumpWhileContinuous
    }
    struct ExistingLibraryEdit {
        let reservation: R
        let ticket: R.Ticket
        let presentation: R.Presentation
        let ownerID: UUID
        let editions: [A.Edition]
        let mounted: [A.Mounted]
        let target: Int
        let displayed: ReadingAnnotation
        let action: T.Intent
    }
    struct NewLibraryEdit {
        let reservation: R
        let ticket: R.NewTicket
        let ownerID: UUID
        let editions: [A.Edition]
        let mounted: [A.Mounted]
        let target: Int
        let displayed: ReadingAnnotation?
        let quote: String
        let subject: A.NewSubjectIntent
        let text: String
        let important: Bool
    }
    enum Intent {
        case fixedPage(expected: Int, target: Int)
        case fixedVisit(expected: Int, spread: Bool, explicitFirstVisit: Bool)
        case continuousMove(expectedOffset: Int, targetOffset: Int)
        case printedVisit(committedOffset: Int, leaves: [NSRange])
        case flowPoints(expectedOffset: Int, expectedPoints: Int, targetPoints: Int)
        case exitFlow(expectedOffset: Int, absentMode: Bool)
        case insertPin(expectedOffset: Int, mark: PassageLocation, pinOffset: Int, page: Int)
        case deletePin(expectedOffset: Int, mark: PassageLocation)
        case libraryExistingNote(ExistingLibraryEdit)
        case libraryNewNote(NewLibraryEdit)
        case unsupported(Unsupported)
    }
    enum Proposal: Equatable {
        case unchanged
        case proposed(Data)
        case rejected
        case unsupported(Unsupported)
    }
    private struct Canonical {
        let title: String
        let author: String
        let text: LibraryText
    }
    private static func canonical(_ key: String) -> Canonical? {
        switch Data(key.utf8) {
        case Data("reader.sample.mist".utf8): return Canonical(title:"雾港来信", author:"林晚舟", text:.harbor)
        case Data("reader.sample.river".utf8): return Canonical(title:"长河落日", author:"沈砚秋", text:.river)
        case Data("reader.sample.night".utf8): return Canonical(title:"夜行手记", author:"苏蔓青", text:.night)
        case Data("reader.sample.hills".utf8): return Canonical(title:"纸上山河", author:"陈汀洲", text:.maps)
        default: return nil
        }
    }
    private static func exact(_ a: String, _ b: String) -> Bool { a.utf8.elementsEqual(b.utf8) }
    private static func exactArray(_ a: [String], _ b: [String]) -> Bool {
        a.count == b.count && zip(a,b).allSatisfy { exact($0.0,$0.1) }
    }
    private static func exactEdition(_ editions: [A.Edition], key: String, source: Canonical) -> Bool {
        let matches = editions.filter { $0.key == key }
        guard matches.count == 1, let e = matches.first, exact(e.key,key),
              !e.isOwned, !e.isPreparedImport, exact(e.title,source.title), exact(e.author,source.author)
        else { return false }
        return exactArray(e.text.pages,source.text.pages) && exactArray(e.text.subjects,source.text.subjects)
    }
    private static func valid(_ r: ReadingRecord, count: Int) -> Bool {
        r.paragraphCount == nil && (0..<count).contains(r.page) &&
        r.bookmarks.allSatisfy { (0..<count).contains($0) } &&
        r.seen.allSatisfy { (0..<count).contains($0) } &&
        r.notes.keys.allSatisfy { (0..<count).contains($0) } &&
        (r.extracts ?? []).allSatisfy { (0..<count).contains($0.index) }
    }
    private static func normalize(_ candidate: Data, raw: Data, count: Int) throws -> Proposal {
        guard valid(try S.readingRecord(from: candidate), count: count) else { throw S.Failure.schemaMismatch }
        return candidate == raw ? .unchanged : .proposed(candidate)
    }
    private static func pairExpected(_ raw: Data, key: String, pages: [String], offset: Int) throws -> Bool {
        if case .unchanged = try S.proposeContinuousPair(in: raw, key: key, pages: pages, acceptedOffset: offset) { return true }
        return false
    }
    /// currentRaw is the latest strict admitted raw under the actual root lease.
    /// The future caller must consume its own action/renderer ticket before this
    /// call, maintain its fence through publication/readback, and never call
    /// this function as a fallback for a rejected or stale UI action.
    static func propose(currentRaw raw: Data, key: String, intent: Intent) -> Proposal {
        // Library reservations are not transferable bearer proposals. Always
        // revoke the specific ticket on exit, including preflight rejection.
        defer {
            switch intent {
            case .libraryExistingNote(let edit): edit.reservation.revoke(edit.ticket)
            case .libraryNewNote(let edit): edit.reservation.revokeNew(edit.ticket)
            default: break
            }
        }
        guard let source = canonical(key) else { return .rejected }
        let pages = source.text.pages, count = pages.count
        do {
            let record = try S.readingRecord(from: raw)
            guard valid(record, count: count) else { return .rejected }
            switch intent {
            case .unsupported(let reason): return .unsupported(reason)
            case .fixedPage(let expected, let target):
                switch try S.proposeFixedPageToken(in: raw, count: count, expected: expected, target: target) {
                case .unchanged: return .unchanged
                case .replacement(let value): return try normalize(value, raw: raw, count: count)
                }
            case .fixedVisit(let expected, let spread, let first):
                switch try S.proposeFixedVisitedAppend(in: raw, count: count, expected: expected, spread: spread, allowMissingVisited: first) {
                case .unchanged: return .unchanged
                case .replacement(let value): return try normalize(value, raw: raw, count: count)
                }
            case .continuousMove(let expected, let target):
                guard try pairExpected(raw, key: key, pages: pages, offset: expected) else { return .rejected }
                switch try S.proposeContinuousPair(in: raw, key: key, pages: pages, acceptedOffset: target) {
                case .unchanged: return .unchanged
                case .replacement(let value): return try normalize(value, raw: raw, count: count)
                }
            case .printedVisit(let offset, let leaves):
                switch try S.proposeContinuousPrintedVisited(in: raw, key: key, pages: pages, committedOffset: offset, leaves: leaves) {
                case .unchanged: return .unchanged
                case .replacement(let value): return try normalize(value, raw: raw, count: count)
                }
            case .flowPoints(let offset, let expected, let target):
                guard record.flowPoints == expected, try pairExpected(raw, key: key, pages: pages, offset: offset) else { return .rejected }
                switch try S.proposeExistingFlowField(in: raw, key: key, pages: pages, intent: .points(target)) {
                case .unchanged: return .unchanged
                case .replacement(let value): return try normalize(value, raw: raw, count: count)
                }
            case .exitFlow(let offset, let absent):
                guard try pairExpected(raw, key: key, pages: pages, offset: offset) else { return .rejected }
                switch try S.proposeExistingFlowField(in: raw, key: key, pages: pages, intent: absent ? .leaveWithAbsentMode : .leaveWithFalse) {
                case .unchanged: return .unchanged
                case .replacement(let value): return try normalize(value, raw: raw, count: count)
                }
            case .insertPin(let expected, let mark, let offset, let page):
                guard try pairExpected(raw, key: key, pages: pages, offset: expected) else { return .rejected }
                return try normalize(S.proposeContinuousPin(in: raw, key: key, pages: pages,
                    intent: .insert(mark: mark, offset: offset, page: page)), raw: raw, count: count)
            case .deletePin(let expected, let mark):
                guard try pairExpected(raw, key: key, pages: pages, offset: expected) else { return .rejected }
                return try normalize(S.proposeContinuousPin(in: raw, key: key, pages: pages,
                    intent: .delete(mark: mark)), raw: raw, count: count)
            case .libraryExistingNote(let edit):
                guard exactEdition(edit.editions, key: key, source: source),
                      case .success(let admitted) = A.admit(editions: edit.editions, mounted: edit.mounted,
                        requestedKey: key, requestedTarget: edit.target, displayedNote: edit.displayed,
                        currentData: raw, libraryOwnerID: edit.ownerID, presentation: edit.presentation)
                else { return .rejected }
                switch edit.reservation.submit(edit.ticket, currentContext: admitted.context, currentData: raw, intent: edit.action) {
                case .transition(.unchanged): return .unchanged
                case .transition(.proposedReplacement(let value)): return try normalize(value, raw: raw, count: count)
                default: return .rejected
                }
            case .libraryNewNote(let edit):
                guard exactEdition(edit.editions, key: key, source: source) else { return .rejected }
                switch edit.reservation.submitNew(edit.ticket, ownerID: edit.ownerID, editions: edit.editions,
                    mounted: edit.mounted, key: key, target: edit.target, displayedNote: edit.displayed,
                    quote: edit.quote, subject: edit.subject, currentData: raw, text: edit.text, important: edit.important) {
                case .proposedReplacement(let value): return try normalize(value, raw: raw, count: count)
                default: return .rejected
                }
            }
        } catch { return .rejected }
    }
}
