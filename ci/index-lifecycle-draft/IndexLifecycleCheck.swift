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
enum IndexLifecycleCheck {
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
        let root = FileManager.default.temporaryDirectory.appendingPathComponent("IndexLifecycle-"+UUID().uuidString,isDirectory:true)
        try FileManager.default.createDirectory(at: root, withIntermediateDirectories: false)
        defer { try? FileManager.default.removeItem(at: root) }
        let a = try source(root,filename:"a.txt",text:"OrbitLantern A1\nOrbitLantern A2\nOrbitLantern A3")
        let b = try source(root,filename:"b.txt",text:"OrbitLantern B1\nOrbitLantern B2")
        let aBytes = try Data(contentsOf: a.file), bBytes = try Data(contentsOf: b.file)
        let books = [a.key:a,b.key:b]
        let worker = CollectionPassages()
        let db = CollectionPassages.database(root)
        func expect(_ worker: CollectionPassages, hits: Int, unavailable: Int, phrase: String = "OrbitLantern") async throws {
            let result = try await worker.search(phrase,root:root,sources:books)
            precondition(result.0.count == hits && result.1 == unavailable,"unexpected result count/unavailable: \(result.0.count)/\(result.1)")
        }
        func repair(_ worker: CollectionPassages) async throws {
            let failures = try await worker.reconcile(root:root,books:books,force:true)
            precondition(failures == 0)
            try await expect(worker,hits:5,unavailable:0)
        }
        try await repair(worker)
        precondition(ImportedBook.count(a.file)==1 && ImportedBook.count(b.file)==1)
        try await expect(worker,hits:0,unavailable:0,phrase:"NoExactHit")
        let stable = try await worker.reconcile(root:root,books:books)
        precondition(stable == 0 && ImportedBook.count(a.file)==1 && ImportedBook.count(b.file)==1)

        // Cold/unverified search before reconcile must report unavailable
        // without deleting structurally healthy matching derived rows.
        let cold = CollectionPassages()
        try await expect(cold,hits:0,unavailable:2)
        let cached = try await cold.reconcile(root:root,books:books,force:true)
        precondition(cached == 0)
        try await expect(cold,hits:5,unavailable:0)
        precondition(ImportedBook.count(a.file)==1 && ImportedBook.count(b.file)==1,
                     "healthy cold cache was unnecessarily reparsed")

        // Old implementation created a new empty database and returned []/0.
        try FileManager.default.removeItem(at:db)
        try await expect(worker,hits:0,unavailable:2)
        try await repair(worker)
        precondition(ImportedBook.count(a.file)==2 && ImportedBook.count(b.file)==2)

        // Same-revision missing tail: positions remain contiguous, but the
        // process-local expected row count rejects this incomplete snapshot.
        try writeDerived(db,"DELETE FROM passages WHERE book='\(a.key)' AND pos=2")
        try await expect(worker,hits:2,unavailable:1)
        try await repair(worker)
        precondition(ImportedBook.count(a.file)==3 && ImportedBook.count(b.file)==2)

        // Mixed/wrong revision retains same number of rows. Only bad derived
        // rows are removed, other valid book remains searchable.
        try writeDerived(db,"UPDATE passages SET rev='obsolete' WHERE book='\(a.key)' AND pos=1")
        try await expect(worker,hits:2,unavailable:1)
        try await repair(worker)
        precondition(ImportedBook.count(a.file)==4 && ImportedBook.count(b.file)==2)

        // Cold worker can detect an internal gap from native metadata without
        // prior count. Valid remaining book must not be reparsed on cold hash.
        try writeDerived(db,"DELETE FROM passages WHERE book='\(a.key)' AND pos=1")
        let restarted = CollectionPassages()
        let failures = try await restarted.reconcile(root:root,books:books)
        precondition(failures==0)
        try await expect(restarted,hits:5,unavailable:0)
        precondition(ImportedBook.count(a.file)==5 && ImportedBook.count(b.file)==2)
        let finalA = try Data(contentsOf:a.file), finalB = try Data(contentsOf:b.file)
        precondition(finalA==aBytes && finalB==bBytes,"original source changed")
        print("F03 derived index lifecycle checks passed")
    }
}
