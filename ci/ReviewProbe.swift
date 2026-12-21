import SwiftUI
import Foundation

@main struct IndexProbe: App {
    var body: some Scene {
        WindowGroup {
            Text("F04").task {
                let base = URL.documentsDirectory
                let second = ProcessInfo.processInfo.arguments.contains("-verify")
                let report = base.appending(path: second ? "verify.txt" : "seed.txt")
                do {
                    try Self.run(base, second)
                    try "PASS pid=\(ProcessInfo.processInfo.processIdentifier) verify=\(second)".write(to: report, atomically: true, encoding: .utf8)
                } catch {
                    try? "FAIL \(error)".write(to: report, atomically: true, encoding: .utf8)
                }
            }
        }
    }
    static func run(_ base: URL, _ second: Bool) throws {
        typealias Review = CitationReview
        let store = Review(file: base.appending(path: "confirmed.json"))
        let a = ["苹果。", "苹果是一种水果。", "番茄又称西红柿。", "光合作用的英文是 photosynthesis。"]
        let b = ["苹果。", "苹果是一家科技公司。", "西红柿又称番茄。", "Photosynthesis means 光合作用。"]
        var books = ["a": Review.Book(title: "田园词条", revision: "a1", paragraphs: a),
                     "b": Review.Book(title: "双语词条", revision: "b1", paragraphs: b)]
        func require(_ value: Bool, _ line: Int = #line) throws {
            if !value { throw NSError(domain: "F04", code: line) }
        }
        let items = Review.proposals(books)
        try require(items.count == 3)
        for item in items {
            let i = item.relation == .distinguish ? 1 : (item.relation == .alias ? 2 : 3)
            try require(item.left.key == "a" && item.right.key == "b")
            try require(item.left.paragraph == i && item.right.paragraph == i)
            try require(item.left.sentence == a[i] && item.right.sentence == b[i])
        }
        guard let alias = items.first(where: { $0.relation == .alias }) else { throw Review.Failure.stale }
        if !second {
            try require(store.confirmed(in: books).isEmpty)
            for _ in 0..<2 { try store.set(alias, confirmed: true, in: books) }
            try require(store.confirmed(in: books) == [alias])
            return
        }
        try require(store.confirmed(in: books) == [alias])
        var changed = books
        changed["b"] = Review.Book(title: "双语词条", revision: "b2", paragraphs: b)
        try require(store.confirmed(in: changed).isEmpty)
        do {
            try store.set(alias, confirmed: true, in: changed)
            try require(false)
        } catch Review.Failure.stale {}
        changed["b"] = Review.Book(title: "双语词条", revision: "b1", paragraphs: ["苹果。", "西红柿并非番茄。"])
        try require(Review.proposals(changed).isEmpty && store.confirmed(in: changed).isEmpty)
        changed["b"] = nil
        try require(store.confirmed(in: changed).isEmpty)
        try store.set(alias, confirmed: false, in: books)
        try require(store.confirmed(in: books).isEmpty && Review.proposals(books) == items)
        books["a"] = Review.Book(title: "单册", revision: "a2", paragraphs: a + b)
        books["b"] = nil
        try require(Review.proposals(books).isEmpty)
    }
}
