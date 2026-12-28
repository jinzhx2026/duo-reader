import Foundation

let stage = String(repeating: "1", count: 64)
let source = String(repeating: "2", count: 64)
let proof = MarkdownStageProof(origin: .verifiedLocalFiles, stageKey: stage, sourceKey: source, catalogGeneration: 7)
let bom = Data([0xef, 0xbb, 0xbf])
// The old trim discrepancy must actually be observable on this Apple SDK.
precondition(!CharacterSet.whitespacesAndNewlines.contains(UnicodeScalar(0xFEFF)!))

func check(_ raw: Data, empty: Bool) {
    let id = MarkdownAdmission.digest(raw)
    let snap = MarkdownVerifiedSnapshot(bytes: raw, archiveID: id, stableRegularTerminal: true, stageKey: stage, sourceKey: source)
    if empty {
        do {
            _ = try MarkdownPreview.prepare(raw, mode: .source)
            preconditionFailure("old parser admitted empty")
        } catch MarkdownPreview.Failure.empty {
            // Exact prior parser rejects whitespace and FEFF-only source.
        } catch {
            preconditionFailure("unexpected old parser failure")
        }
        // Replay only the actual old helper trim predicate, not the 21 cases.
        let body = raw.starts(with: bom) ? Data(raw.dropFirst(3)) : raw
        let decoded = String(data: body, encoding: .utf8)!
        precondition(!decoded.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty, "old trim discrepancy not observed")
    } else {
        guard case let .source(original) = try! MarkdownPreview.prepare(raw, mode: .source) else {
            preconditionFailure("old parser source")
        }
        precondition(Data(original.utf8) == raw)
    }
    precondition(MarkdownAdmission.evaluate(snap, proof: proof, canonicalName: id + ".md", liveGeneration: 7) == (empty ? .emptyContent : .admitted))
    precondition(snap.bytes == raw && MarkdownAdmission.digest(snap.bytes) == id)
}

check(Data(" \u{FEFF} \r\n".utf8), empty: true)
check(bom + Data(" \u{FEFF} \r\n".utf8), empty: true)
check(Data("A\u{FEFF}B\r\n".utf8), empty: false)
check(bom + Data("# 潮\u{FEFF}汐\r\n".utf8), empty: false)
print("MARKDOWN FEFF: 4 EXACT PARSER BOUNDARIES ONLY")
