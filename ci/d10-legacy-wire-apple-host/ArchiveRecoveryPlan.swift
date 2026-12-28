import Foundation

// The actor owns publication and the manifest write; this value is the exact
// immutable selection and catalog witness used by the real restore path.
struct ArchiveRecoveryPlan {
    enum Outcome: Equatable { case stale, publicationFailed, restored }

    private struct Entry: Equatable {
        let book: OwnedVolume
        let position: Int
        let batch: UUID
        init(_ entry: RemovedVolume) {
            book = entry.book; position = entry.position; batch = entry.batch
        }
    }

    private struct Stamp: Equatable {
        let groups: [StackGroup]
        let volumes: [OwnedVolume]
        let automatic: Bool
        let removedWasNil: Bool
        let bin: [Entry]
        init(_ index: CollectionIndex) {
            groups = index.groups; volumes = index.volumes; automatic = index.automatic
            removedWasNil = index.removed == nil; bin = index.bin.map(Entry.init)
        }
    }

    private let ids: Set<String>
    private let generation: UUID
    private let stamp: Stamp
    private let entries: [Entry]

    static func validHistory(_ index: CollectionIndex) -> Bool {
        let live = index.volumes.map(\.id), archived = index.bin.map(\.id)
        let liveSet = Set(live), binSet = Set(archived)
        let groupIDs = index.groups.map(\.id)
        let groups = Set(groupIDs)
        return liveSet.count == live.count && binSet.count == archived.count &&
            liveSet.isDisjoint(with: binSet) &&
            groups.count == groupIDs.count && groups.contains("inbox") &&
            index.volumes.allSatisfy { groups.contains($0.group) }
    }

    // An out-of-date multi-selection must not silently archive a subset.
    static func canArchive(_ ids: Set<String>, in index: CollectionIndex) -> Bool {
        !ids.isEmpty && validHistory(index) && ids.isSubset(of: Set(index.volumes.map(\.id)))
    }

    // A digest identifies bytes, but the admitted edition also includes its
    // original format. Never consume an incoming copy under a different
    // extension, even if a parser happens to accept identical bytes.
    static func acceptsDuplicate(_ book: OwnedVolume, id: String, incoming: URL) -> Bool {
        let ext = incoming.pathExtension
        return incoming.isFileURL && book.id == id && ["txt", "epub", "pdf", "docx"].contains(ext) &&
            book.file == id + "." + ext
    }

    init?(_ ids: Set<String>, in index: CollectionIndex, generation: UUID) {
        guard !ids.isEmpty, Self.validHistory(index) else { return nil }
        let selected = index.bin.filter { ids.contains($0.id) }
        guard selected.count == ids.count, Set(selected.map(\.id)) == ids else { return nil }
        self.ids = ids; self.generation = generation
        stamp = Stamp(index); entries = selected.map(Entry.init)
    }

    var originals: [(String, String)] {
        entries.map { ($0.book.id, $0.book.file) }
    }

    // No mutation until all exact proofs still name these selected files, the
    // catalog generation AND entire exact stamp still match, and the model
    // produces a complete non-duplicated candidate. Only the caller's one
    // atomic manifest publication can commit the candidate.
    func commit(current: CollectionIndex, generation: UUID, proofs: [ArchiveFileCheck.Proof],
                root: URL, incoming: (URL, ArchiveFileCheck.Proof)? = nil,
                publish: (CollectionIndex) -> Bool) -> Outcome {
        guard !Task.isCancelled, generation == self.generation, Stamp(current) == stamp,
              Self.validHistory(current), proofs.count == entries.count,
              zip(proofs, entries).allSatisfy({ pair in
                  pair.0.id == pair.1.book.id && pair.0.file == pair.1.book.file &&
                      ArchiveFileCheck.stillMatches(root: root, proof: pair.0)
              }) else { return .stale }
        if let (url, proof) = incoming {
            guard entries.count == 1, proof.id == entries[0].book.id, proof.file == entries[0].book.file,
                  ArchiveFileCheck.stillMatchesIncoming(url, proof: proof) else { return .stale }
        }
        var candidate = current
        candidate.recover(ids)
        let live = Set(current.volumes.map(\.id)), archived = Set(current.bin.map(\.id))
        guard Self.validHistory(candidate),
              candidate.volumes.count == current.volumes.count + ids.count,
              candidate.bin.count == current.bin.count - ids.count,
              Set(candidate.volumes.map(\.id)) == live.union(ids),
              Set(candidate.bin.map(\.id)) == archived.subtracting(ids) else { return .stale }
        return publish(candidate) ? .restored : .publicationFailed
    }
}
