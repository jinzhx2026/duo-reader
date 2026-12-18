import SwiftUI

@main
struct DuoReaderApp: App {
    init() { LampVoice.warmImport() }

    var body: some Scene {
        WindowGroup {
            #if targetEnvironment(simulator)
            if ProcessInfo.processInfo.arguments.contains("-staticFacingPages") {
                StaticFacingPages()
            } else {
                ContentView()
            }
            #else
            ContentView()
            #endif
        }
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
    Book(storageKey: "reader.sample.mist", title: "雾港来信", author: "林晚舟", color: Color(red: 0.115, green: 0.204, blue: 0.275), text: .harbor),
    Book(storageKey: "reader.sample.river", title: "长河落日", author: "沈砚秋", color: Color(red: 0.35, green: 0.165, blue: 0.117), text: .river),
    Book(storageKey: "reader.sample.night", title: "夜行手记", author: "苏蔓青", color: Color(red: 0.09, green: 0.145, blue: 0.226), text: .night),
    Book(storageKey: "reader.sample.hills", title: "纸上山河", author: "陈汀洲", color: Color(red: 0.166, green: 0.256, blue: 0.227), text: .maps)
]

private let catalog = LibraryCatalog(sampleBooks.map { ($0.storageKey, $0.text) })


#if targetEnvironment(simulator)
// Independent of reader state, timers, hinge events and display selection.
private struct StaticFacingPages: View {
    var body: some View {
        HStack(spacing: 1) {
            ForEach(0..<2, id: \.self) { index in
                VStack(spacing: 20) {
                    Text("纸上山河").font(.title2)
                        .accessibilityIdentifier("static-page-" + String(index))
                    Text("父亲用铅笔圈出我们的起点").font(.body)
                }
                .foregroundStyle(.white)
                .frame(maxWidth: .infinity, maxHeight: .infinity)
                .background(Color(red: 0.12, green: 0.21, blue: 0.28))
            }
        }
        .background(Color.black)
        .ignoresSafeArea()
    }
}
#endif
