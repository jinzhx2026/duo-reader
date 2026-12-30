// Dormant synthetic copied FB2 bytes -> actual strict stage/parser. No App, catalog or renderer.
import Foundation
import Glibc

@main struct StrictCopiedFB2Checks {
    enum Failure: Error { case refused }
    struct Stage {
        let name: String
        let bytes: Data
        let digest: String
        let request: UUID
        let ticket: PendingFixtureStore.Ticket
    }
    struct Anchor {
        let digest: String
        let format: String
        let version: Int
        let row: Int
        let character: Int
    }
    static func compatible(_ anchor: Anchor, digest: String, preview: LocalFB2Preview.View) -> Bool {
        guard anchor.digest == digest, anchor.format == "fb2", anchor.version == 1,
              case .adaptive(let rows) = preview,
              rows.indices.contains(anchor.row), anchor.character >= 0,
              anchor.character < rows[anchor.row].text.count else { return false }
        return true
    }
    @MainActor static func main() throws {
        guard CommandLine.arguments.count == 2 else { throw Failure.refused }
        let inputs = URL(fileURLWithPath: CommandLine.arguments[1], isDirectory: true)
        let hashes = try JSONDecoder().decode([String:String].self,
            from: Data(contentsOf: inputs.appendingPathComponent("hashes.json")))
        let negatives = ["wrong-root.fb2","wrong-ns.fb2","nested-rebind.fb2","link.fb2","image.fb2",
                         "binary.fb2","dtd.fb2","custom-entity.fb2","numeric-entity.fb2","invalid-utf8.fb2",
                         "mixed-section.fb2","extra-metadata-url.fb2","renamed.fb2"]
        let refused = ["oversize.fb2","other.xml","other.data","other.zip"]
        let names = ["nested.fb2","simple.fb2"] + negatives + refused
        guard Set(hashes.keys)==Set(names), Set(hashes.values).count==names.count-3,
              hashes["other.xml"]==hashes["nested.fb2"], hashes["other.zip"]==hashes["nested.fb2"],
              hashes["other.data"]==hashes["simple.fb2"],
              hashes.values.allSatisfy({ $0.count == 64 && $0.utf8.allSatisfy { (48...57).contains($0) || (97...102).contains($0) } })
        else { throw Failure.refused }
        var template = Array((FileManager.default.temporaryDirectory.path+"/strictfb2.XXXXXX").utf8CString)
        guard let dir = template.withUnsafeMutableBufferPointer({ b -> String? in
            guard let base=b.baseAddress, let path=mkdtemp(base) else { return nil }
            return String(cString:path)
        }) else { throw Failure.refused }
        let root=URL(fileURLWithPath:dir,isDirectory:true)
        defer { try? FileManager.default.removeItem(at:root) } // owned synthetic root only
        let source=root.appendingPathComponent("copy",isDirectory:true)
        let pendingRoot=root.appendingPathComponent("pending-root",isDirectory:true)
        for d in [source,pendingRoot] {
            guard d.path.withCString({mkdir($0,0o700)})==0 else {throw Failure.refused}
        }
        var originals=[String:Data]()
        for name in names {
            let bytes=try Data(contentsOf:inputs.appendingPathComponent(name)); originals[name]=bytes
            let dst=source.appendingPathComponent(name);try bytes.write(to:dst)
            guard dst.path.withCString({chmod($0,0o600)})==0 else {throw Failure.refused}
        }
        let fd=pendingRoot.path.withCString{open($0,O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC)}
        guard fd>=0 else {throw Failure.refused};defer{_=close(fd)}
        let store=try PendingFixtureStore(ownedSyntheticParent:fd)
        let pending=pendingRoot.appendingPathComponent("AdmissionPending",isDirectory:true)
        var stages=[Stage](),count=0
        func check(_ ok:Bool)throws {guard ok else{throw Failure.refused};count+=1}
        func contents()throws->Set<String>{Set(try FileManager.default.contentsOfDirectory(atPath:pending.path))}
        func capture(_ name:String)throws->Stage {
            guard let raw=originals[name],let id=hashes[name] else{throw Failure.refused}
            let bytes=try StrictCopiedSourceRead.capture(source.appendingPathComponent(name),format:.fb2,trustedRoot:source)
            guard bytes==raw else{throw Failure.refused}
            let req=UUID(),ticket=try store.stage(request:req,format:.fb2,bytes:bytes)
            guard store.retainedObservation(ticket) else{throw Failure.refused}
            let s=Stage(name:name,bytes:bytes,digest:id,request:req,ticket:ticket)
            stages.append(s);return s
        }
        // Fresh active ID and token are synthetic admission context, not product authority.
        func preview(_ s:Stage,activeID:String,expected:UUID,requested:UUID,adaptive:Bool,cancelled:Bool=false)->LocalFB2Preview.View? {
            guard !cancelled,activeID==s.digest,expected==requested,store.retainedObservation(s.ticket) else{return nil}
            let result=LocalFB2Preview.initial(s.bytes,requestedAdaptive:adaptive)
            guard store.retainedObservation(s.ticket) else{return nil}
            return result
        }
        func current(_ s:Stage,_ token:UUID,_ adaptive:Bool=false)->LocalFB2Preview.View? {
            preview(s,activeID:s.digest,expected:token,requested:token,adaptive:adaptive)
        }
        let caps=["epub":128<<20,"docx":8<<20,"odt":8<<20,"fb2":4<<20,"md":1<<20,"html":1<<20,"htm":1<<20,
                  "csv":1<<20,"tsv":1<<20,"json":1<<20,"rtf":1<<20]
        try check(caps.allSatisfy{name,cap in
            StrictCopiedSourceRead.Format(rawValue:name)?.cap==cap &&
            PendingFixtureStore.Format(rawValue:name)?.cap==cap
        })
        try check(["zip","xml","fb3","ods","ott","odp","rtfd","doc","txt","pdf","data"].allSatisfy{
            StrictCopiedSourceRead.Format(rawValue:$0)==nil && PendingFixtureStore.Format(rawValue:$0)==nil
        })
        let a=try capture("nested.fb2"),b=try capture("simple.fb2")
        let ta=UUID(),tb=UUID()
        try check(current(a,ta) == .originalHeld)
        try check(current(b,tb) == .originalHeld)
        let expectedA:[LocalFB2Preview.Row]=[
            .init(kind:.title,depth:0,text:"Книга"),.init(kind:.title,depth:1,text:"Глава 1"),
            .init(kind:.title,depth:2,text:"Подраздел"),.init(kind:.paragraph,depth:2,text:"Текст & 海风。"),
            .init(kind:.subtitle,depth:2,text:"小标题"),.init(kind:.blank,depth:2,text:""),
            .init(kind:.paragraph,depth:2,text:"！？"),.init(kind:.paragraph,depth:1,text:"শেষ")]
        let expectedB:[LocalFB2Preview.Row]=[
            .init(kind:.paragraph,depth:1,text:"第二本 👩‍🚀"),.init(kind:.paragraph,depth:1,text:"End.")]
        try check(current(a,ta,true) == .adaptive(expectedA))
        try check(current(b,tb,true) == .adaptive(expectedB))
        try check(current(a,ta,false) == .originalHeld && current(b,tb) == .originalHeld)
        for name in negatives {
            let s=try capture(name)
            let req=UUID()
            try check(current(s,req,false) == .originalHeld && current(s,req,true) == .originalHeld && store.retainedObservation(s.ticket))
        }
        try check(preview(a,activeID:b.digest,expected:ta,requested:ta,adaptive:true)==nil)
        try check(preview(a,activeID:a.digest,expected:ta,requested:tb,adaptive:true)==nil)
        try check(preview(a,activeID:a.digest,expected:ta,requested:ta,adaptive:true,cancelled:true)==nil)
        let locA=Anchor(digest:a.digest,format:"fb2",version:1,row:3,character:0)
        let locB=Anchor(digest:b.digest,format:"fb2",version:1,row:0,character:4)
        guard let va=current(a,ta,true),let vb=current(b,tb,true) else{throw Failure.refused}
        try check(compatible(locA,digest:a.digest,preview:va))
        try check(compatible(locB,digest:b.digest,preview:vb))
        try check(!compatible(locA,digest:b.digest,preview:vb) && !compatible(locB,digest:a.digest,preview:va))
        try check(!compatible(locA,digest:a.digest,preview:.originalHeld))
        try check(!compatible(.init(digest:a.digest,format:"fb2",version:2,row:1,character:0),digest:a.digest,preview:va) &&
                  !compatible(.init(digest:a.digest,format:"rtf",version:1,row:1,character:0),digest:a.digest,preview:va))
        try check(!compatible(.init(digest:a.digest,format:"fb2",version:1,row:-1,character:0),digest:a.digest,preview:va) &&
                  !compatible(.init(digest:a.digest,format:"fb2",version:1,row:1,character:expectedA[1].text.count),digest:a.digest,preview:va))
        try check(!compatible(.init(digest:a.digest,format:"fb2",version:1,row:5,character:0),digest:a.digest,preview:va))
        let before=try contents()
        for name in refused {
            do {_=try capture(name);throw Failure.refused}
            catch StrictCopiedSourceRead.Failure.refused {try check(try contents()==before)}
        }
        // Exact recognized bytes outside the admitted copied-source root cannot grant access.
        let outside=root.appendingPathComponent("outside.fb2")
        try a.bytes.write(to:outside)
        guard outside.path.withCString({chmod($0,0o600)})==0 else {throw Failure.refused}
        do {_=try StrictCopiedSourceRead.capture(outside,format:.fb2,trustedRoot:source);throw Failure.refused}
        catch StrictCopiedSourceRead.Failure.refused {try check(try contents()==before)}
        let alias=source.appendingPathComponent("alias.fb2")
        let original=source.appendingPathComponent(a.name)
        guard original.path.withCString({ target in alias.path.withCString {symlink(target,$0)} })==0 else {throw Failure.refused}
        do {_=try StrictCopiedSourceRead.capture(alias,format:.fb2,trustedRoot:source);throw Failure.refused}
        catch StrictCopiedSourceRead.Failure.refused {try check(try contents()==before)}
        do {_=try store.stage(request:a.request,format:.fb2,bytes:b.bytes);throw Failure.refused}
        catch PendingFixtureStore.Failure.refused {try check(try contents()==before && store.retainedObservation(a.ticket))}
        for (name,raw) in originals {
            guard try Data(contentsOf:source.appendingPathComponent(name))==raw else{throw Failure.refused}
        }
        for s in stages {
            let path=pending.appendingPathComponent(s.request.uuidString.lowercased()+".fb2")
            guard try Data(contentsOf:path)==s.bytes,store.retainedObservation(s.ticket) else{throw Failure.refused}
        }
        try check(stages.count==15 && before.count==15)
        // Fault: change only A's disposable staged copy, never A's source. No repair.
        let path=pending.appendingPathComponent(a.request.uuidString.lowercased()+".fb2")
        var changed=a.bytes;changed[changed.startIndex]^=1;try changed.write(to:path)
        try check(current(a,ta,true)==nil && !store.retainedObservation(a.ticket))
        try check(current(b,tb,true) == .adaptive(expectedB) && store.retainedObservation(b.ticket))
        try check(try Data(contentsOf:source.appendingPathComponent(a.name))==a.bytes &&
                  Data(contentsOf:path)==changed && contents()==before)
        guard count==41 else{throw Failure.refused}
        print("D04 STRICT COPIED FB2 PREVIEW SYNTHETIC OK 41")
    }
}
