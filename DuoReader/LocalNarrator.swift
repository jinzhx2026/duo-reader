#if canImport(Supertonic)
import Foundation
import Supertonic
#if canImport(NaturalLanguage)
import NaturalLanguage
#endif

/// The reader never initiates a model download. Install separately, then warm once.
actor LocalNarrator {
    enum Failure: Error { case missingAssets, unsupportedLanguage, invalidAudio }
    static let shared = LocalNarrator()
    private var engine: Supertonic?
    private let threads: Int
    private let fixedSeed: UInt64?

    init(threads: Int = 2, fixedSeed: UInt64? = nil) {
        self.threads = threads
        self.fixedSeed = fixedSeed
    }

    func prepare(from directory: URL = ModelAssets.defaultDirectory) throws {
        guard engine == nil else { return }
        let assets = ModelAssets(directory: directory)
        guard assets.isComplete else { throw Failure.missingAssets }
        engine = try Supertonic(assets: assets, threads: threads)
    }

    nonisolated static func phrases(_ paragraph: String) -> [String] {
        #if canImport(NaturalLanguage)
        let tokenizer = NLTokenizer(unit: .sentence)
        tokenizer.string = paragraph
        let spans = tokenizer.tokens(for: paragraph.startIndex..<paragraph.endIndex)
        #else
        // Linux benchmark only. Apple's sentence tokenizer runs on device.
        let spans = paragraph.ranges(of: /[^.!?。！？]+[.!?。！？]*\s*/)
        #endif
        guard spans.count > 1 else { return [paragraph] }
        // Use the original text between sentence starts so nothing is dropped.
        let points = [paragraph.startIndex] + spans.dropFirst().map { $0.lowerBound } + [paragraph.endIndex]
        return zip(points, points.dropFirst()).map { String(paragraph[$0..<$1]) }
    }

    // One volatile opening per engine. No text is uploaded or persisted.
    private struct Opening: Equatable, Sendable {
        let name: String
        let paragraph: Int
        let text: String
        let language: String
    }
    private var opening: (key: Opening, task: Task<Audio, Error>)?

    func discardOpening() {
        opening?.task.cancel()
        opening = nil
    }

    /// Call after the reading position settles, never as a prerequisite for play.
    @discardableResult
    func prime(_ book: ImportedBook, from position: Int = 0, language: String,
               priority: TaskPriority = .utility) -> Task<Audio, Error>? {
        guard book.paragraphs.indices.contains(position),
              let phrase = Self.phrases(book.paragraphs[position]).first,
              let tag = SynthesisLanguage(languageCode: language), tag != .unspecified else {
            discardOpening()
            return nil
        }
        let key = Opening(name: book.name, paragraph: position, text: phrase, language: language)
        if let opening, opening.key == key { return opening.task }
        discardOpening()
        let task = Task(priority: priority) { try await self.render(phrase, language: language) }
        opening = (key, task)
        return task
    }

    private func takeOpening(_ key: Opening) -> Task<Audio, Error>? {
        guard let opening else { return nil }
        self.opening = nil
        if opening.key == key { return opening.task }
        opening.task.cancel()
        return nil
    }

    private enum Event: Sendable {
        case rendered(Int, NSRange, NarrationPCM)
        case finished
    }

    /// One synthesis at a time. Let synthesis continue independently while the
    /// sink plays, but keep at most three future sentences (including in-flight).
    nonisolated func read(_ book: ImportedBook, from position: Int = 0, language: String,
                          play: @escaping @Sendable (Int, NSRange, NarrationPCM) async throws -> Void) async throws {
        guard book.paragraphs.indices.contains(position) else {
            await discardOpening()
            throw ImportedBook.Failure.empty
        }
        var rows = book.paragraphs.enumerated().dropFirst(position).makeIterator()
        var paragraph = 0
        var parts = [String]().makeIterator()
        var offset = 0
        func next() -> (Int, NSRange, String)? {
            while true {
                if let phrase = parts.next() {
                    let length = phrase.utf16.count
                    defer { offset += length }
                    return (paragraph, NSRange(location: offset, length: length), phrase)
                }
                guard let row = rows.next() else { return nil }
                paragraph = row.offset
                offset = 0
                parts = Self.phrases(row.element).makeIterator()
            }
        }

        var incoming = next()
        try await withThrowingTaskGroup(of: Event.self) { group in
            var playing = false
            var rendering = false
            var queue: [(Int, NSRange, NarrationPCM)] = []
            while true {
                try Task.checkCancellation()
                if !playing, !queue.isEmpty {
                    let (position, span, clip) = queue.removeFirst()
                    playing = true
                    group.addTask {
                        try Task.checkCancellation()
                        try await play(position, span, clip)
                        return .finished
                    }
                }
                if !rendering, let line = incoming, queue.count < 3,
                   queue.reduce(0.0, { $0 + $1.2.duration }) < 6 {
                    incoming = next()
                    let endsParagraph = incoming?.0 != line.0
                    rendering = true
                    group.addTask {
                        let raw: Audio
                        if line.0 == position && line.1.location == 0,
                           let pending = await self.takeOpening(Opening(name: book.name, paragraph: position,
                                                                       text: line.2, language: language)) {
                            do {
                                raw = try await withTaskCancellationHandler {
                                    try await pending.value
                                } onCancel: { pending.cancel() }
                            } catch {
                                try Task.checkCancellation()
                                raw = try await self.render(line.2, language: language)
                            }
                        } else {
                            raw = try await self.render(line.2, language: language)
                        }
                        try Task.checkCancellation()
                        return .rendered(line.0, line.1, NarrationPCM(raw.samples,
                            rate: raw.sampleRate, endsParagraph: endsParagraph))
                    }
                }
                guard let event = try await group.next() else { break }
                switch event {
                case let .rendered(position, span, clip):
                    queue.append((position, span, clip))
                    rendering = false
                case .finished:
                    playing = false
                }
            }
        }
    }

    func render(_ phrase: String, language: String) async throws -> Audio {
        try Task.checkCancellation()
        guard let tag = SynthesisLanguage(languageCode: language), tag != .unspecified else {
            throw Failure.unsupportedLanguage
        }
        try prepare()
        guard let engine else { throw Failure.missingAssets }
        #if MEMORY_PLAYBACK
        let started = ProcessInfo.processInfo.systemUptime
        #endif
        let pcm = try await engine.synthesize(phrase, in: tag, with: Voice.female1,
                                               options: SynthesisOptions(quality: .reference, speed: 1,
                                                   seed: fixedSeed ?? UInt64.random(in: .min ... .max)))
        #if MEMORY_PLAYBACK
        let finished = ProcessInfo.processInfo.systemUptime
        print("VOICE_INFERENCE", started, finished, pcm.samples.count)
        #endif
        try Task.checkCancellation()
        guard pcm.sampleRate == 44100, pcm.samples.count > 4410,
              pcm.samples.allSatisfy({ $0.isFinite }), pcm.samples.contains(where: { abs($0) > 0.005 })
        else { throw Failure.invalidAudio }
        return pcm
    }
}

/// Keep sentence-internal timing intact. Only discard excess leading and
/// trailing room tone, with safety margins around quiet consonants.
struct NarrationPCM: Sendable {
    let samples: [Float]
    let sampleRate: Int
    var duration: Double { Double(samples.count) / Double(sampleRate) }

    init(_ raw: [Float], rate: Int, endsParagraph: Bool) {
        sampleRate = rate
        let width = max(1, rate / 200)
        func audible(_ start: Int) -> Bool {
            let stop = min(start + width, raw.count)
            let energy = raw[start..<stop].reduce(Float(0)) { $0 + $1 * $1 }
            return energy > Float(stop - start) * 0.000001
        }
        let frames = stride(from: 0, to: raw.count, by: width)
        guard let first = frames.first(where: audible),
              let last = stride(from: (raw.count-1)/width*width, through: 0, by: -width).first(where: audible)
        else { samples = raw; return }
        let lower = max(0, first - rate / 10)
        let upper = min(raw.count, last + width + rate * (endsParagraph ? 46 : 26) / 100)
        var trimmed = Array(raw[lower..<upper])
        let fade = min(width, trimmed.count / 2)
        for i in 0..<fade {
            let gain = Float(i) / Float(fade)
            if lower > 0 { trimmed[i] *= gain }
            if upper < raw.count { trimmed[trimmed.count - 1 - i] *= gain }
        }
        samples = trimmed
    }
}
#endif
