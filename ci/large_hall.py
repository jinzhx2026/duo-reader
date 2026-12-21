"""Instrument disposable target in the #393 scale branch only."""
from pathlib import Path

def instrument(inject):
    with Path("DuoReaderUITests/LargeHallTests.swift").open("x") as out:
        out.write(Path("ci/LargeHallTests.swift").read_text())
    # Prepare only the same manifest and bytes in a separate non-hall process.
    inject("CollectionStore", 'if ProcessInfo.processInfo.arguments.contains("-storeProbe") {',
           'if ProcessInfo.processInfo.arguments.contains("-storeProbe") || ProcessInfo.processInfo.arguments.contains("-scaleHall") {')
    inject("CollectionStore", "        precondition(Thread.isMainThread)", """
        if ProcessInfo.processInfo.arguments.contains("-seed") { return }
        precondition(Thread.isMainThread)""")
    inject("CollectionStore", "            try check(change { $0.volumes = volumes })", """
            try check(change { $0.volumes = volumes })
            return "prepared=169" """)
    inject("DuoReaderApp", "init() { LampVoice.warmImport()", 'init() { ArchiveAudit.record("app-init"); LampVoice.warmImport()')
    inject("CollectionStore", "        defer { arrange(); syncPassages() }", r"""
        ArchiveAudit.record("store-init")
        defer {
            arrange()
            ArchiveAudit.record("arranged")
            syncPassages()
            ArchiveAudit.record("sync-us-\(baselineSync)-books-\(index.volumes.count)")
        }""")
    inject("LibraryView", 'private static let file = FileManager.default.temporaryDirectory.appendingPathComponent("shelf-events.tsv")',
           'private static let file = URL.documentsDirectory.appendingPathComponent(ProcessInfo.processInfo.arguments.contains("-warmHall") ? "warm.tsv" : "cold.tsv")')
    inject("CollectionPassages", "        defer { baseline.us = (DispatchTime.now().uptimeNanoseconds - started) / 1000 }", r"""
        var successful = false
        defer {
            let end = DispatchTime.now().uptimeNanoseconds
            baseline.us = (end - started) / 1000
            let p = ProcessInfo.processInfo
            let file = URL.documentsDirectory.appendingPathComponent(p.arguments.contains("-warmHall") ? "warm.worker" : "cold.worker")
            let result = "\(p.processIdentifier) \(started) \(end) \(baseline.hashed) \(baseline.bytes) \(baseline.rows) \(baseline.main) \(successful)"
            try? result.write(to: file, atomically: true, encoding: .utf8)
            if let signal = p.environment["F03_SIGNAL"] {
                CFNotificationCenterPostNotification(CFNotificationCenterGetDarwinNotifyCenter(), CFNotificationName(rawValue: signal as CFString), nil, nil, true)
            }
        }""")
    inject("CollectionPassages", "        return failures", "        successful = failures == 0\n        return failures")
