import Foundation
import CryptoKit
import SQLite3

// New, independent actual worker/index regression. Synthetic TXT only.
// Uses no real catalogue, app, format parser, device, or timing result.
@main
enum AdmittedHitCapCheck {
    static func writeDerived(_ db: URL, _ sql: String) throws {
        var handle: OpaquePointer?
        guard sqlite3_open_v2(db.path, &handle, SQLITE_OPEN_READWRITE,nil) == SQLITE_OK, let handle else {
            sqlite3_close(handle); throw PassageIndex.Failure.invalidInput
        }
        defer { sqlite3_close(handle) }
        guard sqlite3_exec(handle,sql,nil,nil,nil) == SQLITE_OK else { throw PassageIndex.Failure.invalidInput }
    }

    static func main() async throws {
        let root = FileManager.default.temporaryDirectory.appendingPathComponent("AdmittedCap-"+UUID().uuidString,isDirectory:true)
        try FileManager.default.createDirectory(at: root, withIntermediateDirectories: false)
        defer { try? FileManager.default.removeItem(at: root) }
        var lines: [String: [String]] = [:]
        var originals: [String: Data] = [:]
        var marker: [String: String] = [:]
        var sources: [CollectionPassages.Source] = []
        for seed in 1...3 {
            let unique = "OnlyBookMarker\(seed)Unique"
            let paragraphs = (0..<103).map { "📗 OrbitLantern 星图 \(unique) paragraph \($0)" }
            let bytes = Data(paragraphs.joined(separator: "\n").utf8)
            let digest = SHA256.hash(data: bytes).map { String(format: "%02x",$0) }.joined()
            let file = root.appendingPathComponent(digest+".txt")
            try bytes.write(to: file)
            let source = CollectionPassages.Source(digest:digest,file:file)
            sources.append(source)
            lines[source.key] = paragraphs
            originals[source.key] = bytes
            marker[source.key] = unique
        }
        sources.sort { $0.key < $1.key }
        precondition(sources.count==3 && sources[0].key < sources[1].key && sources[1].key < sources[2].key)
        let a=sources[0], b=sources[1], c=sources[2]
        let all=Dictionary(uniqueKeysWithValues:sources.map { ($0.key,$0) })
        let healthy=[b.key:b,c.key:c]
        let worker=CollectionPassages()
        let initial=try await worker.reconcile(root:root,books:healthy)
        precondition(initial==0)
        precondition(ImportedBook.snapshotCount(a.file)==0 && ImportedBook.snapshotCount(b.file)==1 && ImportedBook.snapshotCount(c.file)==1)
        let dbURL=CollectionPassages.database(root)
        let db=try PassageIndex(file:dbURL)

        // Restore a complete earlier cache using actual index replace;
        // the tested actor has no process-local witness for a.
        let aParagraphs=try ImportedBook.openSnapshot(originals[a.key]!,named:a.file).paragraphs
        precondition(aParagraphs==lines[a.key]!)
        try db.replace(book:a.key,revision:a.revision,paragraphs:aParagraphs)
        let snapshot=try db.snapshots()
        precondition(Set(snapshot.keys)==Set(all.keys))
        for source in sources {
            precondition(snapshot[source.key]?.complete==true && snapshot[source.key]?.rows==103 &&
                         snapshot[source.key]?.revision==source.revision)
        }

        func check(_ phrase:String, uses:[String:CollectionPassages.Source], expected:CollectionPassages.Source, unavailable:Int) async throws -> CollectionPassages.Match {
            let result=try await worker.search(phrase,root:root,sources:uses)
            precondition(result.1==unavailable && result.0.count==100)
            for (i,match) in result.0.enumerated() {
                let body=lines[expected.key]![i]
                precondition(match.hit.book==expected.key && match.hit.revision==expected.revision && match.hit.paragraph==i)
                precondition(match.text==body && match.phrase==phrase)
                let exact=(body as NSString).range(of:phrase,options:.literal)
                precondition(match.hit.selection==exact && exact.location>body.prefix(2).count)
                precondition((body as NSString).substring(with:match.hit.selection)==phrase)
            }
            return result.0[50]
        }

        for phrase in ["OrbitLantern","星图"] {
            let unrestricted=try db.find(phrase)
            precondition(unrestricted.count==100 && unrestricted.enumerated().allSatisfy { $0.element.book==a.key && $0.element.paragraph==$0.offset })
            let empty=try db.find(phrase,books:[])
            precondition(empty.isEmpty)
            let bMatch=try await check(phrase,uses:all,expected:b,unavailable:1)
            // b and a remain physically cached, but only c is admitted.
            let cMatch=try await check(phrase,uses:[c.key:c],expected:c,unavailable:0)
            let limited=try db.find(phrase,limit:2,books:[c.key])
            precondition(limited.count==2 && limited.enumerated().allSatisfy { $0.element.book==c.key && $0.element.paragraph==$0.offset })
            for (source, match) in [(b,bMatch),(c,cMatch)] {
                let context=try await worker.original(match,source:source)
                let expected=Dictionary(uniqueKeysWithValues:(48...52).map { ($0,lines[source.key]![$0]) })
                precondition(context==expected)
            }
        }

        // A positive raw match exists exclusively outside the verified scope.
        // Healthy rank=1 accepts zero admitted hits with the correct warning.
        let excluded=marker[a.key]!
        let raw=try db.find(excluded)
        precondition(raw.count==100 && raw.allSatisfy { $0.book==a.key })
        let filtered=try await worker.search(excluded,root:root,sources:all)
        precondition(filtered.0.isEmpty && filtered.1==1)

        // Deliberately corrupt only FTS terms for a separate admitted book row,
        // leaving the positive raw excluded hits and ordinary row counts intact.
        try writeDerived(dbURL,"INSERT INTO terms(terms,rowid,body) SELECT 'delete',rowid,body FROM passages WHERE book='\(b.key)' AND pos=2")
        let corruptSnapshot=try db.snapshots()
        precondition(corruptSnapshot[b.key]?.complete==true)
        let stillRaw=try db.find(excluded)
        precondition(stillRaw.count==100 && stillRaw.allSatisfy { $0.book==a.key })
        var detected=false
        do {
            _=try await worker.search(excluded,root:root,sources:all)
        } catch PassageIndex.Failure.termsMismatch {
            detected=true
        }
        precondition(detected)
        try db.repairTermsOnRetry()
        let repaired=try await worker.search(excluded,root:root,sources:all)
        precondition(repaired.0.isEmpty && repaired.1==1)
        let absent=try await worker.search("DefinitelyAbsentMarker",root:root,sources:all)
        precondition(absent.0.isEmpty && absent.1==1)
        _=try await check("OrbitLantern",uses:all,expected:b,unavailable:1)

        let after=try db.snapshots()
        precondition(Set(after.keys)==Set(snapshot.keys))
        for source in sources {
            let bytes=try Data(contentsOf:source.file)
            precondition(bytes==originals[source.key]!)
            precondition(after[source.key]?.complete==true && after[source.key]?.rows==103 &&
                         after[source.key]?.revision==source.revision)
            // F02 both reconcile and original consume the exact supplied Data;
            // no legacy path read/parser is used by the worker.
            let copies=ImportedBook.snapshotInputs(source.file)
            precondition(copies.count==(source.key==a.key ? 1 : 3) && copies.allSatisfy { $0==bytes })
            precondition(ImportedBook.snapshotAttemptCount(source.file)==copies.count)
            precondition(ImportedBook.count(source.file)==0)
        }
        print("F02_F03_ADMITTED_CAP_RANK1_SAME_BYTES_OK")
    }
}
