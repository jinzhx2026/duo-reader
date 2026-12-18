import Foundation
import Supertonic

@main struct Check {
    static func main() async throws {
        let clock = { ProcessInfo.processInfo.systemUptime }
        let start = clock()
        let narrator = LocalNarrator.shared
        try await narrator.prepare(from: URL(fileURLWithPath: "models", isDirectory: true))
        print("LOAD", clock()-start)
        let root = URL(fileURLWithPath: FileManager.default.currentDirectoryPath)
        let chinese = try ImportedBook.open(root.appendingPathComponent("DuoReader/ImportProof.epub"))
        precondition(chinese.language == "zh-CN" && chinese.paragraphs.count == 2)
        do {
            _ = try await narrator.render(chinese.paragraphs[0], language: "zh-CN")
            fatalError("Mandarin must not be routed to F1")
        } catch LocalNarrator.Failure.unsupportedLanguage {}
        let token = String(chinese.paragraphs[0].filter { $0.isASCII && $0.isNumber })
        let request = clock()
        let book = try ImportedBook.open(root.appendingPathComponent("DuoReader/ImportProof.txt"))
        precondition(token.count == 4 && book.paragraphs[0].contains(token))
        let sink = TimedSink(request, root, book)
        try await narrator.read(book, language: "en-US") { paragraph, range, audio in
            try await sink.accept(paragraph, range, audio)
        }
        await sink.finish()
        let interrupted = Task {
            try await narrator.read(book, language: "en-US") { _, _, _ in
                fatalError("Cancelled request emitted audio")
            }
        }
        interrupted.cancel()
        do {
            try await interrupted.value
            fatalError("Missing cancellation")
        } catch is CancellationError {}
        for (language, text) in [("ja", "駅の時計は、午後三時を指していました。"), ("es", "La brisa de la tarde movía las hojas del jardín.")] {
            let t = clock()
            let audio = try await narrator.render(text, language: language)
            print(language, "READY", clock()-t, "LENGTH", audio.duration)
            try audio.write(to: root.appendingPathComponent("audition/\(language).wav"))
        }
    }
}

actor TimedSink {
    let start: TimeInterval
    let root: URL
    let book: ImportedBook
    var index = 0
    var reconstructed = ""
    init(_ start: TimeInterval, _ root: URL, _ book: ImportedBook) {
        self.start = start
        self.root = root
        self.book = book
    }
    func accept(_ paragraph: Int, _ range: NSRange, _ audio: Audio) async throws {
        let instant = ProcessInfo.processInfo.systemUptime
        let text = book.paragraphs[paragraph]
        guard let span = Range(range, in: text) else { fatalError("Invalid UTF16 range") }
        reconstructed += text[span]
        print("PLAY", index, "START", instant-start, "LENGTH", audio.duration, "TEXT", text[span])
        try audio.write(to: root.appendingPathComponent("audition/en-\(index).wav"))
        index += 1
        let left = audio.duration - (ProcessInfo.processInfo.systemUptime - instant)
        if left > 0 { try await Task.sleep(for: .seconds(left)) }
    }

    func finish() {
        precondition(index >= 3 && reconstructed == book.paragraphs.joined())
    }
}
