import Foundation

@main
struct GroupDraftPolicyTests {
    typealias P = GroupDraftPolicy
    static func main() {
        let a = P.Row(id: "orbit-d05", name: "星港", words: ["星空"])
        let b = P.Row(id: "orbit-d14", name: "时间档案", words: ["历史"])
        let inbox = P.Row(id: "inbox", name: "待整理", words: ["HiddenLegacy"])
        // Same identifier and current position after an intervening reorder.
        precondition(P.evaluate(.edit(original: a), name: "  深空观测 ", keywords: "星空,STAR；star\n 星云", current: [b,a,inbox]) ==
                     .ready(.replace(index: 1, row: .init(id: a.id, name: "深空观测", words: ["星空","star","星云"]))))
        // The old form fell through to insert if the captured ID disappeared.
        precondition(P.evaluate(.edit(original: a), name: "新名", keywords: "", current: [b,inbox]) == .rejected(.staleEdit))
        let renamed = P.Row(id: a.id, name: "别处已改名", words: a.words)
        let rekeyed = P.Row(id: a.id, name: a.name, words: ["新关键词"])
        for changed in [renamed,rekeyed] {
            precondition(P.evaluate(.edit(original: a), name: "我的旧稿", keywords: "", current: [changed,b,inbox]) == .rejected(.staleEdit))
        }
        // Creation must be explicit, never an edit fallback or ID overwrite.
        let newID = "NEW-UUID"
        precondition(P.evaluate(.create(id: newID), name: "新分类", keywords: "A，a、B；", current: [a,b,inbox]) ==
                     .ready(.insert(.init(id: newID, name: "新分类", words: ["a","b"]))))
        precondition(P.evaluate(.create(id: a.id), name: "覆盖", keywords: "", current: [a,b,inbox]) == .rejected(.identityConflict))
        precondition(P.evaluate(.create(id: "inbox"), name: "覆盖", keywords: "", current: [a,b,inbox]) == .rejected(.invalidIdentity))
        precondition(P.evaluate(.edit(original: a), name: "改名", keywords: "", current: [a,a]) == .rejected(.ambiguousCatalog))
        // Existing validation, exact title budget and case-insensitive duplicate.
        precondition(P.evaluate(.edit(original: a), name: "   \n", keywords: "", current: [a,b]) == .rejected(.emptyName))
        precondition(P.evaluate(.edit(original: a), name: String(repeating: "星", count: 25), keywords: "", current: [a,b]) == .rejected(.longName))
        precondition(P.evaluate(.edit(original: a), name: String(repeating: "星", count: 24), keywords: "", current: [a,b]) ==
                     .ready(.replace(index: 0,row: .init(id:a.id,name:String(repeating:"星",count:24),words:[]))))
        let latin = P.Row(id: "latin", name: "Orbit", words: [])
        precondition(P.evaluate(.create(id: newID), name: " orbit ", keywords: "", current: [latin]) == .rejected(.duplicateName))
        // Inbox name-only edit never overwrites invisible keywords.
        precondition(P.evaluate(.edit(original: inbox), name: "待归档", keywords: "ignored", current: [a,inbox]) ==
                     .ready(.replace(index: 1,row: .init(id:inbox.id,name:"待归档",words:inbox.words))))
        print("GROUP_DRAFT_POLICY_OK")
    }
}
