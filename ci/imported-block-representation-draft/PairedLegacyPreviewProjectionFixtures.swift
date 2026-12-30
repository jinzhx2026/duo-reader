import Foundation

// Standalone dormant projection contract; no reader, write, or I/O.
@main
struct PairedLegacyPreviewProjectionFixtures {
    typealias P = PairedLegacyPreviewProjection
    static func main() {
        let source = P.SourceIdentity(key: "owned.e\u{0301}", digest: "checked-digest", revision: "import-1:checked-digest")
        let opening = UUID(), progress = UUID()
        let rows = ["甲 e\u{0301}", "后文", "后文"]
        let headings = [0: 1]
        let display: [P.Row] = [
            .init(text: rows[0], legacyIndex: 0),
            .init(text: "👩‍💻", legacyIndex: nil),
            .init(text: "——", legacyIndex: nil),
            .init(text: rows[1], legacyIndex: 1),
            .init(text: rows[2], legacyIndex: 2)
        ]
        let owner = P.OwnerAnchor(source: source, opening: opening, progress: progress, legacyIndex: 2, legacyText: rows[2])
        func project(old: P.SourceIdentity? = nil, pair: P.SourceIdentity? = nil,
                     paired: [String]? = nil, h: [Int: Int]? = nil, d: [P.Row]? = nil,
                     anchor: P.OwnerAnchor? = nil) -> P? {
            P.prepare(oldSource: old ?? source, oldRows: rows, oldHeadings: headings,
                      pairedSource: pair ?? source, pairedRows: paired ?? rows,
                      pairedHeadings: h ?? headings, display: d ?? display, owner: anchor ?? owner)
        }
        guard let preview = project() else { preconditionFailure("paired mapping refused") }
        precondition(preview.displayText.map { Array($0.utf8) } == display.map { Array($0.text.utf8) })
        precondition(preview.stillMatchesUnchangedOwner(owner))
        let wrongKey = P.SourceIdentity(key: "owned.\u{00E9}", digest: source.digest, revision: source.revision)
        precondition(source.key == wrongKey.key && project(pair: wrongKey) == nil)
        precondition(project(pair: .init(key: source.key, digest: "other", revision: source.revision)) == nil)
        precondition(project(pair: .init(key: source.key, digest: source.digest, revision: "other")) == nil)
        precondition(project(paired: ["甲 \u{00E9}", "后文", "后文"]) == nil)
        precondition(project(h: [1: 1]) == nil)
        precondition(project(d: Array(display.dropLast())) == nil)
        var bad = display
        bad[1] = .init(text: "重复", legacyIndex: nil)
        precondition(project(d: bad) == nil)
        bad = display; bad[1] = .init(text: " ", legacyIndex: nil)
        precondition(project(d: bad) == nil)
        bad = display; bad[1] = .init(text: String(repeating: "—", count: 351), legacyIndex: nil)
        precondition(project(d: bad) == nil)
        bad = display; bad[3] = .init(text: rows[1], legacyIndex: 2)
        precondition(project(d: bad) == nil)
        bad = display; bad[0] = .init(text: "甲 \u{00E9}", legacyIndex: 0)
        precondition(project(d: bad) == nil)
        let oldOwner = P.OwnerAnchor(source: source, opening: opening, progress: progress, legacyIndex: 1, legacyText: rows[1])
        precondition(!preview.stillMatchesUnchangedOwner(oldOwner)) // same text, different row
        let newOpening = P.OwnerAnchor(source: source, opening: UUID(), progress: progress, legacyIndex: 2, legacyText: rows[2])
        let newProgress = P.OwnerAnchor(source: source, opening: opening, progress: UUID(), legacyIndex: 2, legacyText: rows[2])
        precondition(!preview.stillMatchesUnchangedOwner(newOpening) && !preview.stillMatchesUnchangedOwner(newProgress))
        let staleText = P.OwnerAnchor(source: source, opening: opening, progress: progress, legacyIndex: 2, legacyText: "其他")
        precondition(project(anchor: staleText) == nil && !preview.stillMatchesUnchangedOwner(staleText))
        print("DUO_PAIRED_LEGACY_PREVIEW_PROJECTION_SOURCE_FIXTURE_OK")
    }
}
