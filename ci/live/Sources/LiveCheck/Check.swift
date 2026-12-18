import Foundation
import Supertonic

@main struct Check {
    static func main() async throws {
        let clock = { ProcessInfo.processInfo.systemUptime }
        let start = clock()
        _ = try await ModelAssets.download()
        let downloaded = clock()
        let narrator = LocalNarrator.shared
        try await narrator.prepare()
        print("DOWNLOAD", downloaded-start, "LOAD", clock()-downloaded)
        let root = URL(fileURLWithPath: FileManager.default.currentDirectoryPath)
        let chinese = try ImportedBook.open(root.appendingPathComponent("DuoReader/ImportProof.epub"))
        precondition(chinese.language == "zh-CN" && chinese.paragraphs.count == 2)
        do {
            _ = try await narrator.render(chinese.paragraphs[0], language: "zh-CN")
            fatalError("Mandarin must not be routed to F1")
        } catch LocalNarrator.Failure.unsupportedLanguage {}
        let token = String(chinese.paragraphs[0].filter { $0.isASCII && $0.isNumber })
        for pass in 1...2 {
            let request = clock()
            let book = try ImportedBook.open(root.appendingPathComponent("DuoReader/ImportProof.txt"))
            precondition(token.count == 4 && book.paragraphs[0].contains(token))
            let phrases = book.paragraphs.flatMap { LocalNarrator.phrases($0) }
            precondition(phrases.count > 2 && phrases.joined() == book.paragraphs.joined())
            var end = 0.0
            for (index, phrase) in phrases.enumerated() {
                let t = clock()
                let audio = try await narrator.render(phrase, language: "en-US")
                let ready = clock()-request
                print("PASS", pass, "SENTENCE", index, "COMPUTE", clock()-t, "READY", ready, "LENGTH", audio.duration, "GAP", index == 0 ? 0 : max(0,ready-end))
                end = max(end, ready) + audio.duration
                if pass == 1 { try audio.write(to: root.appendingPathComponent("audition/en-\(index).wav")) }
                // At most one phrase of read-ahead.
                let wait = end - audio.duration - (clock()-request)
                if wait > 0 { try await Task.sleep(for: .seconds(wait)) }
            }
        }
        for (language, text) in [("ja", "駅の時計は、午後三時を指していました。"), ("es", "La brisa de la tarde movía las hojas del jardín.")] {
            let t = clock()
            let audio = try await narrator.render(text, language: language)
            print(language, "READY", clock()-t, "LENGTH", audio.duration)
            try audio.write(to: root.appendingPathComponent("audition/\(language).wav"))
        }
    }
}
