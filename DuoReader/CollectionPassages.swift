import Foundation
import CryptoKit

/// Only immutable imported files enter this worker. Bump when paragraph extraction changes.
actor CollectionPassages {
    struct Source: Equatable, Sendable {
        let digest: String
        let file: URL
        var key: String { "owned." + digest }
        var revision: String { "import-1:" + digest }
    }

    static func database(_ root: URL) -> URL {
        root.appendingPathComponent("PassageCache", isDirectory: true).appendingPathComponent("index.sqlite")
    }

    func reconcile(root: URL, books: [String: Source]) throws -> Int {
        try Task.checkCancellation()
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
            guard fm.fileExists(atPath: source.file.path) else {
                try index.remove(book: key)
                failures += 1
                continue
            }
            if revisions[key] == source.revision { continue }
            do {
                try autoreleasepool {
                    let bytes = try Data(contentsOf: source.file, options: .mappedIfSafe)
                    let id = SHA256.hash(data: bytes).map { String(format: "%02x", $0) }.joined()
                    guard id == source.digest else { throw PassageIndex.Failure.invalidInput }
                    let paragraphs = try ImportedBook.open(source.file).paragraphs
                    // CollectionStore cancels this task synchronously on membership changes.
                    try Task.checkCancellation()
                    try index.replace(book: key, revision: source.revision, paragraphs: paragraphs)
                }
            } catch {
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

    func search(_ phrase: String, root: URL, sources: [String: Source]) throws -> [Match] {
        try Task.checkCancellation()
        guard !sources.isEmpty else { return [] }
        let db = try PassageIndex(file: Self.database(root))
        return try db.find(phrase).compactMap { hit in
            guard sources[hit.book]?.revision == hit.revision else { return nil }
            return Match(hit: hit, text: try db.text(for: hit), phrase: phrase)
        }
    }

    func original(_ match: Match, source: Source) throws -> [Int: String] {
        let hit = match.hit
        guard source.key == hit.book, source.revision == hit.revision else { throw PassageIndex.Failure.invalidInput }
        let bytes = try Data(contentsOf: source.file, options: .mappedIfSafe)
        guard SHA256.hash(data: bytes).map({ String(format: "%02x", $0) }).joined() == source.digest
        else { throw PassageIndex.Failure.invalidInput }
        try Task.checkCancellation()
        let lines = try ImportedBook.open(source.file).paragraphs
        let i = hit.paragraph
        guard lines.indices.contains(i), lines[i] == match.text,
              let range = Range(hit.selection, in: lines[i]), lines[i][range] == match.phrase
        else { throw PassageIndex.Failure.invalidInput }
        return Dictionary(uniqueKeysWithValues: (max(0, i - 2)...min(lines.count - 1, i + 2)).map { ($0, lines[$0]) })
    }
}
