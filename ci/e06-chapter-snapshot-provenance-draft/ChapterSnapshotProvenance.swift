import Foundation

/// Optional immutable metadata belonging to one digest-verified imported
/// snapshot. This is paragraph identity, never evidence of display or reading.
struct ChapterSnapshotProvenance: Sendable {
    struct Chapter: Equatable, Sendable {
        let sourceDigest: String
        let sourceRevision: String
        let mappingVersion: String
        // Exact archive path and manifest ID bytes, not canonical String equality.
        let pathUTF8: Data
        let spineIDUTF8: Data
        let label: String
        let paragraphs: Range<Int>
    }

    enum Availability: Equatable, Sendable {
        case sourceUnavailable
        case noVerifiedChapter
        // A valid mapping alone may NEVER imply a visible sentence or a
        // chapter-end event. There is deliberately no ready/summary case.
        case needsVerifiedDisplay(Chapter)
    }

    static let mappingVersion = "epub-chapter-provenance-v2"
    private let chapters: [Chapter]

    static func bind(_ metadata: EPUBChapterProvenance?, verifiedDigest: String,
                     expectedDigest: String, sourceRevision: String,
                     paragraphCount: Int) -> Self? {
        let digest = verifiedDigest.utf8
        guard digest.count == 64,
              digest.allSatisfy({ (48...57).contains($0) || (97...102).contains($0) }),
              digest.elementsEqual(expectedDigest.utf8),
              sourceRevision.utf8.elementsEqual(("import-1:" + expectedDigest).utf8),
              paragraphCount > 0, let metadata, !metadata.chapters.isEmpty,
              metadata.chapters.count <= 256 else { return nil }

        var previousEnd = 0
        var paths = Set<Data>(), ids = Set<Data>()
        var canonicalPaths = Set<String>(), canonicalIDs = Set<String>()
        var bound: [Chapter] = []
        for chapter in metadata.chapters {
            let path = Data(chapter.path.utf8), id = Data(chapter.spineID.utf8)
            let range = chapter.paragraphs
            // Repeat, overlap, out-of-bounds or ambiguous archive identity
            // invalidate the entire optional sidecar; gaps are legitimate
            // nonchapter front matter and must not be relabelled.
            guard !path.isEmpty, !id.isEmpty, !chapter.label.isEmpty,
                  chapter.label.count <= 160,
                  paths.insert(path).inserted, ids.insert(id).inserted,
                  canonicalPaths.insert(chapter.path).inserted,
                  canonicalIDs.insert(chapter.spineID).inserted,
                  !range.isEmpty, range.lowerBound >= previousEnd,
                  range.upperBound <= paragraphCount else { return nil }
            bound.append(Chapter(sourceDigest: expectedDigest, sourceRevision: sourceRevision,
                                 mappingVersion: mappingVersion, pathUTF8: path, spineIDUTF8: id,
                                 label: chapter.label, paragraphs: range))
            previousEnd = range.upperBound
        }
        return Self(chapters: bound)
    }

    /// Called only after the owning snapshot checks its exact live source.
    /// A positive mapping is still explicitly unavailable for local extracts.
    func availability(at paragraph: Int, currentSourceMatches: Bool) -> Availability {
        guard currentSourceMatches else { return .sourceUnavailable }
        guard let chapter = chapters.first(where: { $0.paragraphs.contains(paragraph) })
        else { return .noVerifiedChapter }
        return .needsVerifiedDisplay(chapter)
    }
}
