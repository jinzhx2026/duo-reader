import Foundation

// Dormant synthetic projection only, no App entry, authorization or storage.
// CitationReview.swift 0ef0b53816dbef37132516bf0026410427b60ac6
// CitationDecision.swift 7c6a635c9510b3923a0820953790599485fa18ee
// e01-strict-citation-group recipe aabadc00943dfdf223a7b24615e43b71407f19a1
// (projected post a735ed1387427f14b3a49b9cba97c5e62a08c166)
// MATCHED_PAIR_ENUMERATION_BOUNDARY.review.md 9487291d4c3d0ad569583d0f5e432eb05b936dea
// Standalone uncompiled/unexecuted. No App or CI wiring.
private enum Relation: Equatable { case distinguish, alias, translation }
private struct Evidence {
    var key, title, revision, sentence: String
    var paragraph: Int
}
private struct Pair {
    var relation: Relation
    var left, right: Evidence
}
// Only immutable fixture rows. Counts are synthetic bounds, not owner evidence.
private struct Row {
    let evidence: Evidence
    let paragraphCount: Int
}
private struct SyntheticAssumption {
    let left, right, final: Bool
}
private let glossary: [(String, String, Relation)] = [
    ("苹果是一种水果。", "苹果是一家科技公司。", .distinguish),
    ("番茄又称西红柿。", "西红柿又称番茄。", .alias),
    ("光合作用的英文是 photosynthesis。", "Photosynthesis means 光合作用。", .translation)
]
private func bytes(_ a: String, _ b: String) -> Bool {
    a.utf8.elementsEqual(b.utf8)
}
private func exact(_ a: Evidence, _ b: Evidence) -> Bool {
    bytes(a.key, b.key) && bytes(a.title, b.title) && bytes(a.revision, b.revision) &&
    bytes(a.sentence, b.sentence) && a.paragraph == b.paragraph
}
private func valid(_ row: Row) -> Bool {
    let e = row.evidence
    return !e.key.isEmpty && !e.title.isEmpty && !e.revision.isEmpty &&
        e.paragraph >= 0 && e.paragraph < row.paragraphCount
}
// Caller would already need all existing gates. This synthetic Bool tuple is
// solely a negative-control switch, NOT a replacement for any real gate.
private func project(_ selected: Pair, left: Row, right: Row,
                     assumed: SyntheticAssumption) -> Pair? {
    guard assumed.left, assumed.right, assumed.final,
          valid(left), valid(right), left.evidence.key != right.evidence.key,
          exact(selected.left, left.evidence), exact(selected.right, right.evidence),
          glossary.contains(where: { bytes($0.0, left.evidence.sentence) &&
              bytes($0.1, right.evidence.sentence) && $0.2 == selected.relation })
    else { return nil }
    return Pair(relation: selected.relation, left: left.evidence, right: right.evidence)
}
@main enum MatchedPairProjectionChecks {
    static func main() {
        let assumed = SyntheticAssumption(left: true, right: true, final: true)
        for (first, second, relation) in glossary {
            for (n, combinations) in [(1, 1), (2, 4), (64, 4096)] {
                // N occurrences per book imply N² theoretical distinct pairs.
                // No full list is enumerated; only two selected fixture rows.
                precondition(n * n == combinations)
                let a = Evidence(key: "A", title: "e\u{301}", revision: "r1", sentence: first, paragraph: n - 1)
                let b = Evidence(key: "B", title: "B", revision: "r2", sentence: second, paragraph: 0)
                let p = Pair(relation: relation, left: a, right: b)
                let l = Row(evidence: a, paragraphCount: n), r = Row(evidence: b, paragraphCount: n)
                func matches(_ p: Pair, _ l: Row, _ r: Row) -> Bool {
                    project(p, left: l, right: r, assumed: assumed) != nil
                }
                if let fresh = project(p, left: l, right: r, assumed: assumed) {
                    precondition(exact(fresh.left, a) && exact(fresh.right, b) && fresh.relation == relation)
                } else { preconditionFailure("expected exact pair") }
                var changed = p
                changed.left.title = "\u{e9}" // canonical equal, not byte equal
                precondition(changed.left.title == a.title && !matches(changed, l, r))
                changed = p; changed.left.revision = "stale"; precondition(!matches(changed, l, r))
                changed = p; changed.right.key = "C"; precondition(!matches(changed, l, r))
                changed = p; changed.right.paragraph = n; precondition(!matches(changed, l, r))
                changed = p; changed.left.sentence += " "; precondition(!matches(changed, l, r))
                changed = p; changed.relation = relation == .alias ? .translation : .alias
                precondition(!matches(changed, l, r))
                precondition(!matches(Pair(relation: relation, left: b, right: a), r, l))
                var same = b; same.key = a.key
                precondition(!matches(Pair(relation: relation, left: a, right: same), l, Row(evidence: same, paragraphCount: n)))
                var negative = a; negative.paragraph = -1
                precondition(!matches(Pair(relation: relation, left: negative, right: b), Row(evidence: negative, paragraphCount: n), r))
                precondition(!matches(p, Row(evidence: a, paragraphCount: n - 1), r))
                for rejected in [SyntheticAssumption(left: false, right: true, final: true),
                                 SyntheticAssumption(left: true, right: false, final: true),
                                 SyntheticAssumption(left: true, right: true, final: false)] {
                    precondition(project(p, left: l, right: r, assumed: rejected) == nil)
                }
            }
        }
        print("F04_MATCHED_PAIR_SYNTHETIC_PROJECTION_ONLY_OK")
    }
}
