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
    var address: ShelfAddress {
        guard let entry = catalog.addresses[storageKey] else {
            preconditionFailure("Bundled edition needs cataloguing: \(storageKey)")
        }
        return entry
    }
    var pages: [String] { text.pages }
}

let sampleBooks: [Book] = [
    Book(storageKey: "reader.sample.mist", title: "雾港来信", author: "林晚舟", color: Color(red: 0.16, green: 0.30, blue: 0.42), text: .harbor),
    Book(storageKey: "reader.sample.river", title: "长河落日", author: "沈砚秋", color: Color(red: 0.55, green: 0.28, blue: 0.18), text: .river),
    Book(storageKey: "reader.sample.night", title: "夜行手记", author: "苏蔓青", color: Color(red: 0.20, green: 0.35, blue: 0.28), text: .night),
    Book(storageKey: "reader.sample.hills", title: "纸上山河", author: "陈汀洲", color: Color(red: 0.45, green: 0.38, blue: 0.20), text: .maps)
]

private let catalog = LibraryCatalog(sampleBooks.map { ($0.storageKey, $0.text) })
