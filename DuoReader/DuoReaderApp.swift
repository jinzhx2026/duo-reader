import SwiftUI

@main
struct DuoReaderApp: App {
    var body: some Scene {
        WindowGroup { ContentView() }
    }
}

struct Book: Identifiable {
    let id = UUID()
    let storageKey: String
    let title: String
    let author: String
    let color: Color
    let pages: [String]
}

let sampleBooks: [Book] = [
    Book(storageKey: "reader.sample.mist", title: "雾港来信", author: "林晚舟", color: Color(red: 0.16, green: 0.30, blue: 0.42), pages: samplePages),
    Book(storageKey: "reader.sample.river", title: "长河落日", author: "沈砚秋", color: Color(red: 0.55, green: 0.28, blue: 0.18), pages: samplePages),
    Book(storageKey: "reader.sample.night", title: "夜行手记", author: "苏蔓青", color: Color(red: 0.20, green: 0.35, blue: 0.28), pages: samplePages),
    Book(storageKey: "reader.sample.hills", title: "纸上山河", author: "陈汀洲", color: Color(red: 0.45, green: 0.38, blue: 0.20), pages: samplePages)
]

let samplePages: [String] = (1...12).map { i in
    "第 \(i) 页\n\n（第\(i)页正文）雾从港口漫进来的时候，灯塔的光一圈一圈扫过水面。林晚舟站在栈桥尽头，手里捏着那封迟到了三年的信。\n\n她没有拆。她只是看着远处渔船的灯，一盏一盏亮起来，像有人在海面上慢慢写字。风把信角吹得轻轻发抖，仿佛里面的话也等得不耐烦了。\n\n多年以后她才明白，有些信不是寄给收信人的，是寄给那个站在雾里、还不肯转身的自己。"
}

let decoyTitles = ["山海经注", "浮生六记", "人间词话", "边城", "围城", "活着", "平凡的世界", "百年孤独", "追风筝的人", "小王子", "挪威的森林", "解忧杂货店", "三体", "明朝那些事儿", "乡土中国", "美的历程", "万历十五年", "人类简史", "枪炮病菌钢铁", "沉默的大多数"]
