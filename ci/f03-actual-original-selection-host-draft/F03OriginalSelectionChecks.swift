import Foundation

@main struct F03OriginalSelectionChecks {
    struct Case {
        let name: String
        let text: String
        let phrase: String
        let expected: NSRange?
        let unresolved: Bool
        let rejectedFirst: NSRange?
        init(_ name: String, _ text: String, _ phrase: String, _ expected: NSRange?,
             _ unresolved: Bool = false, rejectedFirst: NSRange? = nil) {
            self.name = name
            self.text = text
            self.phrase = phrase
            self.expected = expected
            self.unresolved = unresolved
            self.rejectedFirst = rejectedFirst
        }
    }

    static func range(_ location: Int, _ length: Int) -> NSRange {
        NSRange(location: location, length: length)
    }

    static func main() async throws {
        let decomposed = "e\u{0301}"
        let astronaut = "\u{1f469}\u{1f3fd}\u{200d}\u{1f680}"
        let woman = "\u{1f469}"
        let cases: [Case] = [
            Case("reject first partial combining grapheme, admit later literal",
                 decomposed + " e", "e", range(3, 1), rejectedFirst: range(0, 1)),
            Case("literal exists but no navigable occurrence",
                 decomposed, "e", nil, true, rejectedFirst: range(0, 1)),
            Case("unrelated term", "海港", "灯塔", nil),
            Case("canonically equivalent is not literal", "\u{00e9}", decomposed, nil),
            // U+0600 is Grapheme_Cluster_Break=Prepend. It joins the first a;
            // the matching span at UTF-16 offset 1 starts inside that Character.
            // Advancing past the entire rejected aa would miss the overlapping
            // navigable aa at offset 2.
            Case("overlap after rejected leading grapheme",
                 "\u{0600}aaa", "aa", range(2, 2), rejectedFirst: range(1, 2)),
            Case("advance by complete astral scalar through rejected ZWJ occurrence",
                 astronaut + " / " + woman, woman, range(10, 2), rejectedFirst: range(0, 2)),
            Case("only partial ZWJ grapheme remains unresolved",
                 astronaut, woman, nil, true, rejectedFirst: range(0, 2)),
            Case("whole extended grapheme is navigable", astronaut, astronaut, range(0, 7)),
            Case("offset after astral scalar", "🌊木船绕过浅滩", "木船", range(2, 2)),
            Case("first of multiple navigable overlaps", "aaaa", "aa", range(0, 2)),
            Case("empty paragraph is not a match", "", "灯塔", nil)
        ]
        precondition(cases.count == 11)
        precondition("\u{0600}a".count == 1 && astronaut.count == 1)
        for c in cases {
            if let first = c.rejectedFirst {
                let literal = (c.text as NSString).range(of: c.phrase, options: .literal)
                precondition(literal == first, "fixture first literal: \(c.name)")
                precondition(!CollectionPassages.fixtureAdmission(first, in: c.text, phrase: c.phrase),
                             "fixture partial range is rejected: \(c.name)")
            }
            let actual = try CollectionPassages.fixtureSelection(
                in: c.text, phrase: c.phrase, deadline: ContinuousClock.now.advanced(by: .seconds(10)))
            precondition(actual.0 == c.expected && actual.1 == c.unresolved,
                         "selection/unresolved mismatch: \(c.name)")
            if let found = actual.0 {
                precondition(CollectionPassages.fixtureAdmission(found, in: c.text, phrase: c.phrase),
                             "returned selection must satisfy the actual navigation guard")
            }
        }

        // Direct exact bytes and UTF-16 span checks on the actual common helper.
        precondition("\u{00e9}" == decomposed)
        precondition(!CollectionPassages.fixtureAdmission(range(0, 1), in: "\u{00e9}", phrase: decomposed))
        precondition(CollectionPassages.fixtureAdmission(range(0, 2), in: decomposed, phrase: decomposed))
        precondition(!CollectionPassages.fixtureAdmission(range(1, 1), in: "🌊", phrase: "🌊"))

        // Past deadline is deterministic, independent of wall-clock sleep.
        do {
            _ = try CollectionPassages.fixtureSelection(in: "灯塔", phrase: "灯塔",
                deadline: ContinuousClock.now.advanced(by: .seconds(-1)))
            preconditionFailure("expired deadline accepted")
        } catch PassageIndex.Failure.invalidInput {
            // Expected.
        } catch {
            preconditionFailure("wrong expired-deadline error \(error)")
        }

        // No execution can reach the scan while the stream is open and empty.
        // Cancel before releasing/finishing it. Whether the task awaits or
        // already observes stream cancellation, its scan sees cancellation.
        let (stream, gate) = AsyncStream<Void>.makeStream()
        let cancelled = Task {
            for await _ in stream { break }
            return try CollectionPassages.fixtureSelection(in: "灯塔", phrase: "灯塔",
                deadline: ContinuousClock.now.advanced(by: .seconds(10)))
        }
        cancelled.cancel()
        gate.finish()
        do {
            _ = try await cancelled.value
            preconditionFailure("cancelled task accepted")
        } catch is CancellationError {
            // Expected.
        } catch {
            preconditionFailure("wrong cancellation error \(error)")
        }
        print("F03_ACTUAL_ORIGINAL_SELECTION_CHECK_OK cases=16")
    }
}
