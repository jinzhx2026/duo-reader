import Foundation

enum AtlasDisplayAction: String, Codable {
    case join, separate

    static func allowed(for relation: CitationReview.Relation) -> Self {
        relation == .distinguish ? .separate : .join
    }
}

// A projection of the atlas index. A member always carries its own literal
// topic and unmodified passage, even in a two-name display group.
struct AtlasPresentation {
    struct Member {
        let term: String
        let passage: KnowledgeMap.Passage
        func matches(_ citation: CitationReview.Evidence, term expected: String) -> Bool {
            term == expected && passage.address.book == citation.key &&
            passage.address.page == citation.paragraph && passage.book == citation.title &&
            passage.lines.count == 1 && passage.lines[0].utf8.elementsEqual(citation.sentence.utf8)
        }
    }

    struct Group {
        let members: [Member]
        let manual: CitationReview.Suggestion?
    }

    private(set) var groups: [Group]

    init(_ graph: KnowledgeMap) {
        groups = graph.index.map { topic in
            Group(members: topic.sources.map { Member(term: topic.name, passage: $0) }, manual: nil)
        }
    }

    // Only the three existing glossary pairs. Never invent missing topics.
    mutating func project(_ pair: CitationReview.Suggestion) -> Bool {
        let terms: (String, String)
        switch pair.relation {
        case .alias: terms = ("番茄", "西红柿")
        case .translation: terms = ("光合作用", "Photosynthesis")
        case .distinguish: terms = ("苹果", "苹果")
        }
        let raw = groups.filter { $0.manual == nil }.flatMap(\.members)
        let left = raw.filter { $0.matches(pair.left, term: terms.0) }
        let right = raw.filter { $0.matches(pair.right, term: terms.1) }
        guard left.count == 1, right.count == 1, pair.left.key != pair.right.key else { return false }
        let separate = pair.relation == .distinguish
        let selected = left + right
        let replacement = separate ? selected.map { Group(members: [$0], manual: pair) }
                                   : [Group(members: selected, manual: pair)]
        var next = [Group]()
        var inserted = false
        for group in groups {
            let remaining = group.members.filter { member in
                !selected.contains { $0.passage.address == member.passage.address && $0.term == member.term }
            }
            if remaining.count == group.members.count {
                next.append(group)
                continue
            }
            if !inserted { next.append(contentsOf: replacement); inserted = true }
            if !remaining.isEmpty { next.append(Group(members: remaining, manual: nil)) }
        }
        groups = next
        return true
    }
}

extension CollectionStore {
    // Every projection starts from the untouched graph. Inactive evidence
    // cannot be resurrected by a cached view of the decision file.
    func atlasPresentation(_ graph: KnowledgeMap) async -> AtlasPresentation {
        var base = AtlasPresentation(graph)
        guard let existing = try? readCitationDecisions(), existing.contains(where: { $0.display != nil })
        else { return base }
        let valid = await CitationReview.review(in: self)
        guard !Task.isCancelled, let fresh = try? readCitationDecisions() else { return base }
        let active = Set(fresh.filter { $0.display != nil }.map(\.basis))
        for pair in valid where active.contains(CitationDecision(pair)) {
            _ = base.project(pair)
        }
        return base
    }

    // nil explicitly undoes this display change, preserving its confirmation.
    // Each source location can belong to only one pair. This disallows chains,
    // cycles and competing interpretations without rewriting other groups.
    func setAtlasDisplay(_ action: AtlasDisplayAction?, for pair: CitationReview.Suggestion,
                         in graph: KnowledgeMap) async throws {
        let key = try await checkedDecision(pair)
        try Task.checkCancellation()
        var records = try readCitationDecisions()
        guard var current = records.first(where: { $0.basis == key }) else {
            throw CitationDecisionError.unconfirmed
        }
        if let action {
            var preview = AtlasPresentation(graph)
            guard action == AtlasDisplayAction.allowed(for: pair.relation), preview.project(pair)
            else { throw CitationDecisionError.unavailable }
            let endpoints = Set([key.left, key.right])
            guard !records.contains(where: { other in
                other.display != nil && other.basis != key &&
                (endpoints.contains(other.left) || endpoints.contains(other.right))
            }) else { throw CitationDecisionError.conflict }
        }
        guard current.display != action else { return }
        records.remove(current)
        current.display = action
        records.insert(current)
        try JSONEncoder().encode(records).write(to: citationDecisionFile, options: .atomic)
    }
}
