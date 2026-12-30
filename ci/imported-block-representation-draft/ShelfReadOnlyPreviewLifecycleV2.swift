import Foundation

// Dormant shelf-only model. No actual store, SwiftUI, record, navigation or
// reader access. Facts must eventually come from one authoritative MainActor
// root/library/store fence. A view-local Boolean or current scene is not proof.
@MainActor
final class ShelfReadOnlyPreviewLifecycle {
    struct Source: Equatable {
        let key: String
        let digest: String
        let revision: String
        let fileIdentity: String
        fileprivate var isNonempty: Bool {
            !key.isEmpty && !digest.isEmpty && !revision.isEmpty && !fileIdentity.isEmpty
        }
        static func == (a: Self, b: Self) -> Bool {
            a.key.utf8.elementsEqual(b.key.utf8) &&
            a.digest.utf8.elementsEqual(b.digest.utf8) &&
            a.revision.utf8.elementsEqual(b.revision.utf8) &&
            a.fileIdentity.utf8.elementsEqual(b.fileIdentity.utf8)
        }
    }
    struct Facts {
        let rootEpoch: UUID
        let shelfSession: UUID
        let ownershipEpoch: UUID
        let membershipEpoch: UUID
        let rootIdle: Bool
        let shelfPresented: Bool
        let noPendingNavigation: Bool
        let noCompetingPresentation: Bool
        let noReadingOwners: Bool
        let exactManagedSource: Source?

        // Epochs are an explicit future owner contract, not existing
        // root openingSelection or collection revision substitutes.
        func admits(_ source: Source) -> Bool {
            source.isNonempty && rootIdle && shelfPresented && noPendingNavigation &&
            noCompetingPresentation && noReadingOwners &&
            exactManagedSource == source
        }
    }

    struct Ticket: Equatable {
        fileprivate let id: UUID
        fileprivate let rootEpoch: UUID
        fileprivate let shelfSession: UUID
        fileprivate let ownershipEpoch: UUID
        fileprivate let membershipEpoch: UUID
        fileprivate let source: Source

        fileprivate func matches(_ fact: Facts) -> Bool {
            fact.admits(source) && fact.rootEpoch == rootEpoch &&
            fact.shelfSession == shelfSession &&
            fact.ownershipEpoch == ownershipEpoch &&
            fact.membershipEpoch == membershipEpoch
        }
    }

    struct Row {
        let text: String
        let legacyIndex: Int?
    }

    struct Display {
        fileprivate let source: Source
        let text: [String]

        // No saved reading position, fake index 0, owner anchor, or record.
        // Both snapshots must be independently verified from the same raw
        // bytes/source by the caller; this only validates their row mapping.
        static func validate(legacySource: Source, legacyRows: [String],
                             legacyHeadings: [Int: Int], pairedSource: Source,
                             pairedRows: [String], pairedHeadings: [Int: Int],
                             rows: [Row]) -> Self? {
            guard legacySource.isNonempty, legacySource == pairedSource, !legacyRows.isEmpty,
                  legacyRows.count <= 100000, rows.count <= 100000,
                  legacyHeadings == pairedHeadings,
                  legacyRows.count == pairedRows.count,
                  zip(legacyRows, pairedRows).allSatisfy({ pair in
                      pair.0.utf8.elementsEqual(pair.1.utf8)
                  }) else { return nil }
            var expected = 0
            for row in rows {
                guard !row.text.isEmpty, row.text.count <= 350,
                      row.text.utf8.elementsEqual(row.text.trimmingCharacters(in: .whitespacesAndNewlines).utf8)
                else { return nil }
                if let index = row.legacyIndex {
                    guard index == expected, legacyRows.indices.contains(index),
                          legacyRows[index].utf8.elementsEqual(row.text.utf8)
                    else { return nil }
                    expected += 1
                } else if row.text.rangeOfCharacter(from: .alphanumerics) != nil {
                    return nil
                }
            }
            guard expected == legacyRows.count else { return nil }
            return Self(source: legacySource, text: rows.map { $0.text })
        }
    }

    private enum State {
        case idle
        case loading(Ticket)
        case presented(Ticket, Display)
    }
    private var state: State = .idle

    func begin(source: Source, facts: Facts) -> Ticket? {
        guard case .idle = state, facts.admits(source) else { return nil }
        let ticket = Ticket(id: UUID(), rootEpoch: facts.rootEpoch,
                            shelfSession: facts.shelfSession, ownershipEpoch: facts.ownershipEpoch,
                            membershipEpoch: facts.membershipEpoch, source: source)
        state = .loading(ticket)
        return ticket
    }

    // Stale completion never closes or replaces a later presentation.
    // Matching request with downgraded facts retires, never retries.
    @discardableResult
    func complete(_ returned: Ticket, display: Display?, facts: Facts) -> Bool {
        guard case .loading(let current) = state, current == returned else { return false }
        guard current.matches(facts), let display, display.source == current.source else {
            state = .idle
            return false
        }
        state = .presented(current, display)
        return true
    }

    // Only the current owner may call this with fresh facts. Any owner,
    // membership, sheet, navigation, or presentation change retires. The
    // caller must also cancel pending parse and never mount stale content.
    func observeCurrent(_ facts: Facts) {
        switch state {
        case .idle: return
        case .loading(let ticket), .presented(let ticket, _):
            if !ticket.matches(facts) { state = .idle }
        }
    }

    // No automatic shelf reopen, navigation, progress, or focus restoration.
    // A mismatched dismissal must not retire a newer session.
    func dismiss(_ returned: Ticket) {
        switch state {
        case .idle: return
        case .loading(let ticket), .presented(let ticket, _):
            if ticket == returned { state = .idle }
        }
    }

    // Presentation receives only text, never a row id or authority. Check
    // fresh owner facts at mount/update; nil means no presentation.
    func currentDisplay(facts: Facts) -> [String]? {
        // Even a mount/read observation retires a mismatched generation.
        // Reappearance of matching facts cannot resurrect the old preview.
        observeCurrent(facts)
        guard case .presented(_, let display) = state else { return nil }
        return display.text
    }
}
