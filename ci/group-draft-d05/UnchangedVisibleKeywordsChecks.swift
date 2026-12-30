import Foundation

// Pins GroupEditor.swift 8309ee2bb5c605ccfe71a1b6f56d5e8b90a0fa3f,
// CollectionStore.swift 523db497f38d35e92b6376ee8553f51204928efb,
// group-draft.patch acb793e506af812363b85f96ad80839f82f03385,
// GroupDraftPolicyTests.swift 0d255f37d6bf0d848937e8237634435c8632b436 (prior),
// UNCHANGED_VISIBLE_KEYWORDS_SCOPE.review.md 520ec3273e470ed226fe408d6661f52330b077aa.
// Dormant standalone projection only, uncompiled/unexecuted.
// Scope: only a previously approved existing non-inbox edit. Caller must
// retain identity, current-row, validation, create and inbox guards.
enum VisibleKeywordValue {
    static func normalized(_ input: String) -> [String] {
        var result: [String] = []
        for raw in input.components(separatedBy: CharacterSet(charactersIn: "，,、;；\n")) {
            let value = raw.trimmingCharacters(in: .whitespacesAndNewlines).lowercased()
            if !value.isEmpty && !result.contains(value) { result.append(value) }
        }
        return result
    }
    static func unchanged(_ input: String, original: [String]) -> Bool {
        input.utf8.elementsEqual(original.joined(separator: "，").utf8)
    }
    static func existingVisibleWords(original: [String], input: String) -> [String] {
        unchanged(input, original: original) ? original : normalized(input)
    }
}

@main
struct UnchangedVisibleKeywordsChecks {
    typealias V = VisibleKeywordValue
    static func exact(_ a: [String], _ b: [String]) -> Bool {
        a.map { Data($0.utf8) } == b.map { Data($0.utf8) }
    }
    // Local projection of pinned CollectionStore.suggest, not the store.
    static func winner(_ groups: [(String, [String])], _ hints: String) -> String {
        let lines = hints.components(separatedBy: "\n")
        var best = "inbox", score = 0
        for (id, words) in groups where id != "inbox" {
            let points = words.reduce(0) { total, word in
                total + (lines.first?.localizedCaseInsensitiveContains(word) == true ? 5 :
                         (hints.localizedCaseInsensitiveContains(word) ? 1 : 0))
            }
            if points > score { score = points; best = id }
        }
        return best
    }
    static func main() {
        let ordinary = ["星空", "star"]
        precondition(exact(V.existingVisibleWords(original: ordinary, input: "星空，star"), ordinary))
        let a = ["deep,space"], b = ["deep"]
        let preserved = V.existingVisibleWords(original: a, input: "deep,space")
        let changed = V.existingVisibleWords(original: a, input: "deep，space")
        precondition(exact(preserved, a) && exact(changed, ["deep", "space"]))
        precondition(winner([("A", a), ("B", b)], "deep\nother") == "B")
        precondition(winner([("A", preserved), ("B", b)], "deep\nother") == "B")
        precondition(winner([("A", changed), ("B", b)], "deep\nother") == "A")
        let dup = ["Orbit", "orbit"], one = ["orbit"]
        let dupPreserved = V.existingVisibleWords(original: dup, input: "Orbit，orbit")
        precondition(exact(dupPreserved, dup))
        precondition(winner([("B", one), ("A", dupPreserved)], "orbit") == "A")
        precondition(winner([("B", one), ("A", V.normalized("Orbit，orbit"))], "orbit") == "B")
        let nfd = "e\u{301}", nfc = "\u{e9}"
        precondition(nfd == nfc && !nfd.utf8.elementsEqual(nfc.utf8))
        precondition(V.unchanged(nfd, original: [nfd]))
        precondition(!V.unchanged(nfc, original: [nfd]))
        precondition(exact(V.existingVisibleWords(original: [nfd], input: nfd), [nfd]))
        precondition(exact(V.existingVisibleWords(original: [nfd], input: nfc), V.normalized(nfc)))
        precondition(exact(V.existingVisibleWords(original: ["", "A", "A"], input: "，A，A"), ["", "A", "A"]))
        precondition(exact(V.existingVisibleWords(original: ["A"], input: ""), []))
        precondition(exact(V.normalized(" A，a、B；\n b "), ["a", "b"]))
        print("D05_UNCHANGED_VISIBLE_KEYWORDS_PURE_FIXTURE_OK")
    }
}
