// Dormant synthetic copied ODT bytes -> actual strict stage/parser. No App, catalog or renderer.
import Foundation
import Glibc

@main struct StrictCopiedODTChecks {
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
    static func compatible(_ anchor: Anchor, digest: String, preview: LocalODTPreview.View) -> Bool {
        guard anchor.digest == digest, anchor.format == "odt", anchor.version == 1,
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
        let negatives = ["reordered.odt","extra-script.odt","encrypted.odt","crc.odt",
                         "manifest-media.odt","manifest-duplicate.odt","foreign-namespace.odt",
                         "link.odt","xml-cap.odt","renamed.odt"]
        let refused = ["oversize.odt","other.zip","other.data"]
        let names = ["plain.odt","deflated.odt"] + negatives + refused
        guard Set(hashes.keys)==Set(names), Set(hashes.values).count==names.count-2,
              hashes["other.zip"]==hashes["plain.odt"], hashes["other.data"]==hashes["deflated.odt"],
              hashes.values.allSatisfy({ $0.count == 64 && $0.utf8.allSatisfy { (48...57).contains($0) || (97...102).contains($0) } })
        else { throw Failure.refused }
        var template = Array((FileManager.default.temporaryDirectory.path+"/strictodt.XXXXXX").utf8CString)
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
            let bytes=try StrictCopiedSourceRead.capture(source.appendingPathComponent(name),format:.odt,trustedRoot:source)
            guard bytes==raw else{throw Failure.refused}
            let req=UUID(),ticket=try store.stage(request:req,format:.odt,bytes:bytes)
            guard store.retainedObservation(ticket) else{throw Failure.refused}
            let s=Stage(name:name,bytes:bytes,digest:id,request:req,ticket:ticket)
            stages.append(s);return s
        }
        // Fresh active ID and token are synthetic admission context, not product authority.
        func preview(_ s:Stage,activeID:String,expected:UUID,requested:UUID,adaptive:Bool,cancelled:Bool=false)->LocalODTPreview.View? {
            guard !cancelled,activeID==s.digest,expected==requested,store.retainedObservation(s.ticket) else{return nil}
            let result=LocalODTPreview.initial(s.bytes,requestedAdaptive:adaptive)
            guard store.retainedObservation(s.ticket) else{return nil}
            return result
        }
        func current(_ s:Stage,_ token:UUID,_ adaptive:Bool=false)->LocalODTPreview.View? {
            preview(s,activeID:s.digest,expected:token,requested:token,adaptive:adaptive)
        }
        let caps=["epub":128<<20,"docx":8<<20,"odt":8<<20,"md":1<<20,"html":1<<20,"htm":1<<20,
                  "csv":1<<20,"tsv":1<<20,"json":1<<20,"rtf":1<<20]
        try check(caps.allSatisfy{name,cap in
            StrictCopiedSourceRead.Format(rawValue:name)?.cap==cap &&
            PendingFixtureStore.Format(rawValue:name)?.cap==cap
        })
        try check(["zip","ods","ott","odp","rtfd","doc","txt","pdf","data"].allSatisfy{
            StrictCopiedSourceRead.Format(rawValue:$0)==nil && PendingFixtureStore.Format(rawValue:$0)==nil
        })
        let a=try capture("plain.odt"),b=try capture("deflated.odt")
        let ta=UUID(),tb=UUID()
        try check(current(a,ta) == .originalHeld)
        try check(current(b,tb) == .originalHeld)
        let expectedA:[LocalODTPreview.Row]=[.init(text:"标题",heading:1),.init(text:"潮汐 & 海风",heading:nil),.init(text:"！？",heading:nil)]
        let expectedB:[LocalODTPreview.Row]=[.init(text:"第二本",heading:2),.init(text:"Plain text",heading:nil)]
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
        let locA=Anchor(digest:a.digest,format:"odt",version:1,row:1,character:0)
        let locB=Anchor(digest:b.digest,format:"odt",version:1,row:1,character:1)
        guard let va=current(a,ta,true),let vb=current(b,tb,true) else{throw Failure.refused}
        try check(compatible(locA,digest:a.digest,preview:va))
        try check(compatible(locB,digest:b.digest,preview:vb))
        try check(!compatible(locA,digest:b.digest,preview:vb) && !compatible(locB,digest:a.digest,preview:va))
        try check(!compatible(locA,digest:a.digest,preview:.originalHeld))
        try check(!compatible(.init(digest:a.digest,format:"odt",version:2,row:1,character:0),digest:a.digest,preview:va) &&
                  !compatible(.init(digest:a.digest,format:"rtf",version:1,row:1,character:0),digest:a.digest,preview:va))
        try check(!compatible(.init(digest:a.digest,format:"odt",version:1,row:-1,character:0),digest:a.digest,preview:va) &&
                  !compatible(.init(digest:a.digest,format:"odt",version:1,row:1,character:expectedA[1].text.count),digest:a.digest,preview:va))
        let before=try contents()
        for name in refused {
            do {_=try capture(name);throw Failure.refused}
            catch StrictCopiedSourceRead.Failure.refused {try check(try contents()==before)}
        }
        do {_=try store.stage(request:a.request,format:.odt,bytes:b.bytes);throw Failure.refused}
        catch PendingFixtureStore.Failure.refused {try check(try contents()==before && store.retainedObservation(a.ticket))}
        for (name,raw) in originals {
            guard try Data(contentsOf:source.appendingPathComponent(name))==raw else{throw Failure.refused}
        }
        for s in stages {
            let path=pending.appendingPathComponent(s.request.uuidString.lowercased()+".odt")
            guard try Data(contentsOf:path)==s.bytes,store.retainedObservation(s.ticket) else{throw Failure.refused}
        }
        try check(stages.count==12 && before.count==12)
        // Fault: change only A's disposable staged copy, never A's source. No repair.
        let path=pending.appendingPathComponent(a.request.uuidString.lowercased()+".odt")
        var changed=a.bytes;changed[changed.startIndex]^=1;try changed.write(to:path)
        try check(current(a,ta,true)==nil && !store.retainedObservation(a.ticket))
        try check(current(b,tb,true) == .adaptive(expectedB) && store.retainedObservation(b.ticket))
        try check(try Data(contentsOf:source.appendingPathComponent(a.name))==a.bytes &&
                  Data(contentsOf:path)==changed && contents()==before)
        guard count==34 else{throw Failure.refused}
        print("D04 STRICT COPIED ODT PREVIEW SYNTHETIC OK 34")
    }
}
