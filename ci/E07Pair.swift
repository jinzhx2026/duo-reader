// F05 boundary double. Same book keys, paragraph IDs and card across changes.
struct Volume: Equatable {
    let id: String
    var storageKey: String { "owned." + id }
    var title: String { id }
}
struct Note: Equatable { let capturedRevision: String?; let quote: String }
struct Hit {
    struct Address { let book: String; let page = 2 }
    let book: String
    var address: Address { Address(book: "owned." + book) }
    var annotation: Note? = nil
}
struct ReadingRecord {
    var notes: [Int: Note] = [:]
    static func load(key: String, count: Int, store: UserDefaults) -> Self { Self() }
}
struct Source {
    let key: String
    let paragraphIDs: [Int]? = [2]
    struct Text { let pages: [String] }
    let text: Text
}
struct Evidence {
    let key: String
    var revision: String
    var sentence: String
    let paragraph = 2
}
final class Store {
    var volumes = [Volume(id: "A"), Volume(id: "B")]
    var index: Store { self }
    var rows = [
        "A": Evidence(key: "owned.A", revision: "import-1:A", sentence: "港口清晨，渔船离岸。"),
        "B": Evidence(key: "owned.B", revision: "import-1:B", sentence: "码头黄昏，帆船归来。")]
}
enum AtlasSourceCheck {
    @MainActor static func load(_ volume: Volume, in store: Store) async -> [Evidence]? {
        store.rows[volume.id].map { [$0] } ?? []
    }
}
// CARD
    let left = Hit(book: "A"), right = Hit(book: "B")
    let topic = "船"
    let library = Store()
    var store: Store? { library }
    var sources: [Source] {
        [Source(key: "owned.A", text: .init(pages: [a])), Source(key: "owned.B", text: .init(pages: [b]))]
    }
// END
@main @MainActor struct PairProbe {
    typealias Model = LanguageModelSession
    static let answer = AtlasComparison(insight: "两段均写船只。")
    static func main() async {
        var failed = false
        func check(_ ok: Bool, _ name: String) {
            print("E07", name, ok ? "PASS" : "FAIL")
            if !ok { failed = true }
        }
        for fault in ["withdraw-A", "revision-B", "text-A", "archive-B"] {
            let card = Card()
            let prior = Model.prompts.count
            let job = await card.begin()
            let volumes = card.library.volumes
            let rows = card.library.rows
            switch fault {
            case "withdraw-A": card.library.rows["A"] = nil
            case "revision-B": card.library.rows["B"]?.revision = "prior"
            case "text-A": card.library.rows["A"]?.sentence = "港口清晨，渔船靠岸。"
            default: card.library.volumes.removeLast()
            }
            Model.finish(answer)
            await job.value
            check(!card.busy && !card.visible.contains(answer.insight), fault + " late answer")
            // An explicit click on the still-mounted card cannot reuse its old approval.
            card.click()
            let retry = Task { await card.run() }
            while card.busy && Model.waiting.isEmpty { await Task.yield() }
            if !Model.waiting.isEmpty { Model.finish(answer) }
            await retry.value
            check(Model.prompts.count == prior + 1 && !card.visible.contains(answer.insight), fault + " stale retry")
            card.library.rows = rows
            card.library.volumes = volumes
            let count = Model.prompts.count
            await Task.yield()
            precondition(Model.prompts.count == count)
            let fresh = await card.begin()
            Model.finish(answer)
            await fresh.value
            check(card.visible.contains(answer.insight) && Model.prompts.count == count + 1, fault + " restored explicit")
        }
        let oldCard = Card()
        let job = await oldCard.begin()
        job.cancel()
        Model.finish(answer)
        await job.value
        check(oldCard.visible.isEmpty, "cancelled card")
        if failed { exit(1) }
    }
}
