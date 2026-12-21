import SwiftUI
import Foundation

@main struct IndexProbe: App {
    var body: some Scene {
        WindowGroup {
            Text("F03").task {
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
        let file = base.appending(path: "proof.sqlite")
        let index = try PassageIndex(file: file)
        let a = "owned.fixtureA", b = "owned.fixtureB"
        let prefix = String(repeating: "云", count: 251) + "🌙"
        var paragraphs = (0..<48).map { "湖边第\($0)段 quiet shore \($0)." }
        paragraphs[0] = prefix + "星河渡口没有空格"
        paragraphs[9] = "A quiet \"quoted\" line."
        paragraphs[47] = "末段旧锚点"
        let other = ["星河渡口", "Separate island"]
        func require(_ passed: Bool, _ line: Int = #line) throws {
            if !passed { throw PassageIndex.Failure.database("assertion line \(line)") }
        }
        if !second {
            try require(index.replace(book: a, revision: "v1", paragraphs: paragraphs) == 48)
            try require(index.replace(book: b, revision: "v1", paragraphs: other) == 2)
            try require(index.replace(book: a, revision: "v1", paragraphs: paragraphs) == 0)
            return
        }
        let early = try index.find("星河渡口")
        try require(early.count == 2)
        try require(early[0] == PassageIndex.Hit(book: a, revision: "v1", paragraph: 0, selection: NSRange(location: 253, length: 4)))
        try require(early[1].book == b && early[1].selection.location == 0)
        try require(index.find("渡口").count == 2)
        try require(index.find("quiet shore 42.").first?.paragraph == 42)
        try require(index.find("\"quoted\"").first?.paragraph == 9)
        try require(index.find("quiet", limit: 3).count == 3)
        try require(index.find("  ").isEmpty)
        try index.remove(book: a)
        try require(index.find("星河渡口").map(\.book) == [b])
        try require(index.find("旧锚点").isEmpty)
        try require(index.replace(book: a, revision: "v1", paragraphs: paragraphs) == 48)
        try require(index.find("星河渡口") == early)
        do {
            try index.replace(book: a, revision: "invalid", paragraphs: ["不应提交", "bad\0text"])
            throw PassageIndex.Failure.database("accepted invalid data")
        } catch PassageIndex.Failure.invalidInput {}
        try require(index.find("星河渡口") == early)
        try require(index.find("旧锚点").count == 1)
        paragraphs.removeLast()
        paragraphs[0] = "新版第一段"
        try index.replace(book: a, revision: "v2", paragraphs: paragraphs)
        try require(index.find("星河渡口").map(\.book) == [b])
        try require(index.find("旧锚点").isEmpty)
        try require(index.find("新版第一段").first?.revision == "v2")
        try require(index.find("quiet shore 42.").first?.revision == "v2")
        try require(index.replace(book: a, revision: "v2", paragraphs: paragraphs) == 0)
        try index.remove(book: a)
        try index.remove(book: b)
        let reopened = try PassageIndex(file: file)
        try require(reopened.find("新版第一段").isEmpty)
        try require(reopened.find("Separate").isEmpty)
    }
}
