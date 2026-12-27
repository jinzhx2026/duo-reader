import Foundation
import CryptoKit
import SQLite3

// Test-only synthetic TXT parser adapter. Compiles exact production worker/index,
// not a reproduction of the real EPUB/DOCX/TXT parser. No live catalog.
struct ImportedBook {
    let paragraphs: [String]
    private static let lock = NSLock()
    private static var opens: [String: Int] = [:]
    private static var snapshots: [String: [Data]] = [:]
    private static var snapshotAttempts: [String: Int] = [:]
    // Synchronous test-only hooks. Set/reset while the test is quiescent.
    // No hook or parser reads the pathname on the snapshot route.
    static var snapshotObserver: ((Data, URL) throws -> Void)?
    static var snapshotAfterRead: ((Data, URL) throws -> Void)?
    static var legacyObserver: ((URL) throws -> Void)?
    static var legacyAfterRead: ((URL) throws -> Void)?
    static func snapshotInputs(_ url: URL) -> [Data] {
        lock.lock(); defer { lock.unlock() }
        return snapshots[url.path, default: []]
    }
    static func snapshotAttemptCount(_ url: URL) -> Int {
        lock.lock(); defer { lock.unlock() }
        return snapshotAttempts[url.path, default: 0]
    }
    static func snapshotCount(_ url: URL) -> Int {
        snapshotInputs(url).count
    }
    static func count(_ url: URL) -> Int {
        lock.lock(); defer { lock.unlock() }
        return opens[url.path, default: 0]
    }
    static func open(_ url: URL) throws -> ImportedBook {
        try legacyObserver?(url)
        let text = try String(contentsOf: url, encoding: .utf8)
        try legacyAfterRead?(url)
        lock.lock(); opens[url.path, default: 0] += 1; lock.unlock()
        return ImportedBook(paragraphs: text.split(separator: "\n").map(String.init))
    }
    static func openSnapshot(_ bytes: Data, named url: URL) throws -> ImportedBook {
        lock.lock(); snapshotAttempts[url.path, default: 0] += 1; lock.unlock()
        guard url.isFileURL, url.pathExtension.lowercased() == "txt" else {
            throw PassageIndex.Failure.invalidInput
        }
        try snapshotObserver?(bytes, url)
        guard let text = String(data: bytes, encoding: .utf8) else {
            throw PassageIndex.Failure.invalidInput
        }
        try snapshotAfterRead?(bytes, url)
        lock.lock(); snapshots[url.path, default: []].append(bytes); lock.unlock()
        return ImportedBook(paragraphs: text.split(separator: "\n").map(String.init))
    }
}

