import Foundation
import AVFoundation

// Bundle recordings and a validated local edition. No network or model runtime.
enum StudioEdition {
    static let voices = ["zf_001", "zf_021", "zm_009", "zm_029"]
    static let names = ["女声一", "女声二", "男声一", "男声二"]
    static let harborID = "harbor-B"
    static func isStudio(_ id: String) -> Bool { id == harborID || voices.contains(id) }

    struct NarratedPage: Decodable {
        let lines: [String]
        let audio: Data
        // Measured sentence boundaries as fractions of the complete page.
        let starts: [Double]

        func position(at fraction: Double) -> (Int, Double) {
            let i = starts.lastIndex(where: { $0 <= fraction }) ?? 0
            let end = i + 1 < starts.count ? starts[i + 1] : 1
            return (i, min(1, max(0, (fraction - starts[i]) / (end - starts[i]))))
        }
    }

    private static let catalog: Set<String> = {
        let editions: [LibraryText] = [.harbor, .river, .night, .maps]
        return Set(editions.flatMap { $0.pages }.flatMap { LampText($0).lines } +
                   ["天快亮了，潮水刚刚退去。", "你听，远处是不是有船靠岸了？"])
    }()

    static func covers(_ lines: [String]) -> Bool {
        lines.allSatisfy { catalog.contains($0) }
    }

    static var harborURL: URL {
        URL.applicationSupportDirectory.appendingPathComponent("HarborNarration.plist")
    }

    actor Archive {
        static let shared = Archive()
        private var harbor: [NarratedPage] = []

        private func readEdition(_ url: URL) throws -> (Data, [NarratedPage]) {
            let handle = try FileHandle(forReadingFrom: url)
            defer { try? handle.close() }
            let limit = 12 * 1024 * 1024
            guard let bytes = try handle.read(upToCount: limit + 1), bytes.count <= limit
            else { throw CocoaError(.fileReadTooLarge) }
            let book = try PropertyListDecoder().decode([NarratedPage].self, from: bytes)
            let originals = LibraryText.harbor.pages
            guard book.count == originals.count else { throw CocoaError(.fileReadCorruptFile) }
            for (page, original) in zip(book, originals) {
                guard page.lines == LampText(original).lines,
                      page.starts.count == page.lines.count, page.starts.first == 0,
                      page.starts.allSatisfy({ $0 >= 0 && $0 < 1 }),
                      zip(page.starts, page.starts.dropFirst()).allSatisfy({ $0.0 < $0.1 })
                else { throw CocoaError(.fileReadCorruptFile) }
                let audio = try AVAudioPlayer(data: page.audio)
                guard audio.duration > 0, audio.duration.isFinite else { throw CocoaError(.fileReadCorruptFile) }
            }
            return (bytes, book)
        }

        func install(_ url: URL) throws {
            let scoped = url.startAccessingSecurityScopedResource()
            defer { if scoped { url.stopAccessingSecurityScopedResource() } }
            let (bytes, book) = try readEdition(url)
            let target = StudioEdition.harborURL
            try FileManager.default.createDirectory(at: target.deletingLastPathComponent(),
                                                    withIntermediateDirectories: true)
            try bytes.write(to: target, options: .atomic)
            harbor = book
        }

        func page(matching lines: [String]) throws -> NarratedPage {
            if harbor.isEmpty { harbor = try readEdition(StudioEdition.harborURL).1 }
            guard let page = harbor.first(where: { $0.lines == lines })
            else { throw CocoaError(.fileReadCorruptFile) }
            return page
        }

        private var last = ""
        private var clips: [String: Data] = [:]

        func clip(_ sentence: String, voice: String) throws -> Data {
            guard StudioEdition.isStudio(voice) else { throw CocoaError(.fileNoSuchFile) }
            if last != voice {
                guard let url = Bundle.main.url(forResource: "Studio-" + voice, withExtension: "plist")
                    else { throw CocoaError(.fileNoSuchFile) }
                let bytes = try Data(contentsOf: url, options: .mappedIfSafe)
                clips = try PropertyListDecoder().decode([String: Data].self, from: bytes)
                last = voice
            }
            guard let data = clips[sentence]
                else { throw CocoaError(.fileNoSuchFile) }
            return data
        }
    }
}

@MainActor
final class StudioPlayer: NSObject, AVAudioPlayerDelegate {
    private var player: AVAudioPlayer?
    private var finish: ((Bool) -> Void)?
    private var ticker: Task<Void, Never>?
    private var savedTime: TimeInterval = 0

    func stop(reset: Bool) {
        ticker?.cancel()
        ticker = nil
        if let player, player.isPlaying { savedTime = player.currentTime }
        if reset { savedTime = 0 }
        player?.delegate = nil
        player?.stop()
        player = nil
        finish = nil
    }

    func positionForNextStart(_ seconds: TimeInterval) {
        stop(reset: true)
        savedTime = max(0, seconds)
    }

    func start(_ data: Data, speed: Double, startFraction: Double? = nil, progress: @escaping (Double) -> Void,
               completion: @escaping (Bool) -> Void) throws {
        let next = try AVAudioPlayer(data: data)
        next.delegate = self
        next.enableRate = true
        next.rate = Float(speed)
        if let startFraction { savedTime = startFraction * next.duration }
        if savedTime < next.duration { next.currentTime = savedTime }
        player = next
        finish = completion
        guard next.play() else { stop(reset: true); completion(false); return }
        ticker = Task { [weak self, weak next] in
            while !Task.isCancelled, let next, self?.player === next {
                if next.isPlaying && next.duration > 0 {
                    progress(min(1, next.currentTime / next.duration))
                }
                try? await Task.sleep(nanoseconds: 100_000_000)
            }
        }
    }

    private func complete(_ source: AVAudioPlayer, success: Bool) {
        guard player === source else { return }
        let action = finish
        stop(reset: true)
        action?(success)
    }

    nonisolated func audioPlayerDidFinishPlaying(_ player: AVAudioPlayer, successfully flag: Bool) {
        Task { @MainActor [weak self] in self?.complete(player, success: flag) }
    }

    nonisolated func audioPlayerDecodeErrorDidOccur(_ player: AVAudioPlayer, error: Error?) {
        Task { @MainActor [weak self] in self?.complete(player, success: false) }
    }
}
