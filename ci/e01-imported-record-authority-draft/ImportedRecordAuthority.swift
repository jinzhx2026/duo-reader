import Foundation

// DORMANT CONTRACT IMPLEMENTATION: proposed in CollectionStore.swift, not an app source.
// Does not authenticate a paragraph or issue capturedRevision; that is the separate source verifier.
@MainActor
private final class ImportedRecordAuthority {
    enum Failure: Error {
        case staleSession, invalidRecord, invalidCount, staleTicket, cancelled
        case writeUnconfirmed
    }

    struct Session {
        fileprivate let owner: UUID
        fileprivate let key: String
        fileprivate let lifetime: UUID
    }

    struct Version {
        fileprivate let session: Session
        fileprivate let mutation: UUID
        fileprivate let data: Data?
    }

    struct Snapshot {
        let record: ReadingRecord
        let version: Version
    }

    private struct Epoch {
        var lifetime = UUID()
        var mutation = UUID()
    }

    private let owner = UUID()
    private var epochs: [String: Epoch] = [:]

    // CollectionStore alone supplies keys after checking the exact live volume.
    func begin(_ key: String) -> Session {
        let epoch = epochs[key] ?? Epoch()
        epochs[key] = epoch
        return Session(owner: owner, key: key, lifetime: epoch.lifetime)
    }

    // Called at a manifest membership transition before publishing the new index,
    // and on successful permanent purge. Never invalidate only by comparing raw Data.
    func invalidate(_ key: String) {
        epochs[key] = Epoch()
    }

    private func epoch(_ session: Session) throws -> Epoch {
        guard session.owner == owner, let value = epochs[session.key],
              value.lifetime == session.lifetime else { throw Failure.staleSession }
        return value
    }

    private func raw(_ key: String, store: UserDefaults) throws -> Data? {
        guard let object = store.object(forKey: key) else { return nil }
        guard let data = object as? Data else { throw Failure.invalidRecord }
        return data
    }

    // No ReadingRecord.load here: its normal recovery/clamping would erase invalid
    // stored evidence while a new mutation was being attempted.
    private func validate(_ record: ReadingRecord, count: Int) throws {
        guard count > 0 else { throw Failure.invalidCount }
        let valid: (Int) -> Bool = { (0..<count).contains($0) }
        guard record.paragraphCount == nil || record.paragraphCount == count,
              valid(record.page),
              record.bookmarks.allSatisfy(valid),
              record.seen.allSatisfy(valid),
              record.notes.keys.allSatisfy(valid) else { throw Failure.invalidRecord }
        let indices = (record.extracts ?? []).map(\.index)
        guard indices.allSatisfy(valid), Set(indices).count == indices.count else {
            throw Failure.invalidRecord
        }
    }

    // Conservative round-trip screen: refuse a decodable future/unknown field,
    // duplicate Set entry, or explicit null that would otherwise be discarded.
    // This intentionally rejects some representable legacy encodings rather than
    // silently deleting their bytes. JSONSerialization does not prove duplicate
    // object-key rejection; that is a separate raw-parser/compatibility gate.
    private func canonical(_ data: Data) throws -> Data {
        guard var object = try JSONSerialization.jsonObject(with: data) as? [String: Any] else {
            throw Failure.invalidRecord
        }
        for key in ["bookmarks", "visited"] where object[key] != nil {
            guard let values = object[key] as? [Int] else { throw Failure.invalidRecord }
            object[key] = values.sorted()
        }
        return try JSONSerialization.data(withJSONObject: object, options: [.sortedKeys])
    }

    func snapshot(_ session: Session, count: Int, store: UserDefaults) throws -> Snapshot {
        let current = try epoch(session)
        guard count > 0 else { throw Failure.invalidCount }
        let data = try raw(session.key, store: store)
        let record: ReadingRecord
        if let data {
            guard let decoded = try? JSONDecoder().decode(ReadingRecord.self, from: data) else {
                throw Failure.invalidRecord
            }
            guard try canonical(data) == canonical(JSONEncoder().encode(decoded)) else {
                throw Failure.invalidRecord
            }
            record = decoded
        } else {
            record = ReadingRecord()
        }
        try validate(record, count: count)
        return Snapshot(record: record,
                        version: Version(session: session, mutation: current.mutation, data: data))
    }

    private func matches(_ old: Version, _ current: Version) -> Bool {
        old.session.owner == current.session.owner &&
        old.session.key == current.session.key &&
        old.session.lifetime == current.session.lifetime &&
        old.mutation == current.mutation && old.data == current.data
    }

    // Keep this core private to the CollectionStore's narrowly typed mutation
    // wrappers. Never accept a replacement whole record from a cached View.
    // expected=nil: rebase a typed progress/dwell delta on the latest valid record.
    // expected!=nil: the exact source/note editor's expected version, after its
    // independent immutable source verification and explicit save/delete intent.
    // No await and no user callback between final compare and the UserDefaults set.
    func mutate(_ session: Session, count: Int, expected: Version?,
                store: UserDefaults, delta: (inout ReadingRecord) throws -> Void) throws -> Snapshot {
        guard !Task.isCancelled else { throw Failure.cancelled }
        let before = try snapshot(session, count: count, store: store)
        if let expected, !matches(expected, before.version) { throw Failure.staleTicket }
        var record = before.record
        try delta(&record)
        try validate(record, count: count)
        let encoded = try JSONEncoder().encode(record)
        guard !Task.isCancelled else { throw Failure.cancelled }
        let current = try epoch(session)
        let now = Version(session: session, mutation: current.mutation,
                          data: try raw(session.key, store: store))
        guard matches(before.version, now) else { throw Failure.staleTicket }
        guard !Task.isCancelled else { throw Failure.cancelled }

        // Burn the prior version even if the target bytes are identical. A→B→A
        // through this authority cannot revive an old editor ticket.
        var next = current
        next.mutation = UUID()
        epochs[session.key] = next
        store.set(encoded, forKey: session.key)
        // This checks in-process observation only. If unconfirmed, caller must
        // reload authoritative state, not say "cancelled/no change" or retry blind.
        guard (try? epoch(session))?.mutation == next.mutation,
              (try? raw(session.key, store: store)) == encoded else {
            throw Failure.writeUnconfirmed
        }
        return Snapshot(record: record, version: Version(session: session,
                        mutation: next.mutation, data: encoded))
    }
}

