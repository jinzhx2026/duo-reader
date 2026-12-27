import Foundation
import CryptoKit
import SQLite3

// Synthetic fixture, same source parser adapter in both actual worker builds.
// No user library, device, app, UI or real format parser measurement.
@main
enum F03Benchmark {
    static let booksCount = 169
    static let rowsPerBook = 128
    static let totalRows = booksCount * rowsPerBook
    static let targetBook = 168
    static let tailRow = 127
    static let hitRow = 117
    static let hit = "OrbitLanternAcrossTheReef"
    static let tail = "OrbitLanternTailWitnessUnique"
    static let miss = "NoSuchF03BenchmarkToken"
    struct Corpus {
        let sources: [String: CollectionPassages.Source]
        let texts: [String: Data]
        let target: CollectionPassages.Source
        let bytes: Int
    }
    struct Facts: Codable {
        let rows: Int
        let books: Int
        let targetRows: Int
        let countTable: Bool
        let witnesses: Int
        let witnessRows: Int
    }
    struct Report: Codable {
        let version: String
        let pid: Int32
        let variant: String
        let phase: String
        let books: Int
        let originalRows: Int
        let bytes: Int
        let parses: Int
        let targetParses: Int
        let otherParses: Int
        let facts: Facts
        let repaired: Bool
        let tailHits: Int
        let unavailable: Int
        let nanos: [String: UInt64]
    }
    static func require(_ yes: @autoclosure () -> Bool, _ label: String) throws {
        if !yes() { throw PassageIndex.Failure.database("benchmark invariant: "+label) }
    }
    static func digest(_ b: Data) -> String {
        SHA256.hash(data: b).map { String(format: "%02x", $0) }.joined()
    }
    static func paragraph(_ n: Int, _ i: Int) -> String {
        let marker = n == targetBook && i == hitRow ? "雾灯 "+hit :
            (n == targetBook && i == tailRow ? "雾尾 "+tail : "波光")
        return "航行手记第\(n)册第\(i)段。\(marker)。渡船绕过岛屿，海鸟在码头边低飞。The tide turns near the northern pier."
    }
    static func corpus(_ root: URL, create: Bool) throws -> Corpus {
        var s: [String: CollectionPassages.Source] = [:]
        var t: [String: Data] = [:]
        var target: CollectionPassages.Source?
        if create { try require(tryEmpty(root), "fresh seed folder") }
        for n in 0..<booksCount {
            let text = (0..<rowsPerBook).map { paragraph(n, $0) }.joined(separator: "\n")
            let b = Data(text.utf8)
            let id = digest(b)
            let url = root.appendingPathComponent(id+".txt",isDirectory:false)
            let source = CollectionPassages.Source(digest:id,file:url)
            try require(s[source.key] == nil && t[source.key] == nil, "distinct corpus digests")
            if create { try b.write(to:url,options:.withoutOverwriting) }
            s[source.key] = source; t[source.key] = b
            if n == targetBook { target = source }
        }
        guard let target else { throw PassageIndex.Failure.invalidInput }
        let bytes = t.values.reduce(0) { $0+$1.count }
        try require(s.count == booksCount && bytes == 2757745, "exact synthetic corpus")
        return Corpus(sources:s,texts:t,target:target,bytes:bytes)
    }
    static func tryEmpty(_ root: URL) -> Bool {
        (try? FileManager.default.contentsOfDirectory(atPath:root.path).isEmpty) == true
    }
    static func verifyOriginals(_ c: Corpus, root: URL) throws {
        let expected = Set(c.sources.values.map { $0.file.lastPathComponent })
        let children = try FileManager.default.contentsOfDirectory(atPath:root.path)
        try require(Set(children) == expected.union(["PassageCache"]), "exact scratch corpus inventory")
        for (key, source) in c.sources {
            let info = try source.file.resourceValues(forKeys:[.isRegularFileKey,.isSymbolicLinkKey])
            let b = try Data(contentsOf:source.file)
            try require(info.isRegularFile == true && info.isSymbolicLink != true &&
                        b == c.texts[key] && digest(b) == source.digest, "original source unchanged")
        }
    }
    static func parseCounts(_ c: Corpus) -> (Int, Int, Int) {
        let target = ImportedBook.count(c.target.file)
        let total = c.sources.values.reduce(0) { $0 + ImportedBook.count($1.file) }
        return (total,target,total-target)
    }
    static func withDB<T>(_ root: URL, write: Bool = false, _ body: (OpaquePointer) throws -> T) throws -> T {
        let db = CollectionPassages.database(root)
        let info = try db.resourceValues(forKeys:[.isRegularFileKey,.isSymbolicLinkKey])
        try require(info.isRegularFile == true && info.isSymbolicLink != true, "actual scratch db")
        var handle: OpaquePointer?
        guard sqlite3_open_v2(db.path,&handle,write ? SQLITE_OPEN_READWRITE : SQLITE_OPEN_READONLY,nil) == SQLITE_OK, let handle else {
            sqlite3_close(handle);throw PassageIndex.Failure.invalidInput
        }
        defer { sqlite3_close(handle) }
        return try body(handle)
    }
    static func bind(_ stmt: OpaquePointer, _ value: String) throws {
        try require(sqlite3_bind_text(stmt,1,value,-1,unsafeBitCast(-1,to:sqlite3_destructor_type.self)) == SQLITE_OK, "SQL bind")
    }
    static func integer(_ db: OpaquePointer,_ sql: String,_ value: String? = nil) throws -> Int {
        var raw: OpaquePointer?
        guard sqlite3_prepare_v2(db,sql,-1,&raw,nil) == SQLITE_OK, let stmt=raw else { throw PassageIndex.Failure.invalidInput }
        defer { sqlite3_finalize(stmt) }
        if let value { try bind(stmt,value) }
        try require(sqlite3_step(stmt) == SQLITE_ROW && sqlite3_column_type(stmt,0) == SQLITE_INTEGER, "SQL scalar row")
        let result = sqlite3_column_int64(stmt,0)
        try require(sqlite3_step(stmt) == SQLITE_DONE, "one SQL scalar")
        guard let value=Int(exactly:result), value>=0 else { throw PassageIndex.Failure.invalidInput }
        return value
    }
    static func facts(_ root: URL,_ c: Corpus) throws -> Facts {
        try withDB(root) { db in
            let has = try integer(db,"SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name='passage_counts'")
            try require(has == 0 || has == 1,"unique witness table")
            if has == 1 {
                let invalid = try integer(db,"SELECT COUNT(*) FROM passage_counts WHERE rows<>128 OR rev<>('import-1:' || substr(book,7))")
                try require(invalid == 0, "exact persisted witness count/revision")
            }
            return try Facts(rows:integer(db,"SELECT COUNT(*) FROM passages"),
                books:integer(db,"SELECT COUNT(DISTINCT book) FROM passages"),
                targetRows:integer(db,"SELECT COUNT(*) FROM passages WHERE book=?",c.target.key),
                countTable:has==1,witnesses:has==1 ? integer(db,"SELECT COUNT(*) FROM passage_counts") : 0,
                witnessRows:has==1 ? integer(db,"SELECT coalesce(SUM(rows),0) FROM passage_counts") : 0)
        }
    }
    static func expect(_ facts: Facts, witness: Bool, damaged: Bool) throws {
        try require(facts.rows == totalRows-(damaged ? 1:0) && facts.books == booksCount &&
                    facts.targetRows == rowsPerBook-(damaged ? 1:0) && facts.countTable == witness &&
                    facts.witnesses == (witness ? booksCount:0) &&
                    facts.witnessRows == (witness ? totalRows:0), "exact row/witness inventory")
    }
    static func verifySnapshots(_ root: URL,_ c: Corpus, damaged: Bool) throws {
        let snapshots = try PassageIndex(file:CollectionPassages.database(root)).snapshots()
        try require(Set(snapshots.keys) == Set(c.sources.keys), "exact actual snapshot keys")
        for (key,source) in c.sources {
            guard let row = snapshots[key] else { throw PassageIndex.Failure.invalidInput }
            let expected = rowsPerBook - (damaged && key == c.target.key ? 1 : 0)
            try require(row.revision == source.revision && row.contiguous && row.rows == expected, "actual revision/contiguity/row count")
        }
    }
    static func damage(_ root: URL,_ c: Corpus) throws {
        try withDB(root,write:true) { db in
            var raw: OpaquePointer?
            guard sqlite3_prepare_v2(db,"DELETE FROM passages WHERE book=? AND pos=127",-1,&raw,nil) == SQLITE_OK, let stmt=raw else { throw PassageIndex.Failure.invalidInput }
            defer { sqlite3_finalize(stmt) }
            try bind(stmt,c.target.key)
            try require(sqlite3_step(stmt) == SQLITE_DONE && sqlite3_changes(db)==1,"exact one trailing row removed")
            // External-content FTS triggers remain intact; prove rank1
            // consistency outside every measured interval.
            try require(sqlite3_exec(db,"INSERT INTO terms(terms,rank) VALUES('integrity-check',1)",nil,nil,nil)==SQLITE_OK,"consistent ordinary deletion")
        }
    }
    static func verifyHit(_ found: ([CollectionPassages.Match],Int), _ c: Corpus, word: String, row: Int, present: Bool = true) throws {
        try require(found.1 == 0 && found.0.count == (present ? 1:0),"actual exact query hit/unavailable")
        if present {
            let h=found.0[0]
            let expected=paragraph(targetBook,row)
            let range=(expected as NSString).range(of:word,options:.literal)
            try require(h.hit.book==c.target.key && h.hit.revision==c.target.revision &&
                        h.hit.paragraph==row && h.hit.selection==range && h.text==expected && h.phrase==word,"actual exact hit/UTF16 selection")
        }
    }
    static func elapsed<T>(_ work: () async throws -> T) async throws -> (T,UInt64) {
        let start=DispatchTime.now().uptimeNanoseconds
        let value=try await work()
        let end=DispatchTime.now().uptimeNanoseconds
        try require(end>start,"positive monotonic duration")
        return (value,end-start)
    }
    static func main() async throws {
        let args=CommandLine.arguments
        try require(args.count==4,"phase variant private scratch root")
        let phase=args[1], variant=args[2], root=URL(fileURLWithPath:args[3],isDirectory:true).standardizedFileURL
        let candidate=variant=="candidate"
        try require(candidate || variant=="baseline","exact variant")
        try require(["seed","legacy","healthy","damage","damaged"].contains(phase),"exact phase")
        let rootInfo=try root.resourceValues(forKeys:[.isDirectoryKey,.isSymbolicLinkKey])
        try require(rootInfo.isDirectory==true && rootInfo.isSymbolicLink != true,"private scratch folder")
        let c=try corpus(root,create:phase=="seed")
        var times:[String:UInt64]=[:]
        var repaired=true,tailHits=1,unavailable=0
        let worker=CollectionPassages()
        if phase=="seed" {
            try require(!candidate,"seed only with exact baseline")
            let errors=try await worker.reconcile(root:root,books:c.sources)
            try require(errors==0,"baseline seed")
            let counts=parseCounts(c)
            try require(counts.0==booksCount && counts.1==1 && counts.2==booksCount-1,"baseline one parser open per seeded book")
            let resultTail=try await worker.search(tail,root:root,sources:c.sources)
            try verifyHit(resultTail,c,word:tail,row:tailRow)
            tailHits=resultTail.0.count;unavailable=resultTail.1
            let resultHit=try await worker.search(hit,root:root,sources:c.sources)
            try verifyHit(resultHit,c,word:hit,row:hitRow)
            let absent=try await worker.search(miss,root:root,sources:c.sources)
            try require(absent.0.isEmpty && absent.1==0,"seed genuine miss")
            let after=parseCounts(c)
            try require(after.0==counts.0 && after.1==counts.1 && after.2==counts.2,"seed queries do not reparse")
        } else if phase=="damage" {
            try expect(facts(root,c),witness:candidate,damaged:false)
            try damage(root,c)
            try require(parseCounts(c).0==0,"damage preparation never parses")
        } else {
            try expect(facts(root,c),witness:(candidate && phase != "legacy"),damaged:phase=="damaged")
            let result=try await elapsed { try await worker.reconcile(root:root,books:c.sources) }
            try require(result.0==0,"actual reconciliation failures")
            times["reconcile"]=result.1
            let counts=parseCounts(c)
            let wanted=phase=="legacy" && candidate ? booksCount : (phase=="damaged" && candidate ? 1:0)
            let target = wanted > 0 ? 1 : 0
            try require(counts.0==wanted && counts.1==target && counts.2==wanted-target,"actual selective parser counts")
            if phase=="healthy" {
                let hot=try await elapsed { try await worker.reconcile(root:root,books:c.sources) }
                try require(hot.0==0 && parseCounts(c).0==0,"verified hot reconcile")
                times["hotReconcile"]=hot.1
                let found=try await elapsed { try await worker.search(hit,root:root,sources:c.sources) }
                try verifyHit(found.0,c,word:hit,row:hitRow)
                times["hotHit"]=found.1
                let absent=try await elapsed { try await worker.search(miss,root:root,sources:c.sources) }
                try require(absent.0.0.isEmpty && absent.0.1==0,"verified hot genuine miss")
                times["hotLongMiss"]=absent.1
            }
            repaired=phase != "damaged" || candidate
            let resultTail=try await worker.search(tail,root:root,sources:c.sources)
            try verifyHit(resultTail,c,word:tail,row:tailRow,present:repaired)
            tailHits=resultTail.0.count;unavailable=resultTail.1
            let resultHit=try await worker.search(hit,root:root,sources:c.sources)
            try verifyHit(resultHit,c,word:hit,row:hitRow)
            try require(parseCounts(c).0==wanted,"search did not reparse original")
        }
        let final=try facts(root,c)
        let damaged=phase=="damage" || (phase=="damaged" && !candidate)
        try expect(final,witness:candidate,damaged:damaged)
        if phase != "damage" { try verifySnapshots(root,c,damaged:damaged) }
        try verifyOriginals(c,root:root)
        let counts=parseCounts(c)
        if phase=="damage" { repaired=false;tailHits = -1;unavailable = -1 }
        let report=Report(version:"F03-HOST-COLD-COUNT-BENCH-1",pid:ProcessInfo.processInfo.processIdentifier,
            variant:variant,phase:phase,books:booksCount,originalRows:totalRows,bytes:c.bytes,
            parses:counts.0,targetParses:counts.1,otherParses:counts.2,facts:final,repaired:repaired,
            tailHits:tailHits,unavailable:unavailable,nanos:times)
        let encoder=JSONEncoder();encoder.outputFormatting=[.sortedKeys]
        print(String(decoding:try encoder.encode(report),as:UTF8.self))
    }
}
