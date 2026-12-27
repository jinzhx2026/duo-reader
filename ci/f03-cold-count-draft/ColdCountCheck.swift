import Foundation
import CryptoKit
import SQLite3

// Test-only synthetic TXT parser adapter. Compiles exact production worker/index,
// not a reproduction of the real EPUB/DOCX/TXT parser. No live catalog.
struct ImportedBook {
    let paragraphs: [String]
    private static let lock = NSLock()
    private static var opens: [String: Int] = [:]
    static func count(_ url: URL) -> Int {
        lock.lock(); defer { lock.unlock() }
        return opens[url.path, default: 0]
    }
    static func open(_ url: URL) throws -> ImportedBook {
        let text = try String(contentsOf: url, encoding: .utf8)
        lock.lock(); opens[url.path, default: 0] += 1; lock.unlock()
        return ImportedBook(paragraphs: text.split(separator: "\n").map(String.init))
    }
}

@main
enum ColdCountCheck {
    static func source(_ root: URL, filename: String, text: String) throws -> CollectionPassages.Source {
        let url = root.appendingPathComponent(filename)
        let data = Data(text.utf8)
        try data.write(to: url)
        let digest = SHA256.hash(data: data).map { String(format: "%02x",$0) }.joined()
        return CollectionPassages.Source(digest: digest, file: url)
    }
    static func writeDerived(_ db: URL, _ sql: String) throws {
        var handle: OpaquePointer?
        guard sqlite3_open_v2(db.path, &handle, SQLITE_OPEN_READWRITE,nil) == SQLITE_OK, let handle else {
            sqlite3_close(handle); throw PassageIndex.Failure.invalidInput
        }
        defer { sqlite3_close(handle) }
        guard sqlite3_exec(handle,sql,nil,nil,nil) == SQLITE_OK else { throw PassageIndex.Failure.invalidInput }
    }
    static func main() async throws {
        let root = FileManager.default.temporaryDirectory.appendingPathComponent("ColdCount-"+UUID().uuidString,isDirectory:true)
        try FileManager.default.createDirectory(at: root, withIntermediateDirectories: false)
        defer { try? FileManager.default.removeItem(at: root) }
        let a = try source(root,filename:"a.txt",text:"OrbitLantern A1\nOrbitLantern A2\nOrbitLantern A3")
        let b = try source(root,filename:"b.txt",text:"OrbitLantern B1\nOrbitLantern B2")
        let aBytes = try Data(contentsOf:a.file), bBytes = try Data(contentsOf:b.file)
        let books = [a.key:a,b.key:b]
        let db = CollectionPassages.database(root)
        func check(_ worker: CollectionPassages, hits: Int, unavailable: Int) async throws {
            let result = try await worker.search("OrbitLantern",root:root,sources:books)
            precondition(result.0.count == hits && result.1 == unavailable)
        }
        func reconcile(_ worker: CollectionPassages) async throws {
            let failures = try await worker.reconcile(root:root,books:books)
            precondition(failures == 0)
            try await check(worker,hits:5,unavailable:0)
        }

        try await reconcile(CollectionPassages())
        precondition(ImportedBook.count(a.file)==1 && ImportedBook.count(b.file)==1)
        // Deliberate SQLite deletion leaves the original file and FTS triggers intact.
        try writeDerived(db,"DELETE FROM passages WHERE book='\(a.key)' AND pos=2")
        let cold = CollectionPassages()
        try await reconcile(cold)
        precondition(ImportedBook.count(a.file)==2 && ImportedBook.count(b.file)==1)
        try await reconcile(CollectionPassages())
        precondition(ImportedBook.count(a.file)==2 && ImportedBook.count(b.file)==1)

        // Legacy database simulation: no persisted counts, but rows intact.
        // Reparse once, never bless derived counts; then cold reuse.
        try writeDerived(db,"DROP TABLE passage_counts")
        try await reconcile(CollectionPassages())
        precondition(ImportedBook.count(a.file)==3 && ImportedBook.count(b.file)==2)
        try await reconcile(CollectionPassages())
        precondition(ImportedBook.count(a.file)==3 && ImportedBook.count(b.file)==2)

        // Entire row set missing while count survives: only affected book reparsed.
        try writeDerived(db,"DELETE FROM passages WHERE book='\(a.key)'")
        try await reconcile(CollectionPassages())
        precondition(ImportedBook.count(a.file)==4 && ImportedBook.count(b.file)==2)

        // Archive/removal cleans both row and count, even if rows already absent.
        try writeDerived(db,"DELETE FROM passages WHERE book='\(a.key)'")
        let reduced = CollectionPassages()
        let failures = try await reduced.reconcile(root:root,books:[b.key:b])
        precondition(failures == 0)
        let snapshots = try PassageIndex(file:db).snapshots()
        precondition(snapshots[a.key] == nil && snapshots[b.key]?.complete == true)
        let finalA = try Data(contentsOf:a.file), finalB = try Data(contentsOf:b.file)
        precondition(finalA==aBytes && finalB==bBytes)
        print("F03_COLD_COUNT_SOURCE_REPARSE_OK")
    }
}
