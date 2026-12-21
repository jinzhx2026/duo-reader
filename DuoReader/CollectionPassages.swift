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
}
