import Foundation
@main
struct LiteralTitleTests {
    static func main() throws {
        let a = "owned." + String(repeating: "a", count: 64)
        let b = "owned." + String(repeating: "b", count: 64)
        let oldTitle = "藏书é", newTitle = "藏书e\u{301}"
        precondition(oldTitle == newTitle && !oldTitle.utf8.elementsEqual(newTitle.utf8))
        func pair(_ title: String) -> CitationReview.Suggestion {
            let rows: [String: CitationReview.Book] = [
                a: .init(title: title, revision: "import-1:" + String(a.dropFirst(6)), paragraphs: ["苹果是一种水果。"]),
                b: .init(title: "另一册", revision: "import-1:" + String(b.dropFirst(6)), paragraphs: ["苹果是一家科技公司。"])]
            return CitationReview.proposals(rows).first!
        }
        let old = pair(oldTitle), current = pair(newTitle)
        precondition(old != current && Set([current]).contains(old) == false)
        precondition(Set([old,current]).count == 2 && Set([current]).contains(pair(newTitle)))
        precondition(current.left.title.utf8.elementsEqual(newTitle.utf8))
        let raw = try JSONEncoder().encode(current)
        let restored = try JSONDecoder().decode(CitationReview.Suggestion.self, from: raw)
        precondition(restored == current && restored.left.title.utf8.elementsEqual(newTitle.utf8))
        // Decision location identity is deliberately stable across a title edit.
        let priorDecision = CitationDecision(old), newDecision = CitationDecision(current)
        precondition(priorDecision == newDecision)
        let saved = try JSONEncoder().encode(priorDecision)
        let read = try JSONDecoder().decode(CitationDecision.self, from: saved)
        precondition(read == newDecision)
        precondition(read.left.key == a && read.left.paragraph == 0 && read.right.key == b)
        print("F04_LITERAL_TITLE_IDENTITY_ONLY_OK")
    }
}
