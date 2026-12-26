import Foundation
import CryptoKit
import SQLite3

// Test-only synthetic TXT adapter: actual worker/SQLite code, no user files,
// third-party parser or network. Also compiles against pre-followup worker.
struct ImportedBook {
    let paragraphs: [String]
    private static let lock = NSLock()
    private static var opens = 0
    static var count: Int { lock.lock(); defer { lock.unlock() }; return opens }
    static func open(_ url: URL) throws -> ImportedBook {
        let text = try String(contentsOf:url,encoding:.utf8)
        lock.lock(); opens += 1; lock.unlock()
        return ImportedBook(paragraphs:text.split(separator:"\n").map(String.init))
    }
}
@main
enum TermsIntegrityCheck {
    static func mutate(_ db: URL, _ sql: String) throws {
        var conn: OpaquePointer?
        guard sqlite3_open_v2(db.path,&conn,SQLITE_OPEN_READWRITE,nil)==SQLITE_OK, let conn else {
            sqlite3_close(conn); throw PassageIndex.Failure.invalidInput
        }
        defer { sqlite3_close(conn) }
        guard sqlite3_exec(conn,sql,nil,nil,nil)==SQLITE_OK else { throw PassageIndex.Failure.invalidInput }
    }
    static func main() async throws {
        let root=FileManager.default.temporaryDirectory.appendingPathComponent("TermsIntegrity-"+UUID().uuidString,isDirectory:true)
        try FileManager.default.createDirectory(at:root,withIntermediateDirectories:false)
        defer { try? FileManager.default.removeItem(at:root) }
        let original=root.appendingPathComponent("test.txt")
        let bytes=Data("OrbitLantern along the shore.\nOrbitLantern returns.".utf8)
        try bytes.write(to:original)
        let digest=SHA256.hash(data:bytes).map{String(format:"%02x",$0)}.joined()
        let src=CollectionPassages.Source(digest:digest,file:original)
        let books=[src.key:src]
        let worker=CollectionPassages()
        let db=CollectionPassages.database(root)
        func retry() async throws {
            let fails=try await worker.reconcile(root:root,books:books,force:true)
            precondition(fails==0)
            let result=try await worker.search("OrbitLantern",root:root,sources:books)
            precondition(result.0.count==2 && result.1==0)
            precondition(ImportedBook.count==1,"healthy passage source unexpectedly reparsed")
        }
        func rejectMissingTerms() async throws {
            var rejected=false
            do { _ = try await worker.search("OrbitLantern",root:root,sources:books) }
            catch { rejected=true }
            precondition(rejected,"FTS inconsistency masqueraded as zero hits")
            // Exact short SQL search does not depend on terms.
            let short=try await worker.search("Or",root:root,sources:books)
            precondition(short.0.count==2 && short.1==0)
            precondition(ImportedBook.count==1)
        }
        try await retry()
        let miss=try await worker.search("NoSuchLongPhrase",root:root,sources:books)
        precondition(miss.0.isEmpty && miss.1==0)
        try await retry() // healthy rank 1 => no rebuild, no source reparse
        try mutate(db,"INSERT INTO terms(terms) VALUES('delete-all')")
        try await rejectMissingTerms()
        try await retry()
        try mutate(db,"DROP TABLE terms")
        try await rejectMissingTerms() // initializer silently recreates empty external index
        try await retry()
        let after=try Data(contentsOf:original)
        precondition(after==bytes)
        print("F03 actual worker terms integrity checks passed")
    }
}
