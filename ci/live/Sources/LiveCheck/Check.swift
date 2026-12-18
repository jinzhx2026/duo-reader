import Foundation
import Supertonic
#if os(iOS)
import AVFoundation
#endif

public struct Check {
    public static func run(root: URL) async throws {
        if FileManager.default.fileExists(atPath: root.appendingPathComponent("trial-mode").path) {
            try await VoiceTrial.run(root: root)
            return
        }
        let test = [Float](repeating: 0, count: 1000) + [Float](repeating: 0.02, count: 500)
        let input = test + test + [Float](repeating: 0, count: 1000)
        let clip = NarrationPCM(input, rate: 1000, endsParagraph: false)
        precondition(clip.samples == Array(input[900..<3260]))
        precondition(NarrationPCM(input, rate: 1000, endsParagraph: true).samples.count == 2560)
        let clock = { ProcessInfo.processInfo.systemUptime }
        let start = clock()
        let narrator = LocalNarrator(threads: 2, fixedSeed: 42)
        try await narrator.prepare(from: root.appendingPathComponent("models", isDirectory: true))
        print("LOAD", clock()-start)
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
        #if os(Linux)
        // A new opening derived from the current random book, never a clip lookup.
        let fresh = ImportedBook(name: book.name, paragraphs: ["Room number " + token + " was upstairs."], language: "en")
        let begin = clock()
        guard let pending = await narrator.prime(fresh, language: "en-US") else { fatalError() }
        let original = try await pending.value
        let expected = NarrationPCM(original.samples, rate: original.sampleRate, endsParagraph: true)
        let tap = clock()
        print("OPENING_PREPARATION", tap-begin)
        try await narrator.read(fresh, language: "en-US") { _, _, clip in
            print("READY_AT_TAP", ProcessInfo.processInfo.systemUptime-tap, "AUDIO", clip.duration)
            precondition(clip.samples == expected.samples)
        }
        let immediate = clock()
        await narrator.prime(fresh, language: "en-US")
        try await narrator.read(fresh, language: "en-US") { _, _, clip in
            print("IMMEDIATE_TAP", ProcessInfo.processInfo.systemUptime-immediate)
            precondition(clip.samples == expected.samples)
        }
        // Same file name, changed content and position must never reuse stale speech.
        await narrator.prime(fresh, language: "en-US")
        try await narrator.read(book, from: 1, language: "en-US") { paragraph, _, clip in
            precondition(paragraph == 1 && clip.samples != expected.samples)
            print("SEEK_VALIDATED", paragraph)
        }
        await narrator.prime(fresh, language: "en-US")
        let rejected = await narrator.prime(chinese, language: "zh-CN")
        precondition(rejected == nil)
        #endif
        // A sink failure must not deliver a later sentence from the queue.
        let boundary = StopAfterFirst()
        do {
            try await narrator.read(book, language: "en-US") { _, _, _ in
                try await boundary.stop()
            }
            fatalError("Missing sink failure")
        } catch StopAfterFirst.Stop.expected {}
        let count = await boundary.count
        precondition(count == 1)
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
    var previousEnd = 0.0
    var index = 0
    var reconstructed = ""
    init(_ start: TimeInterval, _ root: URL, _ book: ImportedBook) {
        self.start = start
        self.root = root
        self.book = book
    }
    func accept(_ paragraph: Int, _ range: NSRange, _ audio: NarrationPCM) async throws {
        let instant = ProcessInfo.processInfo.systemUptime
        let text = book.paragraphs[paragraph]
        guard let span = Range(range, in: text) else { fatalError("Invalid UTF16 range") }
        reconstructed += text[span]
        let stall = index > 0 ? max(0, instant - previousEnd) : 0
        previousEnd = instant + audio.duration
        print("PLAY", index, "GAP", stall, "START", instant-start, "LENGTH", audio.duration, "TEXT", text[span])
        let url = root.appendingPathComponent("audition/en-\(index).wav")
        try audio.write(to: url)
        index += 1
        #if os(iOS)
        let player = try AVAudioPlayer(contentsOf: url)
        guard player.prepareToPlay(), player.play() else { throw PlayerError.unavailable }
        defer { player.stop() }
        let began = ProcessInfo.processInfo.systemUptime
        let lead = Double(audio.samples.firstIndex { abs($0) > 0.005 } ?? audio.samples.count) / Double(audio.sampleRate)
        var crossed = false
        while player.isPlaying {
            try Task.checkCancellation()
            let now = ProcessInfo.processInfo.systemUptime
            guard now - began < audio.duration + 10 else { throw PlayerError.timeout }
            if !crossed && player.currentTime >= lead {
                print("MEDIA_CLOCK", index-1, "AFTER_REQUEST", now-start, "OFFSET", player.currentTime,
                      "LEAD", lead, "THERMAL", ProcessInfo.processInfo.thermalState.rawValue)
                crossed = true
            }
            try await Task.sleep(for: .milliseconds(crossed ? 10 : 5))
        }
        let elapsed = ProcessInfo.processInfo.systemUptime - began
        guard crossed && elapsed >= audio.duration * 0.9 else { throw PlayerError.interrupted }
        print("PLAYER_END", index-1, "ELAPSED", elapsed)
        #else
        let left = audio.duration - (ProcessInfo.processInfo.systemUptime - instant)
        if left > 0 { try await Task.sleep(for: .seconds(left)) }
        #endif
    }

    enum PlayerError: Error { case unavailable, interrupted, timeout }
    func finish() {
        precondition(index >= 3 && reconstructed == book.paragraphs.joined())
    }
}


extension NarrationPCM {
    func write(to url: URL) throws {
        var bytes = Data()
        func label(_ s: String) { bytes.append(contentsOf: s.utf8) }
        func integer<T: FixedWidthInteger>(_ n: T) {
            withUnsafeBytes(of: n.littleEndian) { bytes.append(contentsOf: $0) }
        }
        let count = UInt32(samples.count * 2)
        label("RIFF"); integer(count + 36); label("WAVEfmt ")
        integer(UInt32(16)); integer(UInt16(1)); integer(UInt16(1))
        integer(UInt32(sampleRate)); integer(UInt32(sampleRate * 2))
        integer(UInt16(2)); integer(UInt16(16)); label("data"); integer(count)
        for value in samples { integer(Int16(min(1, max(-1, value)) * 32767)) }
        try bytes.write(to: url, options: .atomic)
    }
}
actor StopAfterFirst {
    enum Stop: Error { case expected }
    var count = 0
    func stop() async throws {
        count += 1
        try await Task.sleep(for: .milliseconds(100))
        throw Stop.expected
    }
}
