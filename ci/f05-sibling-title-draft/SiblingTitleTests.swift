import Foundation
@main
struct SiblingTitleTests {
    static func hit(_ key: String, _ title: String, _ page: Int) -> KnowledgeMap.Passage {
        .init(address: PageAddress(book: key, page: page), book: title, heading: "",
              lines: ["合成灯塔。"], subjects: ["灯塔"], bookmarked: false, annotation: nil)
    }
    static func main() {
        let a = "owned." + String(repeating: "a", count: 64)
        let b = "owned." + String(repeating: "b", count: 64)
        let selected = hit(a, "藏书é", 7), sibling = hit(a, "藏书é", 2), other = hit(b, "藏书é", 7)
        func topic(_ rows: [KnowledgeMap.Passage]) -> KnowledgeMap.Topic { .init(name: "灯塔", sources: rows) }
        let route = AtlasTopicSourceRoute(topic: topic([selected,sibling,other]), root: "航海", selected: selected.address)!
        let conflicting = topic([selected, hit(a, "冲突名", 2),other])
        precondition(AtlasTopicSourceRoute(topic: conflicting, root: "航海", selected: selected.address) == nil)
        precondition(route.resolve(selected.address, in: conflicting, root: "航海") == nil)
        precondition(route.resolve(selected.address, in: topic([selected,hit(a,"藏书e\u{301}",2),other]), root: "航海") == nil)
        precondition(route.resolve(selected.address, in: topic([other,sibling,selected]), root: "航海") == 2)
        precondition(route.resolve(selected.address, in: topic([sibling,selected]), root: "航海") == 1)
        precondition(route.resolve(selected.address, in: topic([selected,other]), root: "航海") == 0)
        // Different key matters, not title resemblance; keep unrelated scope.
        precondition(route.resolve(selected.address, in: topic([selected,sibling,hit(b,"另册改名",7)]), root: "航海") == 0)
        precondition(route.resolve(selected.address, in: topic([sibling,other]), root: "航海") == nil)
        precondition(route.resolve(selected.address, in: topic([selected,sibling,selected]), root: "航海") == nil)
        print("F05_SAME_KEY_SIBLING_TITLE_ONLY_OK")
    }
}
