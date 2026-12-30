// Synthetic, app-free cold process evidence; stock save/load APIs unchanged.
import Foundation
import CoreFoundation
import Glibc

@main
struct EPUB8ColdSourceChecks {
    private static let digest = "c8e00691ca849c5759e54bf655669bc09cb69057ec2c67406fe90967ab64199a"
    private static let expectedSentence = "第08段潮汐回声：晨光照着石桥和木船，记录员沿着旧码头逐一核对标牌。"
    private static let target = 7
    private static let count = 16
    private static let suite = "duo.epub8.synthetic.cold"
    private struct Witness: Codable {
        var writerPID: Int32
        var stageID: UUID
        var key: String
        var revision: String
        var index: Int
        var ordinal: Int
        var location: PassageLocation
    }
    enum Failure: Error { case refused }
    static func exactInt(_ value: Any?) -> Int? {
        guard let n = value as? NSNumber, CFGetTypeID(n) != CFBooleanGetTypeID(),
              ["c","s","i","l","q","C","S","I","L","Q"].contains(String(cString:n.objCType)),
              let v = Int(exactly:n.int64Value) else { return nil }
        return v
    }
    private static func firstSentence(_ row:String) -> String? {
        guard let end = row.firstIndex(of:"。") else { return nil }
        return String(row[...end])
    }
    private static func evidence(witness:Witness, source:CollectionPassages.Source, row:String,
                                 rawRecord:ReadingRecord?, rawParagraph:Any?) -> Bool {
        guard source.digest == digest, witness.key == source.key, witness.revision == source.revision,
              witness.index == target, witness.ordinal == 0,
              let record = rawRecord, record.paragraphCount == count, record.page == target,
              record.seen == [target], exactInt(rawParagraph) == target,
              firstSentence(row)?.utf8.elementsEqual(expectedSentence.utf8) == true,
              let first = row.range(of:expectedSentence, options:.literal),
              row.range(of:expectedSentence, options:[.literal,.backwards]) == first,
              first.lowerBound == row.startIndex,
              witness.location.edition == source.key,
              witness.location.chapter == "fixture-paragraph-7",
              witness.location.revision == source.revision,
              witness.location.offset == 0,
              witness.location.quote.utf8.elementsEqual(expectedSentence.utf8),
              let range = witness.location.resolve(edition:source.key,chapter:"fixture-paragraph-7",
                                                   revision:source.revision,text:row),
              range == NSRange(location:0,length:expectedSentence.utf16.count),
              let exact = Range(range,in:row), row[exact].utf8.elementsEqual(expectedSentence.utf8)
        else { return false }
        return true
    }
    static func checkedRoot(_ path:URL) -> Bool {
        var s=stat()
        return path.path.withCString { lstat($0,&s) } == 0 &&
            s.st_mode & mode_t(S_IFMT) == mode_t(S_IFDIR) &&
            s.st_mode & mode_t(0o777) == 0o700 && s.st_uid == getuid()
    }
    static func mkdirPrivate(_ dir:URL) throws {
        guard dir.path.withCString({ mkdir($0,0o700) }) == 0, checkedRoot(dir) else { throw Failure.refused }
    }
    static func sameBook(_ data:Data, _ expected:[String], named:URL) throws -> ImportedBook {
        let book = try ImportedBook.openSnapshot(data,named:named)
        guard book.paragraphs.map({Array($0.utf8)})==expected.map({Array($0.utf8)}),
              book.paragraphs.count==count, book.publicationTitle=="潮汐回声",
              book.creator=="合成校验", book.language=="zh-CN",
              firstSentence(book.paragraphs[target])?.utf8.elementsEqual(expectedSentence.utf8)==true
        else { throw Failure.refused }
        return book
    }
    @MainActor static func main() throws {
        let args=CommandLine.arguments
        precondition(args.count==5 && (args[1]=="write" || args[1]=="read"))
        let donor=URL(fileURLWithPath:args[2]), rows=URL(fileURLWithPath:args[3])
        let root=URL(fileURLWithPath:args[4],isDirectory:true)
        guard checkedRoot(root), let store=UserDefaults(suiteName:suite) else { throw Failure.refused }
        let original=try Data(contentsOf:donor)
        let expected=try JSONDecoder().decode([String].self,from:Data(contentsOf:rows))
        guard original.count==5481, expected.count==count,
              firstSentence(expected[target])?.utf8.elementsEqual(expectedSentence.utf8)==true
        else { throw Failure.refused }
        let src=root.appendingPathComponent("copy",isDirectory:true)
        let stageRoot=root.appendingPathComponent("staging",isDirectory:true)
        let pending=stageRoot.appendingPathComponent("AdmissionPending",isDirectory:true)
        let selected=src.appendingPathComponent("original.epub")
        let named=root.appendingPathComponent("absent-name.epub")
        let witnessFile=root.appendingPathComponent("witness.json")
        let identity=CollectionPassages.Source(digest:digest,file:named)
        let indexKey=identity.key+".paragraph"
        guard !FileManager.default.fileExists(atPath:named.path) else { throw Failure.refused }
        if args[1]=="write" {
            guard store.object(forKey:identity.key)==nil,store.object(forKey:indexKey)==nil else { throw Failure.refused }
            try mkdirPrivate(src);try mkdirPrivate(stageRoot)
            try original.write(to:selected)
            guard selected.path.withCString({chmod($0,0o600)})==0 else { throw Failure.refused }
            let captured=try StrictCopiedSourceRead.capture(selected,format:.epub,trustedRoot:src)
            guard captured==original else { throw Failure.refused }
            let fd=stageRoot.path.withCString { open($0,O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC) }
            guard fd>=0 else { throw Failure.refused }
            defer { _=close(fd) }
            let pendingStore=try PendingFixtureStore(ownedSyntheticParent:fd)
            let id=UUID()
            let ticket=try pendingStore.stage(request:id,format:.epub,bytes:captured)
            guard pendingStore.retainedObservation(ticket) else { throw Failure.refused }
            let book=try sameBook(captured,expected,named:named)
            // Exact stock PersonalShelf.keep sequence, with isolated suite
            // instead of standard and no SwiftUI/reading position claim.
            var record=ReadingRecord()
            record.paragraphCount=book.paragraphs.count;record.page=target
            if record.seen.isEmpty {
                record.visit(ReadingWindow(count:book.paragraphs.count,spread:false,anchor:target))
            }
            store.set(target,forKey:indexKey)
            record.save(key:identity.key,store:store)
            guard let data=store.data(forKey:identity.key),
                  try JSONDecoder().decode(ReadingRecord.self,from:data)==record,
                  exactInt(store.object(forKey:indexKey))==target,
                  pendingStore.retainedObservation(ticket) else { throw Failure.refused }
            guard let mark=PassageLocation(edition:identity.key,chapter:"fixture-paragraph-7",
                                           revision:identity.revision,text:book.paragraphs[target],
                                           selection:NSRange(location:0,length:expectedSentence.utf16.count))
            else { throw Failure.refused }
            let witness=Witness(writerPID:getpid(),stageID:id,key:identity.key,revision:identity.revision,
                                index:target,ordinal:0,location:mark)
            guard evidence(witness:witness,source:identity,row:book.paragraphs[target],rawRecord:record,
                           rawParagraph:store.object(forKey:indexKey)) else { throw Failure.refused }
            try JSONEncoder().encode(witness).write(to:witnessFile,options:.withoutOverwriting)
            // Deliberately no forced synchronize, retry, or sleep.
            print("D04 EPUB8 STOCK DEFAULTS WRITE SOURCE OK")
        } else {
            guard checkedRoot(src),checkedRoot(stageRoot),checkedRoot(pending) else { throw Failure.refused }
            let witness=try JSONDecoder().decode(Witness.self,from:Data(contentsOf:witnessFile))
            guard witness.writerPID != getpid() else { throw Failure.refused }
            let staged=pending.appendingPathComponent(witness.stageID.uuidString.lowercased()+".epub")
            // New process has no live pending-store ownership. Only independent
            // descriptor read of synthetic retained bytes against exact donor.
            let captured=try StrictCopiedSourceRead.capture(staged,format:.epub,trustedRoot:pending)
            let stillSource=try StrictCopiedSourceRead.capture(selected,format:.epub,trustedRoot:src)
            guard captured==original && stillSource==original else { throw Failure.refused }
            let book=try sameBook(captured,expected,named:named)
            print("D04 EPUB8 COLD SOURCE REPARSER OK DISTINCT_PID")
            guard let data=store.data(forKey:identity.key),let value=store.object(forKey:indexKey) else {
                print("D04 EPUB8 COLD STOCK DEFAULTS MISSING")
                fflush(stdout)
                exit(3)
            }
            let record=try JSONDecoder().decode(ReadingRecord.self,from:data)
            let loaded=ReadingRecord.load(key:identity.key,count:book.paragraphs.count,store:store)
            let row=book.paragraphs[target]
            guard loaded==record,evidence(witness:witness,source:identity,row:row,rawRecord:record,rawParagraph:value)
            else { throw Failure.refused }
            var negatives=0
            func deny(_ w:Witness,_ s:CollectionPassages.Source,_ text:String,
                      _ rec:ReadingRecord?,_ raw:Any?) {
                precondition(!evidence(witness:w,source:s,row:text,rawRecord:rec,rawParagraph:raw))
                negatives+=1
            }
            var wrong=witness;wrong.key="owned."+String(repeating:"0",count:64);deny(wrong,identity,row,record,value)
            wrong=witness;wrong.revision="import-0:"+digest;deny(wrong,identity,row,record,value)
            wrong=witness;wrong.index=8;deny(wrong,identity,row,record,value)
            wrong=witness;wrong.ordinal=1;deny(wrong,identity,row,record,value)
            deny(witness,identity,row+row,record,value)
            var stale=record;stale.page=99;deny(witness,identity,row,stale,value)
            deny(witness,identity,row,record,NSNumber(value:true))
            deny(witness,identity,row,record,NSNumber(value:8))
            deny(witness,identity,row,nil,value)
            let foreign=CollectionPassages.Source(digest:String(repeating:"0",count:64),file:named)
            deny(witness,foreign,row,record,value)
            let final=try StrictCopiedSourceRead.capture(staged,format:.epub,trustedRoot:pending)
            precondition(negatives==10 && final==original)
            print("D04 EPUB8 COLD STOCK DEFAULTS SOURCE OK negative_cases=10")
        }
    }
}
