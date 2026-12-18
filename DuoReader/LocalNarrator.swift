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

    func prepare(from directory: URL = ModelAssets.defaultDirectory) throws {
        guard engine == nil else { return }
        let assets = ModelAssets(directory: directory)
        guard assets.isComplete else { throw Failure.missingAssets }
        engine = try Supertonic(assets: assets)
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

    /// Hold the current audio plus one look-ahead. The sink returns at playback
    /// completion. Cancellation also cancels the unconsumed synthesis task.
    nonisolated func read(_ book: ImportedBook, language: String,
                          play: @escaping @Sendable (Int, NSRange, Audio) async throws -> Void) async throws {
        var rows = book.paragraphs.enumerated().makeIterator()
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

        guard var item = next() else { return }
        var current = try await render(item.2, language: language)
        while true {
            try Task.checkCancellation()
            guard let following = next() else {
                try await play(item.0, item.1, current)
                return
            }
            async let pending = render(following.2, language: language)
            try await play(item.0, item.1, current)
            current = try await pending
            item = following
        }
    }

    func render(_ phrase: String, language: String) async throws -> Audio {
        try Task.checkCancellation()
        guard let tag = SynthesisLanguage(languageCode: language), tag != .unspecified else {
            throw Failure.unsupportedLanguage
        }
        try prepare()
        guard let engine else { throw Failure.missingAssets }
        let pcm = try await engine.synthesize(phrase, in: tag, with: Voice.female1,
                                               options: SynthesisOptions(quality: .reference, speed: 1))
        try Task.checkCancellation()
        guard pcm.sampleRate == 44100, pcm.samples.count > 4410,
              pcm.samples.allSatisfy({ $0.isFinite }), pcm.samples.contains(where: { abs($0) > 0.005 })
        else { throw Failure.invalidAudio }
        return pcm
    }
}
#endif
