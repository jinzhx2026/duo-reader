// Dormant Apple-only adapter. Never compile on Linux or activate in App.
import AVFoundation

@MainActor final class LampNativeMediaSessionBackend: LampMediaSessionBackend {
    private let session: AVAudioSession
    fileprivate init() { session = AVAudioSession.sharedInstance() }

    func configurePlaybackSpokenAudio() throws {
        try session.setCategory(.playback, mode: .spokenAudio)
    }
    func activate() throws {
        try session.setActive(true)
    }
    func deactivateNotifyingOthers() throws {
        try session.setActive(false, options: .notifyOthersOnDeactivation)
    }
}

@MainActor enum LampProcessMediaSession {
    // Exactly one gate for explicit future native integration.
    static let shared = LampMediaSessionGate(backend: LampNativeMediaSessionBackend())
}
