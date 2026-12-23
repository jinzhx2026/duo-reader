import Combine
import SwiftUI
import UIKit

// Compiled only in the disposable simulator checkout.
@MainActor enum E06Audit {
    static let original = Data(base64Encoded: "__A__")!
    static let replacement = Data(base64Encoded: "__B__")!
    static let id = "__ID__"
    static let key = "owned." + id
    static let anchor = key + ".paragraph"
    static let root = URL.documentsDirectory
    static let seed = ProcessInfo.processInfo.arguments.contains("-e06Seed")
    static let pid = ProcessInfo.processInfo.processIdentifier
    static let early = ProcessInfo.processInfo.arguments.contains("-earlyBackground")
    static var started: Double?
    static var left: Double?
    static var returned: Double?
    static var journal = ""
    static var restarted: Double?
    static var inactiveAt: Double?
    static var clean = true
    static func trace(_ event: String, _ t: Double) {
        let n = ReadingRecord.load(key: key, count: 40, store: .standard).extracts?.count ?? 0
        journal += "\(event) t=\(t) pid=\(pid) priorCommits=\(commits.count) extracts=\(n)\n"
        try! journal.write(to: root.appendingPathComponent("early-events"), atomically: true, encoding: .utf8)
        if n != 0 || !commits.isEmpty { clean = false }
    }
    static func timerStarted(_ index: Int) {
        guard early, commits.isEmpty else { return }
        let t = now
        trace("timer-\(index)", t)
        if index != 0 { clean = false }
        if left != nil { restarted = t }
        if started == nil {
            started = t
            // Test-only real system navigation, no simulated scene state or settings changes.
            DispatchQueue.main.async {
                UIApplication.shared.open(URL(string: UIApplication.openSettingsURLString)!)
            }
        }
    }
    static func earlyPhase(_ phase: ScenePhase) {
        guard early, let start = started else { return }
        let t = now
        trace("phase-\(phase)", t)
        if phase == .inactive && inactiveAt == nil { inactiveAt = t }
        if phase == .background && left == nil {
            left = t
            trace(t - start < 1.4 ? "before-deadline" : "INVALID-late-background", t)
        }
        if phase == .active, left != nil, returned == nil { returned = t }
    }
    static var moves: [(Int, Double)] = []
    static var commits: [Int] = []
    static var now: Double { ProcessInfo.processInfo.systemUptime }

    static var viewport = CGRect.zero
    static var edges = EdgeInsets()
    static var rows: [Int: (CGRect, Double)] = [:]
    static func sample(_ index: Int, _ rect: CGRect) {
        guard seed else { return }
        rows[index] = (rect, now)
    }
    static func dumpRows(_ event: String) {
        guard seed else { return }
        let stamp = now
        // Both row and viewport are global layout frames. Insets are reported separately.
        let clip = viewport
        print("E06 clip", stamp, event, clip, "insets", edges)
        for i in rows.keys.sorted() {
            guard let (rect, time) = rows[i], rect.width > 0, rect.height > 0 else { continue }
            let overlap = rect.intersection(clip)
            let fraction = overlap.isNull ? 0 : (overlap.width * overlap.height) / (rect.width * rect.height)
            print("E06 row", stamp, event, i, time, rect, fraction)
        }
    }

    static func move(_ i: Int) {
        guard seed, moves.last?.0 != i else { return }
        moves.append((i, now))
        print("E06 position", i, now)
    }

    static func commit(_ i: Int) {
        guard seed else { return }
        let stamp = now
        let wasClean = clean
        if early { trace("commit-\(i)", stamp) }
        else { precondition(moves.last?.0 == i && now - moves.last!.1 >= 1.4) }
        print("E06 commit", i, now - moves.last!.1, "uptime", now)
        dumpRows("commit")
        if early {
            let items = ReadingRecord.load(key: key, count: 40, store: .standard).extracts ?? []
            let good = wasClean && i == 0 && commits.isEmpty && items.count == 1 &&
                items.first?.index == 0 && items.first?.dwellRevision == "import-1:" + id
            var result = "FAIL"
            if let start = started, let inactive = inactiveAt, let exit = left, let back = returned, let fresh = restarted,
               inactive >= start, inactive <= exit, back - exit > 1.4, fresh >= exit,
               stamp - fresh >= 1.4, stamp - back >= 1.4, good {
                result = exit - start < 1.4 ? "PASS" : "INVALID-late-background"
            }
            let log = "early \(result) pid=\(pid) commit=\(stamp) cleanBefore=\(wasClean)"
            try! log.write(to: root.appendingPathComponent("early-proof"), atomically: true, encoding: .utf8)
            NotificationCenter.default.post(name: .init("E06Verified"), object: nil)
        }
        commits.append(i)
    }

    static func file(_ store: CollectionStore) -> URL {
        precondition(store.index.volumes.count == 1)
        let volume = store.index.volumes[0]
        let url = store.url(volume)
        precondition(volume.id == id && volume.storageKey == key)
        precondition(url.deletingLastPathComponent().lastPathComponent == "IsolatedE06")
        return url
    }

    static func verify(_ store: CollectionStore, changed: Bool = false) {
        let url = file(store)
        let expected = changed ? replacement : original
        precondition((try! Data(contentsOf: url)) == expected)
        let lines = try! ImportedBook.open(url).paragraphs
        precondition(lines.count == 40 && lines[2] == (changed ? "第三段的灯塔指向北岸码头。" : "__THIRD__"))
    }

    static func record() -> ReadingRecord {
        let r = ReadingRecord.load(key: key, count: 40, store: .standard)
        let items = r.extracts ?? []
        let saved = UserDefaults.standard.object(forKey: anchor) as? Int
        print("E06 stored", r.page, r.seen, r.paragraphCount, saved ?? -1, items.map(\.index))
        precondition(r.page == 2)
        precondition(r.seen == [0])
        precondition(r.paragraphCount == 40)
        precondition(saved == 2)
        precondition(items.map(\.index) == [0, 2] && items[1].text == "__THIRD__")
        precondition(items.allSatisfy { $0.capturedRevision == "import-1:" + id && $0.dwellRevision == $0.capturedRevision })
        return r
    }

    static let snapshot = root.appendingPathComponent("e06-record")
    static let timing = root.appendingPathComponent("e06-timing")
    static func finish(_ store: CollectionStore) {
        verify(store)
        let r = record()
        precondition(moves.map { $0.0 } == [0, 1, 2])
        precondition(commits == [0, 2])
        let skipped = moves[2].1 - moves[1].1
        precondition(skipped > 0 && skipped < 1.4)
        let lines = try! ImportedBook.open(file(store)).paragraphs
        precondition(r.extracts!.allSatisfy { $0.text.utf8.elementsEqual(lines[$0.index].utf8) })
        try! UserDefaults.standard.data(forKey: key)!.write(to: snapshot, options: .atomic)
        try! "seed=\(pid) moves=\(moves) skipped=\(skipped) commits=\(commits)\n"
            .write(to: timing, atomically: true, encoding: .utf8)
    }

    static func unchanged() {
        let prior = try! Data(contentsOf: snapshot)
        precondition(UserDefaults.standard.data(forKey: key) == prior)
        _ = record()
    }

    static func observe(_ phase: ScenePhase) {
        guard seed else { return }
        let event = "phase=\(phase) pid=\(pid) uptime=\(now)"
        print("E06", event)
        let prior = try! String(contentsOf: timing, encoding: .utf8)
        try! (prior + event + "\n").write(to: timing, atomically: true, encoding: .utf8)
    }

    static func reopen(_ store: CollectionStore) {
        precondition(ProcessInfo.processInfo.arguments.contains("-e06Reopen"))
        let log = try! String(contentsOf: timing, encoding: .utf8)
        let seedPID = String(log.prefix { $0 != " " }.dropFirst(5))
        print("E06 reopen", seedPID, pid, log)
        precondition(Int32(seedPID) != nil && seedPID != String(pid))
        precondition(log.contains("phase=background pid=\(seedPID) "))
        let url = URL.libraryDirectory.appendingPathComponent("Preferences")
            .appendingPathComponent(Bundle.main.bundleIdentifier! + ".plist")
        let disk = try! PropertyListSerialization.propertyList(from: Data(contentsOf: url), format: nil) as! [String: Any]
        let identical = disk[key] as? Data == (try! Data(contentsOf: snapshot))
        print("E06 disk", identical, disk[anchor] as? Int ?? -1)
        precondition(identical)
        precondition(disk[anchor] as? Int == 2)
        unchanged()
        verify(store)
        try! (log + "reopen=\(pid)\n").write(to: timing, atomically: true, encoding: .utf8)
    }

    static func route(_ volume: OwnedVolume, _ cited: Int?, _ position: Int?, _ current: ReadingRecord, _ lines: [String]) {
        guard ProcessInfo.processInfo.arguments.contains("-e06Reopen") else { return }
        precondition(volume.id == id && cited == 2 && position == 2 && lines[2] == "__THIRD__")
        let prior = try! JSONDecoder().decode(ReadingRecord.self, from: Data(contentsOf: snapshot))
        precondition(current == prior && record() == prior)
        try! "E06 route=3".write(to: root.appendingPathComponent("e06-route"), atomically: true, encoding: .utf8)
    }
}

@MainActor struct E06Fixture<Library: View>: View {
    @ObservedObject var store: CollectionStore
    @ViewBuilder let library: () -> Library
    @State private var ready = false
    @Environment(\.scenePhase) private var phase
    @State private var closed = false
    @State private var enter = false
    @State private var verified = false

    var body: some View {
        if closed {
            Text("已核对").accessibilityIdentifier("e06-closed")
                .onChange(of: phase, initial: true) { _, current in E06Audit.observe(current) }
        } else if ready {
            if E06Audit.early && !enter {
                Button("打开样书") { enter = true }.accessibilityIdentifier("early-enter")
            } else if E06Audit.seed {
                HingeBookWindow { viewport, insets in
                    VolumeText(close: { E06Audit.finish(store); closed = true },
                               volume: store.index.volumes[0], viewport: viewport, insets: insets, prepared: nil)
                }
                .onChange(of: phase) { E06Audit.earlyPhase(phase) }
                .onReceive(NotificationCenter.default.publisher(for: .init("E06Verified"))) { _ in verified = true }
                .overlay { if verified { Text("已核验").accessibilityIdentifier("early-ok") } }
            } else {
                library()
            }
        } else {
            ProgressView().task {
                if E06Audit.seed {
                    precondition(store.index.volumes.isEmpty)
                    precondition(UserDefaults.standard.object(forKey: E06Audit.key) == nil)
                    precondition(UserDefaults.standard.object(forKey: E06Audit.anchor) == nil)
                    let url = URL.temporaryDirectory.appendingPathComponent("菜园.epub")
                    try! E06Audit.original.write(to: url, options: .atomic)
                    store.receive([url])
                    while store.index.volumes.isEmpty || store.busy {
                        if Task.isCancelled { return }
                        try? await Task.sleep(for: .milliseconds(100))
                    }
                    E06Audit.verify(store)
                } else {
                    E06Audit.reopen(store)
                }
                ready = true
            }
        }
    }
}

@MainActor struct E06Files: View {
    let store: CollectionStore
    @State private var status = "idle"

    var body: some View {
        HStack {
            ForEach(["replace", "restore"], id: \.self) { action in
                Button(action) {
                    let change = action == "replace"
                    E06Audit.unchanged()
                    E06Audit.verify(store, changed: !change)
                    precondition(E06Audit.original.count == E06Audit.replacement.count)
                    let bytes = change ? E06Audit.replacement : E06Audit.original
                    try! bytes.write(to: E06Audit.file(store), options: .atomic)
                    E06Audit.verify(store, changed: change)
                    E06Audit.unchanged()
                    status = action
                }.accessibilityIdentifier("e06-" + action)
            }
            Text(status).accessibilityIdentifier("e06-done-" + status)
        }
    }
}
