import SwiftUI
import AVFoundation

// Only called by the disposable non-first-paragraph import target.
struct ListenPlan {
    static let format = ProcessInfo.processInfo.arguments.contains("-audioTXT") ? "txt" : "epub"
    static let bytes = Data(base64Encoded: format == "txt" ? "__TXT__" : "__EPUB__")!
    static let paragraphs = __PARAGRAPHS__
    static let trace = URL.documentsDirectory.appendingPathComponent("audio-" + format + ".json")
}

final class ListenTrace: @unchecked Sendable {
    static let shared = ListenTrace()
    struct Event: Codable {
        let name: String
        let page: Int
        let time: Double
        var identifier = ""
        var language = ""
        var quality = 0
        var rate: Float = 0
        var pitch: Float = 0
        var volume: Float = 0
        var same = false
    }
    private let lock = NSLock()
    private var events = [Event]()
    private var page = 0
    private var current: ObjectIdentifier?
    private var rangeSeen = false
    private var now: Double { ProcessInfo.processInfo.systemUptime }

    func mark(_ name: String, _ number: Int) {
        lock.withLock {
            page = number
            events.append(Event(name: name, page: number, time: now))
        }
    }
    func submit(_ item: AVSpeechUtterance, _ voice: AVSpeechSynthesisVoice) {
        lock.withLock {
            current = ObjectIdentifier(item)
            rangeSeen = false
            var event = Event(name: "submit", page: page, time: now)
            event.identifier = voice.identifier
            event.language = voice.language
            event.quality = Int(voice.quality.rawValue)
            event.rate = item.rate
            event.pitch = item.pitchMultiplier
            event.volume = item.volume
            event.same = ListenPlan.paragraphs.indices.contains(page - 1) &&
                item.speechString == ListenPlan.paragraphs[page - 1]
            events.append(event)
        }
    }
    func callback(_ name: String, _ item: AVSpeechUtterance) {
        lock.withLock {
            guard current == ObjectIdentifier(item) else { return }
            if name == "range" {
                guard !rangeSeen else { return }
                rangeSeen = true
            }
            events.append(Event(name: name, page: page, time: now))
        }
    }
    func stage(_ name: String, _ source: AnyObject) {
        lock.withLock {
            events.append(Event(name: "stage-\(name)-\(ObjectIdentifier(source))", page: page, time: now))
        }
        if name == "timeout" { save() }
    }
    func finish(_ number: Int) {
        mark("return", number)
        save()
    }
    func save() {
        let data = lock.withLock { try! JSONEncoder().encode(events) }
        try! data.write(to: ListenPlan.trace, options: .atomic)
    }
}

// A separate synthesis-only request after the UI process has terminated.
// Never feeds a buffer back to the application or saves audio.
final class ListenPCM: @unchecked Sendable {
    private let lock = NSLock()
    private var result: String?
    private var delivered: Double?
    private var started = 0.0
    private let synth = AVSpeechSynthesizer()

    @MainActor func measure(_ event: ListenTrace.Event) async -> String {
        guard let voice = AVSpeechSynthesisVoice(identifier: event.identifier),
              voice.identifier == event.identifier, event.same else { return "unavailable" }
        let item = AVSpeechUtterance(string: ListenPlan.paragraphs[event.page - 1])
        item.voice = voice
        item.rate = event.rate
        item.volume = event.volume
        item.pitchMultiplier = event.pitch
        lock.withLock { started = ProcessInfo.processInfo.systemUptime }
        synth.write(item) { [weak self] buffer in
            guard let self, let pcm = buffer as? AVAudioPCMBuffer, pcm.frameLength > 0 else { return }
            let stamp = ProcessInfo.processInfo.systemUptime
            self.lock.withLock {
                guard self.result == nil else { return }
                let ms = (stamp - self.started) * 1000
                if self.delivered == nil { self.delivered = ms }
                let n = Int(pcm.frameLength)
                let stride = pcm.stride
                let nonzero: Bool
                if let p = pcm.floatChannelData {
                    nonzero = (0..<n).contains { abs(p[0][$0 * stride]) > 0.0001 }
                } else if let p = pcm.int16ChannelData {
                    nonzero = (0..<n).contains { abs(Int(p[0][$0 * stride])) > 3 }
                } else if let p = pcm.int32ChannelData {
                    nonzero = (0..<n).contains { abs(Int(p[0][$0 * stride])) > 214748 }
                } else { return }
                if nonzero {
                    self.result = "firstBufferMs=\(self.delivered!) signalBufferMs=\(ms) hz=\(pcm.format.sampleRate)"
                }
            }
        }
        let end = Date().addingTimeInterval(45)
        while Date() < end {
            if let value = lock.withLock({ result }) { return value }
            try? await Task.sleep(for: .milliseconds(50))
        }
        return "timeout"
    }
}

struct ImportedAudioFixture: View {
    @EnvironmentObject private var store: CollectionStore
    @State private var volume: OwnedVolume?
    @State private var status = ""
    var body: some View {
        Group {
            if let volume {
                HingeBookWindow { viewport, insets in
                    VolumeText(close: {}, volume: volume, viewport: viewport, insets: insets, prepared: nil)
                }
            } else if !status.isEmpty {
                Text(status).accessibilityIdentifier("audio-proof")
            } else {
                ProgressView().task {
                    do { try await prepare() }
                    catch { status = "audio fixture failure \(error)" }
                }
            }
        }
    }
    @MainActor private func prepare() async throws {
        let checking = ProcessInfo.processInfo.arguments.contains("-audioCheck")
        let ext = ListenPlan.format
        if !checking {
            let url = FileManager.default.temporaryDirectory.appendingPathComponent("晨渡." + ext)
            try ListenPlan.bytes.write(to: url, options: .atomic)
            store.receive([url])
            let end = Date().addingTimeInterval(40)
            while !store.index.volumes.contains(where: { $0.file.hasSuffix("." + ext) }) && Date() < end {
                try await Task.sleep(for: .milliseconds(100))
            }
        }
        guard let book = store.index.volumes.first(where: { $0.file.hasSuffix("." + ext) }),
              try Data(contentsOf: store.url(book)) == ListenPlan.bytes,
              try ImportedBook.open(store.url(book)).paragraphs == ListenPlan.paragraphs else {
            status = "import mismatch"
            return
        }
        let defaults = UserDefaults.standard
        let key = book.storageKey + ".paragraph"
        if !checking {
            defaults.set(2, forKey: key)
            volume = book
            return
        }
        let events = try JSONDecoder().decode([ListenTrace.Event].self, from: Data(contentsOf: ListenPlan.trace))
        guard defaults.integer(forKey: key) == 4,
              ReadingRecord.load(key: book.storageKey, count: ListenPlan.paragraphs.count, store: defaults).page == 4 else { status = "anchor mismatch"; return }
        if ProcessInfo.processInfo.arguments.contains("-anchorOnly") {
            status = "disk=5 navigation only"
            return
        }
        guard let first = events.first(where: { $0.name == "submit" && $0.page == 3 }) else {
            status = "disk=5 no-submit"
            return
        }
        let metric = await ListenPCM().measure(first)
        status = "disk=5 " + metric
    }
}
