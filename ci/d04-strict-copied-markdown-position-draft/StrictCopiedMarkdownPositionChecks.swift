// Actual synthetic copied Markdown endpoint + mode + coordinate fixture, no App.
import Foundation
import Glibc

@main struct StrictCopiedMarkdownPositionChecks {
    enum Failure: Error { case refused }
    struct Stage {
        let name:String
        let bytes:Data
        let digest:String
        let request:UUID
        let ticket:PendingFixtureStore.Ticket
    }
    enum Location {
        case sourceByte(Int)
        case adaptiveRow(Int, character:Int)
    }
    struct Anchor {
        let digest:String
        let format:String
        let version:Int
        let location:Location
    }
    // Logical source coordinates, not rendered viewport/ReadingRecord.
    static func compatible(_ a:Anchor,digest:String,view:MarkdownPreview.ViewData)->Bool {
        guard a.digest==digest,a.format=="md",a.version==1 else{return false}
        switch (a.location,view) {
        case (.sourceByte(let target),.source(let source)):
            guard target>=0,target<source.utf8.count else{return false}
            // A byte offset within a UTF8 scalar, combining sequence, CRLF or
            // ZWJ cluster is never a source anchor; don't fabricate visible BOM.
            return source.indices.contains { i in
                guard let q=i.samePosition(in:source.utf8) else{return false}
                return source.utf8.distance(from:source.utf8.startIndex,to:q)==target &&
                    !source[i].isWhitespace && source[i] != "\u{FEFF}"
            }
        case (.adaptiveRow(let row,let character),.adaptive(let rows)):
            guard rows.indices.contains(row),character>=0,character<rows[row].text.count else{return false}
            let t=rows[row].text
            let c=t[t.index(t.startIndex,offsetBy:character)]
            return !c.isWhitespace && c != "\u{FEFF}"
        default:return false
        }
    }
    @MainActor static func main()throws {
        guard CommandLine.arguments.count==2 else{throw Failure.refused}
        let input=URL(fileURLWithPath:CommandLine.arguments[1],isDirectory:true)
        let hashes=try JSONDecoder().decode([String:String].self,from:Data(contentsOf:input.appendingPathComponent("hashes.json")))
        let refused=["oversize.md","other.txt","other.markdown","other.html","other.data"]
        let names=["alpha.md","beta.md","malformed.md","nul.md","feff.md","lines.md"]+refused
        guard Set(hashes.keys)==Set(names),Set(hashes.values).count==names.count-4,
              hashes["other.txt"]==hashes["alpha.md"],hashes["other.markdown"]==hashes["alpha.md"],
              hashes["other.html"]==hashes["beta.md"],hashes["other.data"]==hashes["beta.md"],
              hashes.values.allSatisfy({$0.count==64 && $0.utf8.allSatisfy{(48...57).contains($0)||(97...102).contains($0)}})
        else{throw Failure.refused}
        var temp=Array((FileManager.default.temporaryDirectory.path+"/strictmdpos.XXXXXX").utf8CString)
        guard let dir=temp.withUnsafeMutableBufferPointer({b->String? in
            guard let base=b.baseAddress,let path=mkdtemp(base) else{return nil}
            return String(cString:path)
        }) else{throw Failure.refused}
        let root=URL(fileURLWithPath:dir,isDirectory:true)
        defer{try? FileManager.default.removeItem(at:root)}
        let src=root.appendingPathComponent("copy",isDirectory:true)
        let pendingRoot=root.appendingPathComponent("pending-root",isDirectory:true)
        for d in [src,pendingRoot] {guard d.path.withCString({mkdir($0,0o700)})==0 else{throw Failure.refused}}
        var originals=[String:Data]()
        for name in names {
            let bytes=try Data(contentsOf:input.appendingPathComponent(name))
            originals[name]=bytes
            let dst=src.appendingPathComponent(name)
            try bytes.write(to:dst)
            guard dst.path.withCString({chmod($0,0o600)})==0 else{throw Failure.refused}
        }
        let fd=pendingRoot.path.withCString{open($0,O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC)}
        guard fd>=0 else{throw Failure.refused};defer{_=close(fd)}
        let store=try PendingFixtureStore(ownedSyntheticParent:fd)
        let pending=pendingRoot.appendingPathComponent("AdmissionPending",isDirectory:true)
        var stages=[Stage](),count=0
        func check(_ ok:Bool)throws {guard ok else{throw Failure.refused};count+=1}
        func contents()throws->Set<String>{Set(try FileManager.default.contentsOfDirectory(atPath:pending.path))}
        func capture(_ name:String)throws->Stage {
            guard let raw=originals[name],let id=hashes[name] else{throw Failure.refused}
            let bytes=try StrictCopiedSourceRead.capture(src.appendingPathComponent(name),format:.md,trustedRoot:src)
            guard bytes==raw else{throw Failure.refused}
            let req=UUID(),ticket=try store.stage(request:req,format:.md,bytes:bytes)
            guard store.retainedObservation(ticket) else{throw Failure.refused}
            let s=Stage(name:name,bytes:bytes,digest:id,request:req,ticket:ticket)
            stages.append(s);return s
        }
        // No production callback authority: the independently injected current
        // synthetic reader generation is checked with the actual helper.
        func live(_ s:Stage,_ candidate:MarkdownReaderRequest?,_ current:MarkdownReaderRequest?,_ active:String,_ cancel:Bool)->Bool {
            s.digest==active && MarkdownReaderRequest.admits(candidate,current:current,activeID:active,cancelled:cancel) && store.retainedObservation(s.ticket)
        }
        func initial(_ s:Stage,_ candidate:MarkdownReaderRequest?,_ current:MarkdownReaderRequest?,_ active:String,
                     _ preference:Bool?,_ cancel:Bool=false)throws->MarkdownPreview.ViewData? {
            guard live(s,candidate,current,active,cancel) else{return nil}
            let view=try MarkdownReaderModeDecision.initial(bytes:s.bytes,completedID:s.digest,activeID:active,cancelled:cancel,preference:preference)
            guard live(s,candidate,current,active,cancel) else{return nil};return view
        }
        func select(_ s:Stage,_ candidate:MarkdownReaderRequest?,_ current:MarkdownReaderRequest?,_ active:String,
                    _ mode:MarkdownPreview.Mode,_ cancel:Bool=false)throws->MarkdownReaderModeDecision.Selection? {
            guard live(s,candidate,current,active,cancel) else{return nil}
            let effect=try MarkdownReaderModeDecision.choose(mode,bytes:s.bytes,loadedID:s.digest,activeID:active,cancelled:cancel)
            guard live(s,candidate,current,active,cancel) else{return nil};return effect
        }
        let caps=["epub":128<<20,"docx":8<<20,"odt":8<<20,"fb2":4<<20,"md":1<<20,"html":1<<20,"htm":1<<20,
                  "csv":1<<20,"tsv":1<<20,"json":1<<20,"rtf":1<<20]
        try check(caps.allSatisfy{name,cap in StrictCopiedSourceRead.Format(rawValue:name)?.cap==cap && PendingFixtureStore.Format(rawValue:name)?.cap==cap})
        try check(["txt","markdown","data","pdf"].allSatisfy{StrictCopiedSourceRead.Format(rawValue:$0)==nil && PendingFixtureStore.Format(rawValue:$0)==nil})
        let a=try capture("alpha.md"),b=try capture("beta.md")
        let qa=MarkdownReaderRequest(bookID:a.digest,token:UUID()),qb=MarkdownReaderRequest(bookID:b.digest,token:UUID())
        let qa2=MarkdownReaderRequest(bookID:a.digest,token:UUID())
        guard case .source(let srcA)?=try initial(a,qa,qa,a.digest,nil),
              case .source(let srcB)?=try initial(b,qb,qb,b.digest,nil) else{throw Failure.refused}
        try check(srcA.utf8.elementsEqual(a.bytes) && a.bytes.starts(with:[0xef,0xbb,0xbf]))
        try check(srcB.utf8.elementsEqual(b.bytes) && a.digest != b.digest)
        guard let ea=try select(a,qa2,qa2,a.digest,.adaptive),
              let eb=try select(b,qb,qb,b.digest,.source),
              case .adaptive(let rows)=ea.content else{throw Failure.refused}
        try check(ea.key=="owned."+a.digest+".md-adaptive-v1" && ea.adaptive)
        try check(eb.key=="owned."+b.digest+".md-adaptive-v1" && eb.key != ea.key && !eb.adaptive && eb.content == .source(srcB))
        try check(rows.first==MarkdownPreview.Row(text:"Alpha",heading:1))
        try check(rows.contains(.init(text:"[link](https://example.invalid/a)",heading:nil)) &&
                  rows.contains(.init(text:"![image](https://example.invalid/b)",heading:nil)) &&
                  rows.contains(.init(text:"<script>literal()</script>",heading:nil)) &&
                  rows.contains(.init(text:"## fenced",heading:nil)))
        try check(try initial(a,qa2,qa2,a.digest,false) == .source(srcA) && initial(b,qb,qb,b.digest,nil) == .source(srcB))
        // A -> B -> A requires the fresh token, even with the same digest.
        try check(try initial(a,qa,qa2,a.digest,true)==nil && select(a,qa,qa2,a.digest,.adaptive)==nil)
        try check(try initial(a,qa,qb,b.digest,true)==nil && select(a,qa,qb,b.digest,.source)==nil)
        try check(try initial(a,qa2,qa2,a.digest,true,true)==nil && select(a,qa2,qa2,a.digest,.adaptive,true)==nil)
        try check(try initial(a,nil,qa2,a.digest,true)==nil && select(a,qa2,nil,a.digest,.adaptive)==nil)
        guard let combined=a.bytes.range(of:Data("e\u{301}".utf8))?.lowerBound,
              let emoji=a.bytes.range(of:Data("👩‍🚀".utf8))?.lowerBound,
              let crlf=a.bytes.range(of:Data("\r\n".utf8))?.lowerBound,
              let row=rows.firstIndex(where:{$0.text=="e\u{301} 👩‍🚀"})
        else{throw Failure.refused}
        func anchor(_ loc:Location,_ digest:String?=nil,_ format:String="md",_ version:Int=1)->Anchor {
            Anchor(digest:digest ?? a.digest,format:format,version:version,location:loc)
        }
        let ac=anchor(.sourceByte(combined)),em=anchor(.sourceByte(emoji)),ar=anchor(.adaptiveRow(row,character:2))
        try check(compatible(ac,digest:a.digest,view:.source(srcA)) && compatible(em,digest:a.digest,view:.source(srcA)))
        try check(!compatible(anchor(.sourceByte(combined+1)),digest:a.digest,view:.source(srcA)))
        try check(!compatible(anchor(.sourceByte(emoji+4)),digest:a.digest,view:.source(srcA)))
        try check(!compatible(anchor(.sourceByte(crlf+1)),digest:a.digest,view:.source(srcA)))
        try check(!compatible(anchor(.sourceByte(0)),digest:a.digest,view:.source(srcA)))
        try check(compatible(ar,digest:a.digest,view:ea.content))
        try check(!compatible(ar,digest:a.digest,view:.source(srcA)) && !compatible(ac,digest:a.digest,view:ea.content))
        try check(!compatible(ac,digest:b.digest,view:.source(srcB)))
        try check(!compatible(anchor(.sourceByte(combined),a.digest,"txt"),digest:a.digest,view:.source(srcA)) &&
                  !compatible(anchor(.sourceByte(combined),a.digest,"md",2),digest:a.digest,view:.source(srcA)))
        try check(!compatible(anchor(.adaptiveRow(row,character:1)),digest:a.digest,view:ea.content) &&
                  !compatible(anchor(.adaptiveRow(-1,character:0)),digest:a.digest,view:ea.content))
        for name in ["malformed.md","nul.md","feff.md"] {
            let s=try capture(name);let q=MarkdownReaderRequest(bookID:s.digest,token:UUID())
            do {_=try initial(s,q,q,s.digest,nil);throw Failure.refused}
            catch is MarkdownPreview.Failure {
                do {_=try select(s,q,q,s.digest,.adaptive);throw Failure.refused}
                catch is MarkdownPreview.Failure {try check(store.retainedObservation(s.ticket))}
            }
        }
        let lines=try capture("lines.md");let ql=MarkdownReaderRequest(bookID:lines.digest,token:UUID())
        try check(try initial(lines,ql,ql,lines.digest,true) == .source(String(decoding:lines.bytes,as:UTF8.self)))
        do {_=try select(lines,ql,ql,lines.digest,.adaptive);throw Failure.refused}
        catch MarkdownPreview.Failure.bounds {try check(store.retainedObservation(lines.ticket))}
        let before=try contents()
        for name in refused {
            do {_=try capture(name);throw Failure.refused}
            catch StrictCopiedSourceRead.Failure.refused {try check(try contents()==before)}
        }
        let outside=root.appendingPathComponent("outside.md");try a.bytes.write(to:outside)
        guard outside.path.withCString({chmod($0,0o600)})==0 else{throw Failure.refused}
        do {_=try StrictCopiedSourceRead.capture(outside,format:.md,trustedRoot:src);throw Failure.refused}
        catch StrictCopiedSourceRead.Failure.refused {try check(try contents()==before)}
        let alias=src.appendingPathComponent("alias.md"),original=src.appendingPathComponent(a.name)
        guard original.path.withCString({target in alias.path.withCString{symlink(target,$0)}})==0 else{throw Failure.refused}
        do {_=try StrictCopiedSourceRead.capture(alias,format:.md,trustedRoot:src);throw Failure.refused}
        catch StrictCopiedSourceRead.Failure.refused {try check(try contents()==before)}
        do {_=try store.stage(request:a.request,format:.md,bytes:b.bytes);throw Failure.refused}
        catch PendingFixtureStore.Failure.refused {try check(try contents()==before && store.retainedObservation(a.ticket))}
        for (name,data) in originals {guard try Data(contentsOf:src.appendingPathComponent(name))==data else{throw Failure.refused}}
        for s in stages {
            let path=pending.appendingPathComponent(s.request.uuidString.lowercased()+".md")
            guard try Data(contentsOf:path)==s.bytes,store.retainedObservation(s.ticket) else{throw Failure.refused}
        }
        try check(stages.count==6 && before.count==6)
        // Deliberate fault on owned synthetic A stage only, no repair/adoption.
        let path=pending.appendingPathComponent(a.request.uuidString.lowercased()+".md")
        var changed=a.bytes;changed[changed.startIndex]^=1;try changed.write(to:path)
        try check(try initial(a,qa2,qa2,a.digest,true)==nil && select(a,qa2,qa2,a.digest,.adaptive)==nil && !store.retainedObservation(a.ticket))
        try check(try initial(b,qb,qb,b.digest,nil) == .source(srcB) && store.retainedObservation(b.ticket))
        try check(try Data(contentsOf:src.appendingPathComponent(a.name))==a.bytes && Data(contentsOf:path)==changed && contents()==before)
        guard count==40 else{throw Failure.refused}
        print("D04 STRICT COPIED MARKDOWN POSITION SYNTHETIC OK 40")
    }
}
