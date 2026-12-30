import Foundation

// Public pins: ChapterSuggestions.swift 209b976f2912284f416a1d8d886ec741f31d309e
// README.md 7dbf8aba9fcea5a5ef15dd291a5556faab5be88d
// SUBJECT_RANKING_LITERAL_SCOPE.review.md 3a45defff04f125ed04b2585f92608d234519b01
// ExactIdentityChecks.swift 46884a19dd274a9fccc2969f4400178f3a60df88
// Independent ranking projection only. Neither policy is selected for the App.
// Inputs are already-eligible synthetic quotes; no extraction or source checks.
// Standalone, not compiled or executed here.
private enum SubjectPolicy { case literalBytes, canonicalGroup }
private struct Row {
    let offset: Int
    let quote: String
}
private struct SubjectScore {
    let groups: [[String]]
    init(_ subjects: [String], policy: SubjectPolicy) {
        var seen = Set<Data>()
        let terms = subjects.filter {
            !$0.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty &&
                seen.insert(Data($0.utf8)).inserted
        }
        switch policy {
        case .literalBytes: groups = terms.map { [$0] }
        case .canonicalGroup: groups = Array(Dictionary(grouping: terms, by: { $0 }).values)
        }
    }
    func score(_ quote: String) -> Int {
        groups.reduce(0) { sum, variants in
            sum + (variants.contains(where: { quote.range(of: $0, options: .literal) != nil }) ? 1 : 0)
        }
    }
    func ranked(_ rows: [Row]) -> [Row] {
        let ordered = rows.map { (row: $0, score: score($0.quote)) }.sorted {
            $0.score == $1.score ? $0.row.offset < $1.row.offset : $0.score > $1.score
        }
        var used = Set<Data>()
        var result: [Row] = []
        for item in ordered {
            if used.insert(Data(item.row.quote.utf8)).inserted {
                result.append(item.row)
                if result.count == 5 { break }
            }
        }
        return result
    }
}
@main struct SubjectRankingLiteralChecks {
    static func main() {
        let nfc = "é", nfd = "e\u{301}"
        precondition(nfc == nfd && Data(nfc.utf8) != Data(nfd.utf8))
        let both = nfc + " / " + nfd + "。"
        for policy in [SubjectPolicy.literalBytes, .canonicalGroup] {
            let x = SubjectScore([nfc], policy: policy)
            let y = SubjectScore([nfd], policy: policy)
            precondition(x.score(nfc) == 1 && x.score(nfd) == 0)
            precondition(y.score(nfc) == 0 && y.score(nfd) == 1)
            for order in [[nfc,nfd,nfc], [nfd,nfc,nfd]] {
                let s = SubjectScore(order + ["海岸", "海岸", " \n"], policy: policy)
                precondition(s.score(nfc) == 1 && s.score(nfd) == 1)
                precondition(s.score("海岸。") == 1 && s.score("空白。") == 0)
                precondition(s.score(nfc + " 海岸。") == 2)
                let exact = s.ranked([Row(offset: 2, quote: nfd), Row(offset: 1, quote: nfc), Row(offset: 3, quote: nfc)])
                precondition(exact.map(\.offset) == [1,2]) // exact quote dedup retains both forms
            }
        }
        let raw = SubjectScore([nfc,nfd,"海岸","灯塔"], policy: .literalBytes)
        let group = SubjectScore([nfd,nfc,"海岸","灯塔"], policy: .canonicalGroup)
        precondition(raw.score(both) == 2 && group.score(both) == 1)
        let rows = (0..<4).map { Row(offset: $0, quote: "海岸 灯塔 \($0)。") } +
            [Row(offset: 4, quote: both), Row(offset: 5, quote: nfc + " 海岸。")]
        precondition(raw.ranked(rows).map(\.offset) == [0,1,2,3,4])
        precondition(group.ranked(rows).map(\.offset) == [0,1,2,3,5])
        precondition(raw.ranked(Array(rows.reversed())).map(\.offset) == [0,1,2,3,4])
        precondition(group.ranked(Array(rows.reversed())).map(\.offset) == [0,1,2,3,5])
        print("E06_SUBJECT_RANKING_TWO_POLICIES_PURE_PROJECTION_ONLY_OK")
    }
}
