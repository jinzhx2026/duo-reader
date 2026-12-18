import Foundation
import AVFoundation

// Only packaged sentences can be resolved. No network access or model runtime.
enum StudioEdition {
    static let voices = ["zf_001", "zf_021", "zm_009", "zm_029"]
    static let names = ["女声一", "女声二", "男声一", "男声二"]
    static func isStudio(_ id: String) -> Bool { voices.contains(id) }

    private static let catalog: Set<String> = {
        let editions: [LibraryText] = [.harbor, .river, .night, .maps]
        return Set(editions.flatMap { $0.pages }.flatMap { LampText($0).lines } +
                   ["天快亮了，潮水刚刚退去。", "你听，远处是不是有船靠岸了？"])
    }()

    static func covers(_ lines: [String]) -> Bool {
        lines.allSatisfy { catalog.contains($0) }
    }

    actor Archive {
        static let shared = Archive()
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

    func start(_ data: Data, speed: Double, progress: @escaping (Double) -> Void,
               completion: @escaping (Bool) -> Void) throws {
        let next = try AVAudioPlayer(data: data)
        next.delegate = self
        next.enableRate = true
        next.rate = Float(speed)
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
