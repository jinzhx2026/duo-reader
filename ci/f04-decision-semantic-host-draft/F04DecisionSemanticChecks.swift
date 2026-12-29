import Foundation

/// Pure semantics of a decoded decision set and the existing competing
/// endpoint guard. No CollectionStore, filesystem, native or write path.
@main enum F04DecisionSemanticChecks {
    static func decision(_ a: Character, _ b: Character, left: Int = 0, right: Int = 0,
                         relation: CitationReview.Relation = .alias,
                         display: AtlasDisplayAction? = nil) -> CitationDecision {
        func endpoint(_ digit: Character, _ paragraph: Int) -> CitationReview.Evidence {
            let digest = String(repeating: String(digit), count: 64)
            return .init(key: "owned." + digest, title: "合成示例", revision: "import-1:" + digest,
                         sentence: "独立测试文字。", paragraph: paragraph)
        }
        var value = CitationDecision(.init(relation: relation, left: endpoint(a, left), right: endpoint(b, right)))
        value.display = display
        return value
    }

    static func decode(_ values: [CitationDecision]) throws -> Set<CitationDecision> {
        try validatedDecisionBytes(JSONEncoder().encode(values))
    }

    static func invalid(_ values: [CitationDecision]) throws {
        do {
            _ = try decode(values)
            preconditionFailure("semantic corruption admitted")
        } catch CitationDecisionError.invalidRecords { }
    }

    static func main() throws {
        let ab = decision("a", "b", display: .join)
        let ac = decision("a", "c")
        let cd = decision("c", "d", display: .join)
        let ef = decision("e", "f")
        let a1f = decision("a", "f", left: 1)
        let b1e = decision("b", "e", left: 1, relation: .distinguish)
        try invalid([ab, ab])
        try invalid([ab, ab.basis])
        try invalid([decision("a", "b", display: .separate)])
        try invalid([decision("a", "b", relation: .distinguish, display: .join)])
        try invalid([decision("a", "a", left: 0, right: 1, display: .join)])
        var acGrouped = ac
        acGrouped.display = .join
        try invalid([ab, acGrouped]) // two grouped records share one location

        // Ungrouped competing confirmations are a valid persisted set.
        // Only the later requested grouping of an occupied endpoint conflicts.
        let active = try decode([ab, ac, cd, ef, a1f, b1e])
        precondition(active.count == 6 && active.contains(ac))
        do {
            try verifyNoCompetingGroup(records: active, key: ac.basis)
            preconditionFailure("competing group not rejected")
        } catch CitationDecisionError.conflict { }
        try verifyNoCompetingGroup(records: active, key: ab.basis)
        try verifyNoCompetingGroup(records: active, key: ef.basis)
        try verifyNoCompetingGroup(records: active, key: a1f.basis)
        try verifyNoCompetingGroup(records: active, key: b1e.basis)
        let removed = try decode([ab.basis, ac, cd.basis])
        try verifyNoCompetingGroup(records: removed, key: ac.basis)
        print("F04_DECISION_SEMANTIC_CHECK_OK")
    }
}
