import Foundation
import CryptoKit
import Darwin

/// Only immutable imported files enter this worker. Bump when paragraph extraction changes.
actor CollectionPassages {
    struct Source: Equatable, Sendable {
        let digest: String
        let file: URL
        var key: String { "owned." + digest }
        var revision: String { "import-1:" + digest }
    }

    // Process-local only. The first reconciliation and explicit retry verify
    // bytes off the main actor. Later searches only stat unchanged files.
    private struct Stamp: Equatable {
        let inode: UInt64
        let size: Int64
        let seconds: Int
        let nanos: Int

        init(_ file: URL) throws {
            var info = stat()
            guard file.withUnsafeFileSystemRepresentation({ path in
                guard let path else { return false }
                return lstat(path, &info) == 0 && (info.st_mode & mode_t(Darwin.S_IFMT)) == mode_t(Darwin.S_IFREG) && access(path, R_OK) == 0
            }) else { throw PassageIndex.Failure.invalidInput }
            inode = UInt64(info.st_ino)
            size = info.st_size
            seconds = info.st_ctimespec.tv_sec
            nanos = info.st_ctimespec.tv_nsec
        }
    }
    private var verified: [String: Stamp] = [:]

    static func database(_ root: URL) -> URL {
        root.appendingPathComponent("PassageCache", isDirectory: true).appendingPathComponent("index.sqlite")
    }

    func reconcile(root: URL, books: [String: Source], force: Bool = false) throws -> Int {
        try Task.checkCancellation()
        verified = verified.filter { books[$0.key] != nil }
        let file = Self.database(root)
        let fm = FileManager.default
        if books.isEmpty && !fm.fileExists(atPath: file.path) { return 0 }
        var folder = file.deletingLastPathComponent()
        try fm.createDirectory(at: folder, withIntermediateDirectories: true)
        var flags = URLResourceValues()
        flags.isExcludedFromBackup = true
        try folder.setResourceValues(flags)
        let index = try PassageIndex(file: file)
        let revisions = try index.revisions()
        for key in revisions.keys where books[key] == nil {
            try Task.checkCancellation()
            try index.remove(book: key)
        }
        var failures = 0
        for (key, source) in books {
            try Task.checkCancellation()
            do {
                let stamp = try Stamp(source.file)
                let indexed = revisions[key] == source.revision
                if !force && indexed && verified[key] == stamp { continue }
                try autoreleasepool {
                    let bytes = try Data(contentsOf: source.file, options: .mappedIfSafe)
                    let id = SHA256.hash(data: bytes).map { String(format: "%02x", $0) }.joined()
                    guard id == source.digest else { throw PassageIndex.Failure.invalidInput }
                    guard try Stamp(source.file) == stamp else { throw PassageIndex.Failure.invalidInput }
                    if indexed { return }
                    let paragraphs = try ImportedBook.open(source.file).paragraphs
                    // CollectionStore cancels this task synchronously on membership changes.
                    try Task.checkCancellation()
                    guard try Stamp(source.file) == stamp else { throw PassageIndex.Failure.invalidInput }
                    try index.replace(book: key, revision: source.revision, paragraphs: paragraphs)
                }
                verified[key] = stamp
            } catch {
                verified[key] = nil
                try Task.checkCancellation()
                if revisions[key] != nil { try index.remove(book: key) }
                failures += 1
            }
        }
        return failures
    }

    struct Match: Identifiable {
        let hit: PassageIndex.Hit
        let text: String
        let phrase: String
        var id: String { "\(hit.book):\(hit.revision):\(hit.paragraph)" }
    }

    func search(_ phrase: String, root: URL, sources: [String: Source]) throws -> ([Match], Int) {
        try Task.checkCancellation()
        guard !sources.isEmpty else { return ([], 0) }
        let db = try PassageIndex(file: Self.database(root))
        var unavailable = 0
        for (key, source) in sources {
            try Task.checkCancellation()
            guard let stamp = verified[key], (try? Stamp(source.file)) == stamp else {
                if verified[key] != nil { try db.remove(book: key) }
                verified[key] = nil
                unavailable += 1
                continue
            }
        }
        let matches: [Match] = try db.find(phrase).compactMap { hit in
            guard verified[hit.book] != nil, sources[hit.book]?.revision == hit.revision else { return nil }
            return Match(hit: hit, text: try db.text(for: hit), phrase: phrase)
        }
        return (matches, unavailable)
    }

    func original(_ match: Match, source: Source) throws -> [Int: String] {
        let hit = match.hit
        guard source.key == hit.book, source.revision == hit.revision else { throw PassageIndex.Failure.invalidInput }
        let stamp = try Stamp(source.file)
        let bytes = try Data(contentsOf: source.file, options: .mappedIfSafe)
        guard SHA256.hash(data: bytes).map({ String(format: "%02x", $0) }).joined() == source.digest
        else { throw PassageIndex.Failure.invalidInput }
        try Task.checkCancellation()
        let lines = try ImportedBook.open(source.file).paragraphs
        let i = hit.paragraph
        guard try Stamp(source.file) == stamp, lines.indices.contains(i), lines[i] == match.text,
              let range = Range(hit.selection, in: lines[i]), lines[i][range] == match.phrase
        else { throw PassageIndex.Failure.invalidInput }
        return Dictionary(uniqueKeysWithValues: (max(0, i - 2)...min(lines.count - 1, i + 2)).map { ($0, lines[$0]) })
    }
}
