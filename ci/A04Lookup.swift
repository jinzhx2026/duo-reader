// Linux diagnostics only. No AVFoundation, catalog assets, speech or document text.
import Foundation
import Dispatch

struct Key: Hashable {
    var engine = "system"
    var operation = "discovery"
    var language = "zh-CN"
    var identifier = ""
    var generation = 0
}

// Controlled provider. With join enabled only concurrent discovery calls can share
// a flight. No persistent cache, no retries, and no shared speaker or request.
final class Provider: @unchecked Sendable {
    static let shared = Provider()
    final class Flight {
        let key: Key
        var done = false
        var result: String?
        init(_ key: Key) { self.key = key }
    }
    private let condition = NSCondition()
    private var flights = [Flight]()
    private var arrivals = 0
    private var join = false
    private var enumerations = 0
    private var output = [String]()
    func reset(join: Bool) {
        condition.withLock {
            precondition(flights.allSatisfy(\.done))
            self.join = join
            flights.removeAll()
            arrivals = 0
            enumerations = 0
            output.removeAll()
        }
    }
    func query(_ key: Key) -> String? {
        condition.lock()
        defer { condition.unlock() }
        let f: Flight
        if join, key.operation == "discovery",
           let other = flights.first(where: { !$0.done && $0.key == key }) {
            f = other
        } else {
            f = Flight(key)
            flights.append(f)
        }
        arrivals += 1
        condition.broadcast()
        while !f.done { condition.wait() }
        return f.result
    }
    func expect(_ count: Int, _ keys: [Key]) {
        condition.lock()
        defer { condition.unlock() }
        while arrivals < count { condition.wait() }
        precondition(arrivals == count && flights.map(\.key) == keys)
    }
    func finish(_ index: Int, _ value: String?) {
        condition.withLock {
            let f = flights[index]
            precondition(!f.done)
            f.result = value
            f.done = true
            condition.broadcast()
        }
    }
    func trace(_ phase: String, join: Bool) {
        condition.withLock {
            let lookups = flights.map { $0.key.operation + "/" + $0.key.language }
            print("A04", phase, "join", join, "queries", lookups, "enumerations", enumerations, "sink", output)
        }
    }
    func enumerated() { condition.withLock { enumerations += 1 } }
    func emit(_ item: String) { condition.withLock { output.append(item) } }
    func check(_ expected: [String], lists: Int = 0) {
        condition.withLock { precondition(output == expected && enumerations == lists) }
    }
}

struct AVSpeechSynthesisVoice {
    enum Quality { case standard, enhanced, premium }
    enum Trait { case isNoveltyVoice, isPersonalVoice }
    let identifier: String
    let language: String
    let quality: Quality
    var name: String { identifier }
    let voiceTraits: Set<Trait>
    init(_ id: String, _ tag: String, _ q: Quality = .standard, traits: Set<Trait> = []) {
        identifier = id
        language = tag
        quality = q
        voiceTraits = traits
    }
    init?(discovery: String) {
        guard let id = Provider.shared.query(Key(language: discovery)) else { return nil }
        self.init(id, discovery)
    }
    init?(language: String) {
        guard let id = Provider.shared.query(Key(operation: "read", language: language)) else { return nil }
        self.init(id, language)
    }
    init?(identifier: String) {
        guard let id = Provider.shared.query(Key(operation: "id", language: "", identifier: identifier)) else { return nil }
        self.init(id, "zh-CN")
    }
    static func speechVoices() -> [Self] {
        Provider.shared.enumerated()
        return [Self("basic", "zh-CN"), Self("enhanced", "zh-CN", .enhanced),
                Self("best", "zh-CN", .premium), Self("island", "zh-TW", .premium),
                Self("private", "zh-CN", .premium, traits: [.isPersonalVoice])]
    }
}
struct NLLanguageRecognizer {
    enum Language: String { case zh }
    func processString(_ text: String) {}
    func languageHypotheses(withMaximum: Int) -> [Language: Double] { [:] }
}
struct LampProfile {
    var identifier = ""
    func utterance(_ line: String, voice: AVSpeechSynthesisVoice) -> AVSpeechUtterance {
        AVSpeechUtterance(line + "/" + voice.identifier)
    }
}
final class AVSpeechUtterance {
    let result: String
    init(_ value: String) { result = value }
}
protocol AVSpeechSynthesizerDelegate: AnyObject {}
final class AVSpeechSynthesizer {
    enum Boundary { case immediate }
    weak var delegate: AVSpeechSynthesizerDelegate?
    func stopSpeaking(at: Boundary) {}
    func speak(_ item: AVSpeechUtterance) { Provider.shared.emit(item.result) }
}

// PRODUCTION

private extension LampSpeaker {
    func drain() { queue.sync {} }
    @discardableResult
    func play(_ label: String, id: String = "", forced: String? = nil) -> LampRequest {
        let request = LampRequest()
        read(label, context: "x", languageHint: nil, forcedLanguage: forced,
             profile: LampProfile(identifier: id), request: request, selectedVoice: { _ in },
             update: { _, error in if error != nil { Provider.shared.emit("unavailable") } })
        return request
    }
}

@main
enum Checks {
    static let p = Provider.shared
    static func preparePair(join: Bool) {
        p.reset(join: join)
        let warm = LampSpeaker(), reader = LampSpeaker()
        let done = DispatchGroup()
        for speaker in [warm, reader] {
            done.enter()
            speaker.prepare(loaded: { choices in
                if choices.count > 1 {
                    precondition(choices.first?.id == "best" && !choices.contains { $0.id == "private" })
                    done.leave()
                }
            }, ready: {})
        }
        p.expect(2, join ? [Key()] : [Key(), Key()])
        p.finish(0, "basic")
        if !join { p.finish(1, "basic") }
        done.wait()
        reader.play("auto")
        reader.play("selected", id: "basic")
        reader.play("forced", id: "basic", forced: "zh-Hant")
        reader.drain()
        p.check(["auto/best", "selected/basic", "forced/island"], lists: 2)
        p.expect(2, join ? [Key()] : [Key(), Key()])
        p.trace("catalog-ready", join: join)
    }

    static func isolation() {
        p.reset(join: true)
        let done = DispatchGroup()
        var keys = [Key]()
        let a = LampRequest(), b = LampRequest()
        func start(_ key: Key, _ token: LampRequest, _ expected: String?, _ count: Int) {
            done.enter()
            DispatchQueue.global().async {
                let answer = p.query(key)
                precondition(answer == expected)
                if let answer, token.willSubmit() { p.emit(answer) }
                done.leave()
            }
            p.expect(count, keys)
        }
        keys.append(Key())
        start(Key(), a, "late", 1)
        start(Key(), b, "late", 2)
        a.cancel()
        for key in [Key(engine: "other"), Key(language: "zh-TW"),
                    Key(identifier: "manual"), Key(generation: 1)] {
            keys.append(key)
            start(key, LampRequest(), nil, keys.count + 1)
            p.finish(keys.count - 1, nil)
        }
        p.check([])
        p.finish(0, "late")
        done.wait()
        p.check(["late"])
        precondition(!a.didSubmit && b.didSubmit)
        // No result is retained after either success or unavailability.
        keys.append(Key())
        start(Key(), LampRequest(), nil, 7)
        p.finish(5, nil)
        done.wait()
        p.check(["late"])
        keys.append(Key())
        start(Key(), LampRequest(), "explicit", 8)
        p.finish(6, "explicit")
        done.wait()
        p.check(["late", "explicit"])
        print("A04 key isolation, subscriber cancellation, no negative cache or hidden retry PASS")
    }

    static func staleRead() {
        p.reset(join: true)
        let reader = LampSpeaker()
        let lookup = Key(operation: "read", language: "zh-cn")
        let old = reader.play("old")
        p.expect(1, [lookup])
        old.cancel()
        reader.stop()
        let current = reader.play("current", id: "chosen")
        p.check([])
        p.finish(0, "late")
        let manual = Key(operation: "id", language: "", identifier: "chosen")
        p.expect(2, [lookup, manual])
        p.finish(1, "chosen")
        reader.drain()
        precondition(!old.didSubmit && current.didSubmit)
        p.check(["current/chosen"])
        let missing = reader.play("fail", forced: "en-US")
        let english = Key(operation: "read", language: "en-us")
        p.expect(3, [lookup, manual, english])
        p.finish(2, nil)
        reader.drain()
        precondition(!missing.didSubmit)
        p.check(["current/chosen", "unavailable"])
        reader.play("again", forced: "en-US")
        p.expect(4, [lookup, manual, english, english])
        p.finish(3, "en")
        reader.drain()
        p.check(["current/chosen", "unavailable", "again/en"])
        print("A04 late request gate, changed manual ID and explicit unavailable recovery PASS")
    }
    // Same input, different completion order. Keep warmup pending until after
    // the reader submits. An independent reader could have finished its catalog.
    static func stalledWarmup(join: Bool) {
        p.reset(join: join)
        let warm = LampSpeaker(), reader = LampSpeaker()
        let warmDone = DispatchSemaphore(value: 0)
        let readerDone = DispatchSemaphore(value: 0)
        warm.prepare(loaded: { if $0.count > 1 { warmDone.signal() } }, ready: {})
        p.expect(1, [Key()])
        reader.prepare(loaded: { if $0.count > 1 { readerDone.signal() } }, ready: {})
        p.expect(2, join ? [Key()] : [Key(), Key()])
        if !join {
            p.finish(1, "basic")
            readerDone.wait()
        }
        let pending = reader.play("live")
        if join {
            // The separate playback miss is still allowed. A default voice
            // can now win before the delayed list reveals the premium voice.
            p.expect(3, [Key(), Key(operation: "read", language: "zh-cn")])
            p.finish(1, "basic")
        }
        reader.drain()
        precondition(pending.didSubmit)
        p.check([join ? "live/basic" : "live/best"], lists: join ? 0 : 1)
        p.trace("warm-still-pending", join: join)
        p.finish(0, "basic")
        warmDone.wait()
        if join { readerDone.wait() }
        reader.drain()
        p.check([join ? "live/basic" : "live/best"], lists: 2)
    }

    static func main() {
        preparePair(join: false)
        preparePair(join: true)
        isolation()
        staleRead()
        stalledWarmup(join: false)
        stalledWarmup(join: true)
        print("A04 REJECT discovery sharing: catalog timing can change voice quality")
    }
}
