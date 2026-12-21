import Foundation

// Decisions belong to a specific pair of versioned source locations, not to
// display titles or terms. Never persist the sentence, note or book title here.
private struct CitationDecision: Codable, Hashable {
    struct Location: Codable, Hashable {
        let key: String
        let revision: String
        let paragraph: Int

        init(_ source: CitationReview.Evidence) {
            key = source.key
            revision = source.revision
            paragraph = source.paragraph
        }
    }
    let relation: CitationReview.Relation
    let left: Location
    let right: Location

    init(_ pair: CitationReview.Suggestion) {
        relation = pair.relation
        left = Location(pair.left)
        right = Location(pair.right)
    }
}

extension CollectionStore {
    enum CitationDecisionError: Error { case unavailable }

    private func readCitationDecisions() throws -> Set<CitationDecision> {
        do {
            return try JSONDecoder().decode(Set<CitationDecision>.self,
                                            from: Data(contentsOf: citationDecisionFile))
        } catch let error as CocoaError where error.code == .fileReadNoSuchFile {
            return []
        }
    }

    private func checkedDecision(_ pair: CitationReview.Suggestion) async throws -> CitationDecision {
        let matches = await CitationReview.review(in: self, matching: pair)
        try Task.checkCancellation()
        guard matches == [pair] else { throw CitationDecisionError.unavailable }
        return CitationDecision(pair)
    }

    // Invalid sources conceal the decision. Only an identical restored pair
    // can read it again. Neither viewing nor restoring changes this file.
    func citationConfirmed(_ pair: CitationReview.Suggestion) async throws -> Bool {
        let key = try await checkedDecision(pair)
        return try readCitationDecisions().contains(key)
    }

    // Explicit user actions only. Read the full set after verification and
    // keep read/modify/atomic replace together on the collection's main actor.
    func setCitationConfirmed(_ confirmed: Bool, for pair: CitationReview.Suggestion) async throws {
        let key = try await checkedDecision(pair)
        try Task.checkCancellation()
        var decisions = try readCitationDecisions()
        if confirmed {
            guard decisions.insert(key).inserted else { return }
        } else {
            guard decisions.remove(key) != nil else { return }
        }
        try JSONEncoder().encode(decisions).write(to: citationDecisionFile, options: .atomic)
    }
}
