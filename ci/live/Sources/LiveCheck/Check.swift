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
        #if os(iOS) && MEMORY_PLAYBACK
        try await MemoryOutput.test(narrator, root: root, token: token)
        #else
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
        #endif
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

#if os(iOS) && MEMORY_PLAYBACK
/// Test-only. Keep two scheduled buffers at most. No file I/O on the playback path.
private actor MemoryOutput {
    enum Failure: Error { case format, timeout, interrupted, invalid }
    private let engine = AVAudioEngine()
    private let node = AVAudioPlayerNode()
    private let format = AVAudioFormat(standardFormatWithSampleRate: 44100, channels: 1)!
    private var completed = Set<Int>()
    private var clips = [NarrationPCM]()
    private var spoken = ""
    private var deadline = 0.0
    private var generation = 0
    private var lastEnd = 0.0
    private var began = 0.0
    private var now: Double { ProcessInfo.processInfo.systemUptime }

    func begin() throws {
        if !engine.isRunning {
            engine.attach(node)
            engine.connect(node, to: engine.mainMixerNode, format: format)
            engine.prepare()
            try engine.start()
        }
        generation += 1
        completed.removeAll()
        clips.removeAll()
        spoken = ""
        lastEnd = 0
    }

    private func done(_ id: Int, _ run: Int) {
        guard run == generation else { return }
        completed.insert(id)
        print("BUFFER_DONE", run, id, now)
    }

    private func tick() async throws {
        try Task.checkCancellation()
        guard engine.isRunning, node.isPlaying else { throw Failure.interrupted }
        guard now < deadline else { throw Failure.timeout }
        try await Task.sleep(for: .milliseconds(5))
    }

    func enqueue(_ audio: NarrationPCM, _ text: String, tap: Double, opened: Double) async throws {
        let id = clips.count
        let run = generation
        if id == 0 { print("PCM_READY", run, now-tap) }
        while id - completed.count >= 2 { try await tick() }
        guard audio.sampleRate == 44100,
              let buffer = AVAudioPCMBuffer(pcmFormat: format, frameCapacity: AVAudioFrameCount(audio.samples.count)),
              let channel = buffer.floatChannelData?[0] else { throw Failure.format }
        buffer.frameLength = buffer.frameCapacity
        audio.samples.withUnsafeBufferPointer { channel.update(from: $0.baseAddress!, count: $0.count) }
        let scheduled = now
        let late = id == 0 ? 0 : max(0, scheduled-lastEnd)
        lastEnd = max(scheduled, lastEnd) + audio.duration
        deadline = lastEnd + 15
        clips.append(audio)
        spoken += text
        node.scheduleBuffer(buffer, completionCallbackType: .dataPlayedBack) { @Sendable [weak self] _ in
            Task { await self?.done(id, run) }
        }
        if id == 0 {
            began = now
            node.play()
        }
        print("BUFFER_QUEUE", run, id, "AT", scheduled-tap, "DURATION", audio.duration, "EST_LATE", late)
        if id == 0 {
            guard let first = audio.samples.firstIndex(where: { abs($0) > 0.005 }) else { throw Failure.invalid }
            let lead = Double(first)/44100
            while true {
                try await tick()
                if let time = node.lastRenderTime, let pos = node.playerTime(forNodeTime: time),
                   Double(pos.sampleTime)/pos.sampleRate >= lead {
                    let t = now
                    print("MEMORY_CLOCK", run, "TAP", t-tap, "OPEN", t-opened, "LEAD", lead,
                          "THERMAL", ProcessInfo.processInfo.thermalState.rawValue)
                    break
                }
            }
        }
    }

    func finish(_ expected: String) async throws -> [NarrationPCM] {
        guard !clips.isEmpty, spoken == expected else { throw Failure.invalid }
        while completed.count < clips.count { try await tick() }
        let elapsed = now-began
        let total = clips.reduce(0.0) { $0 + $1.duration }
        guard elapsed >= total * 0.9 else { throw Failure.interrupted }
        node.stop()
        print("MEMORY_END", generation, clips.count, "ELAPSED", elapsed, "AUDIO", total)
        return clips
    }

    func stop() {
        node.stop()
        engine.stop()
    }

    static func test(_ narrator: LocalNarrator, root: URL, token: String) async throws {
        let output = MemoryOutput()
        let clock = { ProcessInfo.processInfo.systemUptime }
        do {
            let file = root.appendingPathComponent("DuoReader/ImportProof.txt")
            let opened = clock()
            let book = try ImportedBook.open(file)
            precondition(book.paragraphs[0].contains(token))
            let parsed = clock()
            // Overlap synthesis with output activation only on explicit playback.
            guard await narrator.prime(book, language: "en-US", priority: .userInitiated) != nil else { throw Failure.invalid }
            let activating = clock()
            try await output.begin()
            print("VOICE_STAGE", 1, opened, parsed, activating, clock())
            try await narrator.read(book, language: "en-US") { p, r, clip in
                let text = (book.paragraphs[p] as NSString).substring(with: r)
                try await output.enqueue(clip, text, tap: opened, opened: opened)
            }
            let all = try await output.finish(book.paragraphs.joined())
            precondition(all.count == 7)
            let start = clock()
            let again = try ImportedBook.open(file)
            let parsedAgain = clock()
            guard let task = await narrator.prime(again, language: "en-US") else { throw Failure.invalid }
            _ = try await task.value
            let tap = clock()
            print("PRIME_SECONDS", tap-start)
            try await output.begin()
            print("VOICE_STAGE", 2, start, parsedAgain, tap, clock())
            let single = ImportedBook(name: again.name, paragraphs: [again.paragraphs[0]], language: again.language)
            try await narrator.read(single, language: "en-US") { p, r, clip in
                let text = (single.paragraphs[p] as NSString).substring(with: r)
                try await output.enqueue(clip, text, tap: tap, opened: start)
            }
            let prepared = try await output.finish(single.paragraphs[0])
            guard prepared[0].samples == all[0].samples else { throw Failure.invalid }
            let jump = ImportedBook(name: book.name, paragraphs: [book.paragraphs[0],
                "We found a new key for room " + token + " upstairs."], language: "en")
            let seek = clock()
            guard await narrator.prime(jump, from: 1, language: "en-US", priority: .userInitiated) != nil else { throw Failure.invalid }
            let resuming = clock()
            try await output.begin()
            print("VOICE_STAGE", 3, seek, seek, resuming, clock())
            try await narrator.read(jump, from: 1, language: "en-US") { p, r, clip in
                guard p == 1 else { throw Failure.invalid }
                try await output.enqueue(clip, (jump.paragraphs[p] as NSString).substring(with: r), tap: seek, opened: seek)
            }
            let last = try await output.finish(jump.paragraphs[1])
            guard last.count == 1, last[0].samples != all[0].samples else { throw Failure.invalid }
            await output.stop()
            for (i, clip) in all.enumerated() {
                try clip.write(to: root.appendingPathComponent("audition/en-\(i).wav"))
            }
            try last[0].write(to: root.appendingPathComponent("audition/seek.wav"))
            print("MEMORY_VALIDATED", token)
        } catch {
            await output.stop()
            throw error
        }
    }
}
#endif
