import Foundation
import CryptoKit
import Darwin

// Actual worker/SQLite + deliberately synthetic TXT decoder. All renames
// are synchronous in a newly created temporary test directory, never a catalog.
enum F02SnapshotSwapCheck {
    enum Failure: Error { case check(String) }
    static func require(_ condition: @autoclosure () -> Bool, _ message: String) throws {
        guard condition() else { throw Failure.check(message) }
    }
    static func digest(_ bytes: Data) -> String {
        SHA256.hash(data: bytes).map { String(format: "%02x", $0) }.joined()
    }
    struct Stamp: Equatable {
        let inode: UInt64
        let size: Int64
        let seconds: Int
        let nanos: Int
        init(_ url: URL) throws {
            var st = stat()
            let rc = url.withUnsafeFileSystemRepresentation { path -> Int32 in
                guard let path else { return -1 }
                return lstat(path, &st)
            }
            try F02SnapshotSwapCheck.require(rc == 0 && (st.st_mode & mode_t(Darwin.S_IFMT)) == mode_t(Darwin.S_IFREG),
                        "expected actual regular source")
            inode = UInt64(st.st_ino)
            size = st.st_size
            seconds = st.st_ctimespec.tv_sec
            nanos = st.st_ctimespec.tv_nsec
        }
    }
    static func rename(_ from: URL, _ to: URL) throws {
        // Actual Darwin rename, no copy fallback, both fixed sibling dirs.
        let rc = from.withUnsafeFileSystemRepresentation { a -> Int32 in
            guard let a else { return -1 }
            return to.withUnsafeFileSystemRepresentation { b -> Int32 in
                guard let b else { return -1 }
                return Darwin.rename(a, b)
            }
        }
        try require(rc == 0, "controlled temporary parent rename failed")
    }
    static func fresh(_ root: URL, _ prefix: String) throws -> URL {
        let base = FileManager.default.temporaryDirectory.resolvingSymlinksInPath().standardizedFileURL
        let parent = root.resolvingSymlinksInPath().standardizedFileURL
        try require(root.isFileURL && parent.pathComponents.starts(with: base.pathComponents),
                    "fixture must stay under disposable temporary directory")
        let path = parent.appendingPathComponent(prefix + UUID().uuidString, isDirectory: true)
        try require(!FileManager.default.fileExists(atPath: path.path), "fresh fixture child required")
        try FileManager.default.createDirectory(at: path, withIntermediateDirectories: false)
        return path
    }
    static func clearHooks() {
        ImportedBook.snapshotObserver = nil
        ImportedBook.snapshotAfterRead = nil
        ImportedBook.legacyObserver = nil
        ImportedBook.legacyAfterRead = nil
    }
    static func assertNoHooks() throws {
        try require(ImportedBook.snapshotObserver == nil && ImportedBook.snapshotAfterRead == nil &&
                    ImportedBook.legacyObserver == nil && ImportedBook.legacyAfterRead == nil,
                    "shared synthetic parser not quiescent")
    }
    final class Swap {
        let current: URL
        let alternate: URL
        let parked: URL
        let file: URL
        let alternateFile: URL
        let original: Data
        let other: Data
        let originalStamp: Stamp
        let alternateStamp: Stamp
        var active = false
        var completed = 0
        init(_ root: URL) throws {
            let fm = FileManager.default
            let a = root.appendingPathComponent("current", isDirectory: true)
            let b = root.appendingPathComponent("alternate", isDirectory: true)
            let c = root.appendingPathComponent("parked", isDirectory: true)
            let originalBytes = Data("old context\nOrbitLantern exact target\nold ending".utf8)
            let otherBytes = Data("new context\nOrbitLantern exact target\nnew ending".utf8)
            try fm.createDirectory(at: a, withIntermediateDirectories: false)
            try fm.createDirectory(at: b, withIntermediateDirectories: false)
            let name = F02SnapshotSwapCheck.digest(originalBytes) + ".txt"
            let x = a.appendingPathComponent(name), y = b.appendingPathComponent(name)
            try F02SnapshotSwapCheck.require(originalBytes.count == otherBytes.count &&
                        F02SnapshotSwapCheck.digest(originalBytes) != F02SnapshotSwapCheck.digest(otherBytes),
                        "distinct same-size fixture bytes")
            try originalBytes.write(to: x)
            try otherBytes.write(to: y)
            let xStamp = try Stamp(x), yStamp = try Stamp(y)
            try F02SnapshotSwapCheck.require(xStamp != yStamp && xStamp.size == yStamp.size,
                        "actual different child inode stamp")
            current = a; alternate = b; parked = c
            file = x; alternateFile = y
            original = originalBytes; other = otherBytes
            originalStamp = xStamp; alternateStamp = yStamp
        }
        func begin(_ url: URL, bytes: Data?) throws {
            try F02SnapshotSwapCheck.require(url == file && !active, "one exact synthetic source and swap")
            let before = try Stamp(file)
            let actual = try Data(contentsOf: file)
            try F02SnapshotSwapCheck.require(before == originalStamp && actual == original, "exact original child before parser")
            if let bytes { try F02SnapshotSwapCheck.require(bytes == original && F02SnapshotSwapCheck.digest(bytes) == F02SnapshotSwapCheck.digest(original), "parser received exact verified owned bytes") }
            try F02SnapshotSwapCheck.rename(current, parked)
            do { try F02SnapshotSwapCheck.rename(alternate, current) }
            catch {
                try? F02SnapshotSwapCheck.rename(parked, current)
                throw error
            }
            active = true
            try assertAlternate(bytes)
        }
        func assertAlternate(_ bytes: Data?) throws {
            let named = try Data(contentsOf: file)
            let stamp = try Stamp(file)
            try F02SnapshotSwapCheck.require(active && named == other && stamp == alternateStamp && stamp != originalStamp,
                        "actual same pathname currently resolves alternate parent")
            if let bytes { try F02SnapshotSwapCheck.require(bytes == original && bytes != named, "owned parser input unchanged during actual swap") }
        }
        func restore() throws {
            try F02SnapshotSwapCheck.require(active, "no unowned parent restore")
            try F02SnapshotSwapCheck.rename(current, alternate)
            do { try F02SnapshotSwapCheck.rename(parked, current) }
            catch {
                try? F02SnapshotSwapCheck.rename(alternate, current)
                throw error
            }
            active = false
            let st = try Stamp(file), old = try Data(contentsOf: file)
            let altSt = try Stamp(alternateFile), alt = try Data(contentsOf: alternateFile)
            try F02SnapshotSwapCheck.require(st == originalStamp && old == original && altSt == alternateStamp && alt == other,
                        "actual parent restoration preserves both child stamps and bytes")
        }
        func end(_ url: URL, bytes: Data?) throws {
            try F02SnapshotSwapCheck.require(url == file && active, "actual parser return on same source")
            try assertAlternate(bytes)
            try restore() // before exact worker post-parse stamp guard
            completed += 1
        }
    }
    static func swapCase(root: URL, legacy: Bool) async throws {
        let home = try fresh(root, "F02ParentSwap-")
        defer { try? FileManager.default.removeItem(at: home) }
        let swap = try Swap(home)
        try assertNoHooks()
        defer {
            clearHooks()
            if swap.active { try? swap.restore() }
        }
        // Both adapters deliberately perform the same real parent-directory
        // operation. Candidate must call only snapshot; preimage only legacy.
        ImportedBook.snapshotObserver = { bytes, url in try swap.begin(url, bytes: bytes) }
        ImportedBook.snapshotAfterRead = { bytes, url in try swap.end(url, bytes: bytes) }
        ImportedBook.legacyObserver = { url in try swap.begin(url, bytes: nil) }
        ImportedBook.legacyAfterRead = { url in try swap.end(url, bytes: nil) }

        let source = CollectionPassages.Source(digest: digest(swap.original), file: swap.file)
        let books = [source.key: source]
        let worker = CollectionPassages()
        let failures = try await worker.reconcile(root: home, books: books)
        try require(failures == 0 && swap.completed == 1 && !swap.active,
                    "exact worker initial reconcile accepted one controlled parse")
        let target = try await worker.search("OrbitLantern", root: home, sources: books)
        try require(target.1 == 0 && target.0.count == 1 && target.0[0].hit.book == source.key &&
                    target.0[0].hit.revision == source.revision && target.0[0].hit.paragraph == 1 &&
                    target.0[0].text == "OrbitLantern exact target", "actual target still has exact source revision")
        let original = try await worker.search("old context", root: home, sources: books)
        let alternate = try await worker.search("new context", root: home, sources: books)
        try require(original.1 == 0 && alternate.1 == 0 &&
                    original.0.count == (legacy ? 0 : 1) && alternate.0.count == (legacy ? 1 : 0),
                    "actual indexed neighbors distinguish verified vs reopened bytes")
        let context = try await worker.original(target.0[0], source: source)
        let expected = legacy
            ? [0: "new context", 1: "OrbitLantern exact target", 2: "new ending"]
            : [0: "old context", 1: "OrbitLantern exact target", 2: "old ending"]
        try require(context == expected && swap.completed == 2 && !swap.active,
                    "actual original() context distinguishes verified vs reopened data")
        if legacy {
            try require(ImportedBook.count(swap.file) == 2 && ImportedBook.snapshotCount(swap.file) == 0 && ImportedBook.snapshotAttemptCount(swap.file) == 0,
                        "exact old worker really reopened twice")
        } else {
            try require(ImportedBook.count(swap.file) == 0 && ImportedBook.snapshotInputs(swap.file) == [swap.original, swap.original] && ImportedBook.snapshotAttemptCount(swap.file) == 2,
                        "exact new worker never reopened and parsed only verified owned Data twice")
        }
        let finalStamp = try Stamp(swap.file), finalBytes = try Data(contentsOf: swap.file)
        try require(finalStamp == swap.originalStamp && finalBytes == swap.original,
                    "original source unchanged after index and context")
    }
    static func sparse(_ url: URL, _ size: UInt64) throws {
        try Data().write(to: url)
        let h = try FileHandle(forWritingTo: url)
        defer { try? h.close() }
        try h.truncate(atOffset: size)
        let stamp = try Stamp(url)
        try require(stamp.size == Int64(size), "actual sparse length")
    }
    static func edgeBounds(root: URL) async throws {
        let home = try fresh(root, "F02Bounds-")
        defer { try? FileManager.default.removeItem(at: home) }
        try assertNoHooks()
        var sources = [CollectionPassages.Source]()
        func file(_ name: String, _ bytes: Data, _ id: String? = nil) throws -> URL {
            let u = home.appendingPathComponent(name)
            try bytes.write(to: u)
            sources.append(.init(digest: id ?? digest(bytes), file: u))
            return u
        }
        _ = try file("empty.txt", Data())
        _ = try file("wrong.txt", Data("wrong digest".utf8), String(repeating: "0", count: 64))
        _ = try file("unadmitted.docx", Data("not a document".utf8))
        let txt = home.appendingPathComponent("too-large.txt")
        let epub = home.appendingPathComponent("too-large.epub")
        try sparse(txt, (8 << 20) + 1)
        try sparse(epub, (128 << 20) + 1)
        sources.append(.init(digest: String(repeating: "1", count: 64), file: txt))
        sources.append(.init(digest: String(repeating: "2", count: 64), file: epub))
        let leaf = home.appendingPathComponent("link.txt")
        let harmless = home.appendingPathComponent("synthetic-target.txt")
        let content = Data("safe synthetic target".utf8)
        try content.write(to: harmless)
        try FileManager.default.createSymbolicLink(at: leaf, withDestinationURL: harmless)
        sources.append(.init(digest: digest(content), file: leaf))
        let fifo = home.appendingPathComponent("pipe.txt")
        let fifoRC = fifo.withUnsafeFileSystemRepresentation { path -> Int32 in
            guard let path else { return -1 }
            return Darwin.mkfifo(path, mode_t(S_IRUSR | S_IWUSR))
        }
        try require(fifoRC == 0, "actual synthetic FIFO creation")
        sources.append(.init(digest: String(repeating: "3", count: 64), file: fifo))
        let books = Dictionary(uniqueKeysWithValues: sources.map { ($0.key, $0) })
        let worker = CollectionPassages()
        let failures = try await worker.reconcile(root: home, books: books)
        try require(failures == sources.count, "every exact invalid source rejected")
        for source in sources {
            try require(ImportedBook.count(source.file) == 0 && ImportedBook.snapshotCount(source.file) == 0 && ImportedBook.snapshotAttemptCount(source.file) == 0,
                        "no parser entry for rejected source")
        }
        let revisions = try PassageIndex(file: CollectionPassages.database(home)).revisions()
        try require(revisions.isEmpty, "rejected source produced no derived rows")
    }
    static func run(root: URL) async throws {
        try await swapCase(root: root, legacy: false)
        try await edgeBounds(root: root)
        print("F02_ACTUAL_WORKER_VERIFIED_SNAPSHOT_SWAP_OK")
    }
    static func legacyCounterexample(root: URL) async throws {
        try await swapCase(root: root, legacy: true)
        print("F02_EXACT_LEGACY_WORKER_WRONG_CONTEXT_OBSERVED")
    }
}
#if F02_SNAPSHOT_MAIN
@main
enum F02SnapshotHostMain {
    static func main() async throws {
        let root = FileManager.default.temporaryDirectory
        let args = Array(CommandLine.arguments.dropFirst())
        if args.isEmpty { try await F02SnapshotSwapCheck.run(root: root) }
        else if args == ["--legacy-counterexample"] { try await F02SnapshotSwapCheck.legacyCounterexample(root: root) }
        else { throw F02SnapshotSwapCheck.Failure.check("unknown fixture arguments") }
    }
}
#endif
