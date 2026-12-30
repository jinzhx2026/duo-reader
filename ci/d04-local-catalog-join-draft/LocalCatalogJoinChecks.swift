// Cooperating synthetic private catalog read/compare/publish only. No App or external CAS.
import Foundation
import Glibc
@main struct LocalCatalogJoinChecks {
    enum Fault:Error {case refused}
    enum Format:String {case csv,tsv,json,html}
    enum Result:Equatable {case committed,stale,duplicate,conflict,orphan}
    struct Snapshot:Codable {let generation:Int;let index:CollectionIndex}
    struct Stage {
        let request:UUID;let format:Format;let id:String;let bytes:Data;let ticket:PendingFixtureStore.Ticket
    }
    static func encode(_ snapshot:Snapshot)throws -> Data {
        let e=JSONEncoder();e.outputFormatting=[.sortedKeys];return try e.encode(snapshot)
    }
    static func decode(_ image:IsolatedRecordFile.Image)throws -> Snapshot {
        try JSONDecoder().decode(Snapshot.self,from:image.raw)
    }
    static func volume(_ id:String,_ f:Format)->OwnedVolume {
        OwnedVolume(id:id,title:"Synthetic",author:"作者未标注",file:id+"."+f.rawValue,source:nil,hints:"Synthetic",group:"inbox",manual:false)
    }
    static func stamp(_ path:String)throws -> String {
        var s=stat()
        guard path.withCString({lstat($0,&s)})==0,
              s.st_mode & mode_t(Glibc.S_IFMT)==mode_t(Glibc.S_IFREG),
              s.st_mode & mode_t(0o777)==0o600,s.st_uid==getuid(),s.st_nlink==1
        else {throw Fault.refused}
        return String(UInt64(s.st_dev))+":"+String(UInt64(s.st_ino))
    }
    static func sourceValid(_ s:Stage)throws -> Bool {
        let text:String
        switch s.format {
        case .csv,.tsv:
            guard case .source(let v)=try LocalDelimitedPreview.prepare(s.bytes,format:s.format == .csv ? .csv:.tsv) else{return false};text=v
        case .html:
            guard case .source(let v)=try LocalHTMLPreview.prepare(s.bytes) else{return false};text=v
        case .json:
            guard case .source(let v)=try LocalJSONPreview.prepare(s.bytes) else{return false};text=v
        }
        return text.utf8.elementsEqual(s.bytes)
    }
    @MainActor static func main()throws {
        let args=CommandLine.arguments
        guard args.count>=4 else {throw Fault.refused}
        let mode=args[1],dir=args[2],inputs=URL(fileURLWithPath:args[3],isDirectory:true)
        let root=URL(fileURLWithPath:dir,isDirectory:true)
        let catalog=try IsolatedRecordFile(path:dir)
        let hashes=try JSONDecoder().decode([String:String].self,from:Data(contentsOf:inputs.appendingPathComponent("hashes.json")))
        let donorNames=["good.csv","good.json","good.html"]
        var donors=[String:Data]()
        for n in donorNames {guard let id=hashes[n],id.count==64 else{throw Fault.refused};donors[n]=try Data(contentsOf:inputs.appendingPathComponent(n))}
        guard let aID=hashes["good.csv"],let bID=hashes["good.json"],let cID=hashes["good.html"],
              Set([aID,bID,cID]).count==3,
              let aBytes=donors["good.csv"],let bBytes=donors["good.json"],let cBytes=donors["good.html"] else {throw Fault.refused}
        let aDir=root.appendingPathComponent("origin-a").path
        let bDir=root.appendingPathComponent("origin-b").path
        let cDir=root.appendingPathComponent("origin-c").path
        let pid=ProcessInfo.processInfo.processIdentifier
        func currentStamps()throws -> [String] {
            try [stamp(root.appendingPathComponent("record.json").path),
                 stamp(aDir+"/source.original"),stamp(bDir+"/source.original"),stamp(cDir+"/source.original")]
        }
        if mode=="reader" {
            guard args.count==9,let writer=Int32(args[4]),writer>0,writer != pid else {throw Fault.refused}
            let snapshot=try decode(catalog.readCurrent())
            let a=try IsolatedNoReplaceFile(path:aDir,member:.original)
            let b=try IsolatedNoReplaceFile(path:bDir,member:.original)
            let c=try IsolatedNoReplaceFile(path:cDir,member:.original)
            guard snapshot.generation==9,
                  snapshot.index.volumes==[volume(bID,.json),volume(aID,.csv)],snapshot.index.bin.isEmpty,
                  !snapshot.index.volumes.contains(where:{$0.id==cID}),
                  try a.readCurrent().raw==aBytes,try b.readCurrent().raw==bBytes,try c.readCurrent().raw==cBytes,
                  try currentStamps()==Array(args[5..<9]) else {throw Fault.refused}
            // Fresh observer only: no capture-owner adoption, no stage release.
            print("D04_LOCAL_CATALOG_READER_OK pid=\(pid) generation=9 originals=2 orphan=1")
            return
        }
        guard mode=="writer",args.count==4,try FileManager.default.contentsOfDirectory(atPath:dir).isEmpty else {throw Fault.refused}
        let src=root.appendingPathComponent("copy",isDirectory:true)
        let pendingRoot=root.appendingPathComponent("pending-root",isDirectory:true)
        let identityDir=root.appendingPathComponent("identity-check").path
        for d in [src.path,pendingRoot.path,aDir,bDir,cDir,identityDir] {
            guard d.withCString({mkdir($0,0o700)})==0 else {throw Fault.refused}
        }
        let fd=pendingRoot.path.withCString{open($0,O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC)}
        guard fd>=0 else {throw Fault.refused};defer {_=close(fd)}
        let store=try PendingFixtureStore(ownedSyntheticParent:fd)
        var stages=[Stage]()
        var sourceCopies=[URL:Data]()
        func stage(_ name:String,_ format:Format,_ leaf:String)throws -> Stage {
            guard let raw=donors[name],let digest=hashes[name],
                  let f=StrictCopiedSourceRead.Format(rawValue:format.rawValue),
                  let p=PendingFixtureStore.Format(rawValue:format.rawValue) else {throw Fault.refused}
            let selected=src.appendingPathComponent(leaf+"."+format.rawValue)
            try raw.write(to:selected);guard selected.path.withCString({chmod($0,0o600)})==0 else {throw Fault.refused}
            let bytes=try StrictCopiedSourceRead.capture(selected,format:f,trustedRoot:src)
            guard bytes==raw else {throw Fault.refused}
            let req=UUID(),ticket=try store.stage(request:req,format:p,bytes:bytes)
            guard store.retainedObservation(ticket) else {throw Fault.refused}
            let s=Stage(request:req,format:format,id:digest,bytes:bytes,ticket:ticket)
            stages.append(s);sourceCopies[selected]=raw;return s
        }
        let initial=try catalog.seedFixture(encode(Snapshot(generation:7,index:CollectionIndex())))
        let a=try stage("good.csv",.csv,"a"),b=try stage("good.json",.json,"b")
        let c=try stage("good.html",.html,"c"),duplicate=try stage("good.csv",.csv,"duplicate"),cross=try stage("good.csv",.tsv,"cross")
        let oa=try IsolatedNoReplaceFile(path:aDir,member:.original)
        let ob=try IsolatedNoReplaceFile(path:bDir,member:.original)
        let oc=try IsolatedNoReplaceFile(path:cDir,member:.original)
        var count=0
        func check(_ ok:Bool)throws {guard ok else {throw Fault.refused};count+=1}
        func commit(_ s:Stage,_ target:IsolatedNoReplaceFile,expected:IsolatedRecordFile.Image,
                    generation:Int,stopAfterOriginal:Bool=false)throws -> Result {
            guard try catalog.readCurrent()==expected else{return .stale}
            let old=try decode(expected)
            guard old.generation==generation else{return .stale}
            guard store.retainedObservation(s.ticket) else{throw Fault.refused}
            let live=old.index.volumes.filter{$0.id==s.id}
            guard !old.index.bin.contains(where:{$0.id==s.id}) else{throw Fault.refused}
            if !live.isEmpty {
                return live.count==1 && live[0].file==s.id+"."+s.format.rawValue ? .duplicate:.conflict
            }
            guard try sourceValid(s),store.retainedObservation(s.ticket),
                  try catalog.readCurrent()==expected else{throw Fault.refused}
            let source=try target.publishNoReplace(s.bytes)
            guard source.raw==s.bytes,try target.readCurrent()==source else{throw Fault.refused}
            if stopAfterOriginal {return .orphan}
            guard store.retainedObservation(s.ticket),try catalog.readCurrent()==expected else{return .orphan}
            var proposed=old.index;proposed.volumes.insert(volume(s.id,s.format),at:0)
            let replacement=try encode(Snapshot(generation:generation+1,index:proposed))
            // Actual cooperating raw+inode comparison inside helper immediately before rename,
            // no external-writer CAS or acknowledged power-loss guarantee.
            let ack=try catalog.publish(expected:expected,replacement:replacement)
            guard ack.raw==replacement,try catalog.readCurrent()==ack,try target.readCurrent()==source,
                  store.retainedObservation(s.ticket) else{throw Fault.refused}
            return .committed
        }
        try check(try commit(a,oa,expected:initial,generation:7) == .committed)
        let afterA=try catalog.readCurrent(),aImage=try oa.readCurrent()
        try check(try decode(afterA).generation==8 && aImage.raw==aBytes)
        try check(try commit(b,ob,expected:initial,generation:7) == .stale)
        try check(try commit(b,ob,expected:afterA,generation:7) == .stale)
        guard case .absent=try ob.presence() else{throw Fault.refused}
        try check(try catalog.readCurrent()==afterA)
        try check(try commit(b,ob,expected:afterA,generation:8) == .committed)
        let afterB=try catalog.readCurrent(),bImage=try ob.readCurrent()
        try check(try decode(afterB).generation==9 && bImage.raw==bBytes && oa.readCurrent()==aImage)
        try check(try commit(duplicate,oa,expected:afterB,generation:9) == .duplicate)
        try check(try commit(cross,oa,expected:afterB,generation:9) == .conflict)
        try check(try catalog.readCurrent()==afterB && oa.readCurrent()==aImage)
        try check(try commit(c,oc,expected:afterB,generation:9,stopAfterOriginal:true) == .orphan)
        try check(try catalog.readCurrent()==afterB && oc.readCurrent().raw==cBytes)
        // Independent actual same-raw replacement with new inode; old expected Image must fail.
        let identity=try IsolatedRecordFile(path:identityDir)
        let old=try identity.seedFixture(Data("same".utf8))
        let path=URL(fileURLWithPath:identityDir).appendingPathComponent("record.json")
        try FileManager.default.moveItem(at:path,to:path.appendingPathExtension("held"))
        try old.raw.write(to:path)
        guard path.path.withCString({chmod($0,0o600)})==0 else{throw Fault.refused}
        let replaced=try identity.readCurrent()
        try check(replaced.raw==old.raw && replaced != old)
        do {_=try identity.publish(expected:old,replacement:Data("new".utf8));throw Fault.refused}
        catch IsolatedRecordFile.Fault.changed {try check(try identity.readCurrent()==replaced)}
        for (path,raw) in sourceCopies {guard try Data(contentsOf:path)==raw else{throw Fault.refused}}
        for s in stages {
            let leaf=pendingRoot.appendingPathComponent("AdmissionPending").appendingPathComponent(s.request.uuidString.lowercased()+"."+s.format.rawValue)
            guard try Data(contentsOf:leaf)==s.bytes,store.retainedObservation(s.ticket) else{throw Fault.refused}
        }
        try check(stages.count==5 && sourceCopies.count==5)
        let final=try decode(catalog.readCurrent())
        try check(final.generation==9 && final.index.volumes==[volume(bID,.json),volume(aID,.csv)] && final.index.bin.isEmpty)
        guard count==16 else{throw Fault.refused}
        let ids=try currentStamps()
        print("D04_LOCAL_CATALOG_WRITER_OK pid=\(pid) record=\(ids[0]) a=\(ids[1]) b=\(ids[2]) orphan=\(ids[3]) checks=16")
    }
}
