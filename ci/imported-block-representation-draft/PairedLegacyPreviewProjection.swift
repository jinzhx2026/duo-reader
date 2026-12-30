import Foundation

// Dormant presentation-only policy. Owner must first issue exact read-only
// snapshots from the same checked source, freeze legacy progress, suppress
// automatic reader mutations, and validate actual lease/progress identities.
// No controller, writer, navigation destination, or scroll binding here.
struct PairedLegacyPreviewProjection {
    struct SourceIdentity {
        let key: String
        let digest: String
        let revision: String
        func matches(_ other: Self) -> Bool {
            key.utf8.elementsEqual(other.key.utf8) &&
            digest.utf8.elementsEqual(other.digest.utf8) &&
            revision.utf8.elementsEqual(other.revision.utf8)
        }
    }

    // Opening/progress generation must be owned by the reader, not minted
    // by the preview or accepted from a displayed row.
    struct OwnerAnchor {
        let source: SourceIdentity
        let opening: UUID
        let progress: UUID
        let legacyIndex: Int
        let legacyText: String
        func matches(_ other: Self) -> Bool {
            source.matches(other.source) && opening == other.opening &&
            progress == other.progress && legacyIndex == other.legacyIndex &&
            legacyText.utf8.elementsEqual(other.legacyText.utf8)
        }
    }

    struct Row {
        let text: String
        let legacyIndex: Int?
    }

    // Presentation consumers get text only; no legacy index, PageAddress,
    // source quote, callback, or mutable authority attached to any row.
    let displayText: [String]
    private let owner: OwnerAnchor

    static func prepare(
        oldSource: SourceIdentity, oldRows: [String], oldHeadings: [Int: Int],
        pairedSource: SourceIdentity, pairedRows: [String], pairedHeadings: [Int: Int],
        display: [Row], owner: OwnerAnchor
    ) -> Self? {
        guard !oldSource.key.isEmpty, !oldSource.digest.isEmpty, !oldSource.revision.isEmpty,
              oldSource.matches(pairedSource), owner.source.matches(oldSource),
              !oldRows.isEmpty, oldRows.count <= 100000,
              !display.isEmpty, display.count <= 100000,
              oldRows.indices.contains(owner.legacyIndex),
              oldRows[owner.legacyIndex].utf8.elementsEqual(owner.legacyText.utf8),
              oldHeadings == pairedHeadings, oldRows.count == pairedRows.count,
              zip(oldRows, pairedRows).allSatisfy({ pair in
                  pair.0.utf8.elementsEqual(pair.1.utf8)
              })
        else { return nil }
        var expected = 0
        for row in display {
            let trimmed = row.text.trimmingCharacters(in: .whitespacesAndNewlines)
            guard !trimmed.isEmpty, row.text.utf8.elementsEqual(trimmed.utf8), row.text.count <= 350 else { return nil }
            if row.legacyIndex == nil, row.text.rangeOfCharacter(from: .alphanumerics) != nil { return nil }
            if let index = row.legacyIndex {
                guard index == expected, oldRows.indices.contains(index),
                      oldRows[index].utf8.elementsEqual(row.text.utf8)
                else { return nil }
                expected += 1
            }
        }
        guard expected == oldRows.count else { return nil }
        return Self(displayText: display.map { $0.text }, owner: owner)
    }

    // Equality is an in-memory predicate only. It does not rebind, seek,
    // refresh, write, prove that an actual viewport was restored, or permit
    // stale callbacks to act. False means retire preview without automatic
    // restore; controller must reconcile against its own current authority.
    func stillMatchesUnchangedOwner(_ current: OwnerAnchor) -> Bool {
        owner.matches(current)
    }
}
