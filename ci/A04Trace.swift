import Foundation
import Dispatch

// Only generated into the disposable diagnostic build. No free-form payloads.
final class A04Trace: @unchecked Sendable {
    static let shared = A04Trace()
    enum Stage: String, Codable {
        case created, mandarin, otherLanguage, rejected, warm, prepare, ready, synth, discovery, enumeration, catalog, tap, entry, request
        case read, work, identifier, saved, automatic, language, manual, ranked, fallback, regional
        case detector, unavailable, selected, submitted, didStart, range, finished, cancel, timeout
        case firstText, lastText, mismatch, completedPage, openSettings, disappeared, clearedPage
        case studio, narrated, close, pcm, stopAccepted, stopRejected, didCancel, retryTap, stuck, reset
    }
    enum Edge: String, Codable { case mark, begin, end, empty }
    struct Event: Codable {
        let ns: UInt64
        let speaker, generation, span, quality: Int
        let stage: Stage
        let edge: Edge
    }
    private let lock = NSLock()
    private let origin = DispatchTime.now().uptimeNanoseconds
    private var next = 0
    private var rows = [Event]()
    private var live = [ObjectIdentifier: Int]()
    private var ranges = Set<Int>()
    func serial() -> Int { lock.withLock { next += 1; return next } }
    func speaker() -> Int {
        let id = serial()
        log(.created, id)
        return id
    }
    func log(_ stage: Stage, _ speaker: Int, _ generation: Int = 0,
             _ edge: Edge = .mark, _ span: Int = 0, quality: Int = -1) {
        lock.withLock {
            rows.append(Event(ns: DispatchTime.now().uptimeNanoseconds - origin,
                              speaker: speaker, generation: generation, span: span,
                              quality: quality, stage: stage, edge: edge))
        }
    }
    func measure<T>(_ stage: Stage, _ speaker: Int, _ generation: Int,
                    _ call: () -> T?) -> T? {
        let span = serial()
        log(stage, speaker, generation, .begin, span)
        let value = call()
        log(stage, speaker, generation, value == nil ? .empty : .end, span)
        return value
    }
    func bind(_ item: AnyObject, _ generation: Int) {
        lock.withLock { live[ObjectIdentifier(item)] = generation }
    }
    func callback(_ stage: Stage, _ item: AnyObject, _ speaker: Int) {
        let generation = lock.withLock { () -> Int? in
            guard let g = live[ObjectIdentifier(item)] else { return nil }
            if stage == .range && !ranges.insert(g).inserted { return nil }
            if stage == .finished { live.removeValue(forKey: ObjectIdentifier(item)) }
            return g
        }
        if let generation { log(stage, speaker, generation) }
    }
    func data() throws -> Data {
        let snapshot = lock.withLock { rows }
        return try JSONEncoder().encode(snapshot)
    }
    #if os(iOS)
    private let writer = DispatchQueue(label: "a04.diagnostic.writer", qos: .utility)
    private var timer: DispatchSourceTimer?
    func start() {
        let clock = DispatchSource.makeTimerSource(queue: writer)
        timer = clock
        clock.setEventHandler { [weak self] in
            guard let self else { return }
            let file = URL.documentsDirectory.appendingPathComponent("a04-stages.json")
            try? self.data().write(to: file, options: .atomic)
        }
        clock.schedule(deadline: .now(), repeating: .seconds(1))
        clock.resume()
    }
    #endif
}
