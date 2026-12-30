import Foundation

/// Dormant Foundation fixture authority, not an App owner or production
/// store. No standard preference domain. Leases prove only cooperation
/// inside this particular MainActor instance, never cross-process CAS/ABA.
@MainActor
final class BundledRecordFixtureAuthority {
    typealias Source = BundledLibrarySourceAdmission
    enum Route: Equatable { case reader, library }
    struct Lease: Equatable {
        fileprivate let instance: UUID
        fileprivate let owner: UUID
        fileprivate let generation: UUID
        fileprivate let key: String
    }
    struct Version: Equatable {
        fileprivate let generation: UUID
        fileprivate let revision: UInt64
    }
    struct WindowTicket: Equatable {
        fileprivate let instance: UUID
        fileprivate let generation: UUID
        fileprivate let nonce: UUID
    }
    struct Snapshot: Equatable {
        let record: ReadingRecord
        let version: Version
    }
    struct Opening {
        let lease: Lease
        let snapshot: Snapshot
    }
    enum Rejection: Error, Equatable {
        case invalidSource, occupied, missingOrMalformed, incompatibleRecord
        case notCurrent, staleVersion, staleRaw, wrongRoute, invalidWindow, invalidIntent
        case revisionExhausted, inconsistentProposal
    }
    enum Outcome: Equatable {
        case rejected(Rejection)
        case unchanged(Snapshot)
        case committed(Snapshot)
        // A write may have occurred. Retire the lease; no rollback/retry.
        case reconciliationRequired
    }

    private struct WindowState {
        let ticket: WindowTicket
        let version: Version
        let anchor: Int
        let spread: Bool
    }
    private struct Entry {
        let lease: Lease
        let route: Route
        let count: Int
        let editionID: UUID
        let source: LibraryText // exact canonical source retained for this lease
        var raw: Data
        var snapshot: Snapshot
        var window: WindowState?
    }

    private let instance = UUID()
    private let suiteName: String
    private let store: UserDefaults
    private var entries: [String: Entry] = [:]

    // Isolated test-suite path only. The argument is never a live domain,
    // arbitrary standard-store selector or a production owner credential.
    init?(fixtureSuiteName: String) {
        let prefix = "duo.isolated.bundled-authority."
        guard fixtureSuiteName.hasPrefix(prefix) else { return nil }
        let tail = String(fixtureSuiteName.dropFirst(prefix.count))
        guard let id = UUID(uuidString: tail), id.uuidString == tail,
              let store = UserDefaults(suiteName: fixtureSuiteName) else { return nil }
        self.suiteName = fixtureSuiteName
        self.store = store
    }

    // Read this exact persistent domain only, not global/registration fallbacks.
    private func raw(_ key: String) -> Data? {
        store.persistentDomain(forName: suiteName)?[key] as? Data
    }

    private func exact(_ a: String, _ b: String) -> Bool { a.utf8.elementsEqual(b.utf8) }
    private func exact(_ a: [String], _ b: [String]) -> Bool {
        a.count == b.count && zip(a, b).allSatisfy { exact($0.0, $0.1) }
    }
    private func canonical(_ edition: Source.Edition) -> LibraryText? {
        let samples: [(key: String, title: String, author: String, text: LibraryText)] = [
            ("reader.sample.mist", "雾港来信", "林晚舟", .harbor),
            ("reader.sample.river", "长河落日", "沈砚秋", .river),
            ("reader.sample.night", "夜行手记", "苏蔓青", .night),
            ("reader.sample.hills", "纸上山河", "陈汀洲", .maps)
        ]
        guard let sample = samples.first(where: { exact($0.key, edition.key) }),
              !edition.isOwned, !edition.isPreparedImport,
              exact(sample.title, edition.title), exact(sample.author, edition.author),
              exact(sample.text.pages, edition.text.pages),
              exact(sample.text.subjects, edition.text.subjects) else { return nil }
        return sample.text
    }
    private func valid(_ record: ReadingRecord, count: Int) -> Bool {
        record.paragraphCount == nil && record.continuous != true && count > 0 &&
            (0..<count).contains(record.page) &&
            record.bookmarks.allSatisfy({ (0..<count).contains($0) }) &&
            record.seen.allSatisfy({ (0..<count).contains($0) }) &&
            record.notes.keys.allSatisfy({ (0..<count).contains($0) }) &&
            (record.extracts ?? []).allSatisfy({ (0..<count).contains($0.index) })
    }

    // Pure fixture owner projection only. The real root must later issue
    // owners from actual presentation/route events across all windows.
    func acquire(_ edition: Source.Edition, owner: UUID, route: Route) -> Result<Opening, Rejection> {
        guard let source = canonical(edition) else { return .failure(.invalidSource) }
        let key = edition.key
        guard entries[key] == nil else { return .failure(.occupied) }
        guard let raw = self.raw(key),
              let record = try? StrictReadingRecordJSON.readingRecord(from: raw)
        else { return .failure(.missingOrMalformed) }
        guard valid(record, count: source.pages.count) else { return .failure(.incompatibleRecord) }
        let lease = Lease(instance: instance, owner: owner, generation: UUID(), key: key)
        let snapshot = Snapshot(record: record, version: Version(generation: lease.generation, revision: 0))
        entries[key] = Entry(lease: lease, route: route, count: source.pages.count,
                             editionID: edition.editionID, source: source,
                             raw: raw, snapshot: snapshot, window: nil)
        return .success(Opening(lease: lease, snapshot: snapshot))
    }

    func retire(_ lease: Lease) {
        guard let live = entries[lease.key], live.lease == lease else { return }
        entries.removeValue(forKey: lease.key)
    }

    // A stale/foreign token cannot invalidate a current owner. A matched
    // current lease that observes a differing actual raw record retires.
    private func current(_ lease: Lease, _ expected: Version) -> Result<Entry, Rejection> {
        guard lease.instance == instance, let entry = entries[lease.key], entry.lease == lease
        else { return .failure(.notCurrent) }
        guard entry.snapshot.version == expected else { return .failure(.staleVersion) }
        guard raw(lease.key) == entry.raw else {
            retire(lease)
            return .failure(.staleRaw)
        }
        return .success(entry)
    }

    // A real owner later issues only on committed visible renderer events.
    // In this fixture a minted window is not proof of actual mounted pixels.
    func designateWindow(_ lease: Lease, expected: Version, anchor: Int,
                         spread: Bool) -> Result<WindowTicket, Rejection> {
        switch current(lease, expected) {
        case .failure(let error): return .failure(error)
        case .success(var entry):
            guard entry.route == .reader else { return .failure(.wrongRoute) }
            guard anchor == entry.snapshot.record.page else { return .failure(.invalidWindow) }
            let ticket = WindowTicket(instance: instance, generation: lease.generation, nonce: UUID())
            entry.window = WindowState(ticket: ticket, version: expected, anchor: anchor, spread: spread)
            entries[lease.key] = entry
            return .success(ticket)
        }
    }
    func retireWindow(_ lease: Lease, ticket: WindowTicket) {
        guard var entry = entries[lease.key], entry.lease == lease,
              entry.window?.ticket == ticket else { return }
        entry.window = nil
        entries[lease.key] = entry
    }

    func selectFixedPage(_ lease: Lease, expected: Version, target: Int) -> Outcome {
        switch current(lease, expected) {
        case .failure(let error): return .rejected(error)
        case .success(let entry):
            guard entry.route == .reader else { return .rejected(.wrongRoute) }
            guard (0..<entry.count).contains(target) else { return .rejected(.invalidIntent) }
            do {
                let result = try StrictReadingRecordJSON.proposeFixedPageToken(
                    in: entry.raw, count: entry.count, expected: entry.snapshot.record.page, target: target)
                switch result {
                case .unchanged: return .unchanged(entry.snapshot)
                case .replacement(let bytes): return commit(entry, replacement: bytes)
                }
            } catch { return .rejected(.inconsistentProposal) }
        }
    }

    func visitFixed(_ lease: Lease, expected: Version, ticket: WindowTicket) -> Outcome {
        switch current(lease, expected) {
        case .failure(let error): return .rejected(error)
        case .success(var entry):
            guard entry.route == .reader else { return .rejected(.wrongRoute) }
            guard let window = entry.window, window.ticket == ticket,
                  window.version == expected, window.anchor == entry.snapshot.record.page
            else { return .rejected(.invalidWindow) }
            // Consume this exact window once before the scoped proposal.
            entry.window = nil
            entries[lease.key] = entry
            do {
                let result = try StrictReadingRecordJSON.proposeFixedVisitedAppend(
                    in: entry.raw, count: entry.count, expected: window.anchor,
                    spread: window.spread, allowMissingVisited: true)
                switch result {
                case .unchanged: return .unchanged(entry.snapshot)
                case .replacement(let bytes): return commit(entry, replacement: bytes)
                }
            } catch { return .rejected(.inconsistentProposal) }
        }
    }

    // Private typed callers only; no public proposal bytes/closure submission.
    // All operations synchronous on MainActor, including exact final pre-read
    // and same-suite readback. This is not disk durability or external CAS.
    private func commit(_ entry: Entry, replacement: Data) -> Outcome {
        let lease = entry.lease
        guard let live = entries[lease.key], live.lease == lease,
              live.snapshot.version == entry.snapshot.version, live.raw == entry.raw
        else { return .rejected(.notCurrent) }
        guard entry.snapshot.version.revision < UInt64.max else {
            retire(lease)
            return .rejected(.revisionExhausted)
        }
        guard replacement != entry.raw,
              let decoded = try? StrictReadingRecordJSON.readingRecord(from: replacement),
              valid(decoded, count: entry.count) else { return .rejected(.inconsistentProposal) }
        guard raw(lease.key) == entry.raw else {
            retire(lease)
            return .rejected(.staleRaw)
        }
        store.set(replacement, forKey: lease.key)
        // A failure here cannot establish no-write. Do not restore old bytes,
        // retry the write or keep operating under this generation.
        guard raw(lease.key) == replacement else {
            retire(lease)
            return .reconciliationRequired
        }
        var next = live
        next.raw = replacement
        next.snapshot = Snapshot(record: decoded, version: Version(
            generation: lease.generation, revision: entry.snapshot.version.revision + 1))
        next.window = nil
        entries[lease.key] = next
        return .committed(next.snapshot)
    }
}
