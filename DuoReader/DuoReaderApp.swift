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
    let text: LibraryText
    var pages: [String] { text.pages }
}

let sampleBooks: [Book] = [
    Book(storageKey: "reader.sample.mist", title: "雾港来信", author: "林晚舟", color: Color(red: 0.16, green: 0.30, blue: 0.42), text: .harbor),
    Book(storageKey: "reader.sample.river", title: "长河落日", author: "沈砚秋", color: Color(red: 0.55, green: 0.28, blue: 0.18), text: .river),
    Book(storageKey: "reader.sample.night", title: "夜行手记", author: "苏蔓青", color: Color(red: 0.20, green: 0.35, blue: 0.28), text: .night),
    Book(storageKey: "reader.sample.hills", title: "纸上山河", author: "陈汀洲", color: Color(red: 0.45, green: 0.38, blue: 0.20), text: .maps)
]

let decoyTitles = ["山海经注", "浮生六记", "人间词话", "边城", "围城", "活着", "平凡的世界", "百年孤独", "追风筝的人", "小王子", "挪威的森林", "解忧杂货店", "三体", "明朝那些事儿", "乡土中国", "美的历程", "万历十五年", "人类简史", "枪炮病菌钢铁", "沉默的大多数"]
