// Held genuine synthetic HTML/HTM copied stage + endpoint/coordinates; no App or renderer.
import Foundation
import Glibc

@main struct StrictCopiedHTMLPositionChecks {
    enum Failure:Error {case refused}
    enum Format:String {case html,htm}
    struct Identity:Equatable {let digest:String;let format:Format}
    struct Request:Equatable {let book:Identity;let token:UUID}
    struct Stage {
        let name:String;let bytes:Data;let book:Identity
        let request:UUID;let ticket:PendingFixtureStore.Ticket
    }
    enum Location {case sourceByte(Int);case adaptiveRow(Int,character:Int)}
    struct Anchor {let book:Identity;let version:Int;let location:Location}
    static func compatible(_ a:Anchor,book:Identity,view:LocalHTMLPreview.ViewData)->Bool {
        guard a.book==book,a.version==1 else{return false}
        switch (a.location,view) {
        case (.sourceByte(let offset),.source(let source)):
            guard offset>=0,offset<source.utf8.count else{return false}
            return source.indices.contains{i in
                guard let q=i.samePosition(in:source.utf8) else{return false}
                return source.utf8.distance(from:source.utf8.startIndex,to:q)==offset &&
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
        let refused=["oversize.html","other.xml","other.txt","other.data","other.md"]
        let names=["alpha.html","beta.htm","alias.htm","complex.html","malformed.htm","invalid.html","empty.htm"]+refused
        guard Set(hashes.keys)==Set(names),Set(hashes.values).count==names.count-5,
              hashes["alpha.html"]==hashes["alias.htm"],hashes["alpha.html"]==hashes["other.xml"],
              hashes["alpha.html"]==hashes["other.txt"],hashes["beta.htm"]==hashes["other.data"],
              hashes["beta.htm"]==hashes["other.md"],
              hashes.values.allSatisfy({$0.count==64 && $0.utf8.allSatisfy{(48...57).contains($0)||(97...102).contains($0)}})
        else{throw Failure.refused}
        var temp=Array((FileManager.default.temporaryDirectory.path+"/stricthtmlpos.XXXXXX").utf8CString)
        guard let dir=temp.withUnsafeMutableBufferPointer({b->String? in
            guard let base=b.baseAddress,let path=mkdtemp(base) else{return nil}
            return String(cString:path)
        })else{throw Failure.refused}
        let root=URL(fileURLWithPath:dir,isDirectory:true)
        defer{try? FileManager.default.removeItem(at:root)}
        let src=root.appendingPathComponent("copy",isDirectory:true)
        let pendingRoot=root.appendingPathComponent("pending-root",isDirectory:true)
        for d in [src,pendingRoot] {guard d.path.withCString({mkdir($0,0o700)})==0 else{throw Failure.refused}}
        var originals=[String:Data]()
        for name in names {
            let bytes=try Data(contentsOf:input.appendingPathComponent(name));originals[name]=bytes
            let path=src.appendingPathComponent(name);try bytes.write(to:path)
            guard path.path.withCString({chmod($0,0o600)})==0 else{throw Failure.refused}
        }
        let fd=pendingRoot.path.withCString{open($0,O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC)}
        guard fd>=0 else{throw Failure.refused};defer{_=close(fd)}
        let store=try PendingFixtureStore(ownedSyntheticParent:fd)
        let pending=pendingRoot.appendingPathComponent("AdmissionPending",isDirectory:true)
        var stages=[Stage](),count=0
        func check(_ ok:Bool)throws {guard ok else{throw Failure.refused};count+=1}
        func contents()throws->Set<String>{Set(try FileManager.default.contentsOfDirectory(atPath:pending.path))}
        func capture(_ name:String,format:Format)throws->Stage {
            guard let raw=originals[name],let id=hashes[name],
                  let f=StrictCopiedSourceRead.Format(rawValue:format.rawValue),
                  let pf=PendingFixtureStore.Format(rawValue:format.rawValue) else{throw Failure.refused}
            let bytes=try StrictCopiedSourceRead.capture(src.appendingPathComponent(name),format:f,trustedRoot:src)
            guard bytes==raw else{throw Failure.refused}
            let req=UUID(),ticket=try store.stage(request:req,format:pf,bytes:bytes)
            guard store.retainedObservation(ticket) else{throw Failure.refused}
            let s=Stage(name:name,bytes:bytes,book:.init(digest:id,format:format),request:req,ticket:ticket)
            stages.append(s);return s
        }
        // Independently injected synthetic current context only, not a real picker/catalog lease.
        func admitted(_ s:Stage,_ candidate:Request?,_ current:Request?,_ active:Identity,_ cancelled:Bool)->Bool {
            guard !cancelled,let candidate,let current else{return false}
            return s.book==active && current.book==active && candidate==current && store.retainedObservation(s.ticket)
        }
        func initial(_ s:Stage,_ candidate:Request?,_ current:Request?,_ active:Identity,_ preference:Bool?,_ cancelled:Bool=false)throws->LocalHTMLPreview.ViewData? {
            guard admitted(s,candidate,current,active,cancelled) else{return nil}
            let v=try LocalHTMLPreview.initial(s.bytes,adaptive:preference)
            guard admitted(s,candidate,current,active,cancelled) else{return nil};return v
        }
        func choose(_ s:Stage,_ candidate:Request?,_ current:Request?,_ active:Identity,_ mode:LocalHTMLPreview.Mode,_ cancelled:Bool=false)throws->LocalHTMLPreview.ViewData? {
            guard admitted(s,candidate,current,active,cancelled) else{return nil}
            let v=try LocalHTMLPreview.prepare(s.bytes,mode:mode)
            guard admitted(s,candidate,current,active,cancelled) else{return nil};return v
        }
        func request(_ s:Stage)->Request {Request(book:s.book,token:UUID())}
        let caps=["epub":128<<20,"docx":8<<20,"odt":8<<20,"fb2":4<<20,"md":1<<20,"html":1<<20,"htm":1<<20,
                  "csv":1<<20,"tsv":1<<20,"json":1<<20,"rtf":1<<20]
        try check(caps.allSatisfy{name,cap in StrictCopiedSourceRead.Format(rawValue:name)?.cap==cap && PendingFixtureStore.Format(rawValue:name)?.cap==cap})
        try check(["xml","xhtml","txt","pdf","data"].allSatisfy{StrictCopiedSourceRead.Format(rawValue:$0)==nil && PendingFixtureStore.Format(rawValue:$0)==nil})
        let a=try capture("alpha.html",format:.html),b=try capture("beta.htm",format:.htm)
        let same=try capture("alias.htm",format:.htm)
        let qa=request(a),qb=request(b),qs=request(same),qa2=request(a)
        guard case .source(let rawA)?=try initial(a,qa,qa,a.book,nil),
              case .source(let rawB)?=try initial(b,qb,qb,b.book,nil),
              case .source(let rawSame)?=try initial(same,qs,qs,same.book,nil)
        else{throw Failure.refused}
        try check(rawA.utf8.elementsEqual(a.bytes) && a.bytes.starts(with:[0xef,0xbb,0xbf]))
        try check(rawB.utf8.elementsEqual(b.bytes) && a.book.digest != b.book.digest)
        // Same digest in two differently named synthetic stages does NOT establish permission
        // to publish either as another book. Production duplicate conflict remains held.
        try check(rawSame.utf8.elementsEqual(a.bytes) && same.book.digest==a.book.digest && same.book != a.book)
        let expectedA:[LocalHTMLPreview.Row]=[.init(text:"Alpha & Beta",heading:1),.init(text:"One two",heading:nil),.init(text:"&lt;script&gt;",heading:nil)]
        let expectedB:[LocalHTMLPreview.Row]=[.init(text:"Beta",heading:2),.init(text:"Separate book",heading:nil)]
        guard let va=try choose(a,qa2,qa2,a.book,.adaptive),let vb=try choose(b,qb,qb,b.book,.adaptive) else{throw Failure.refused}
        try check(va == .adaptive(expectedA))
        try check(vb == .adaptive(expectedB))
        try check(try initial(a,qa2,qa2,a.book,false) == .source(rawA) && initial(b,qb,qb,b.book,nil) == .source(rawB))
        try check(try initial(a,qa,qa2,a.book,true)==nil && choose(a,qa,qa2,a.book,.adaptive)==nil)
        try check(try initial(a,qa,qb,b.book,true)==nil && choose(a,qa,qb,b.book,.source)==nil)
        try check(try initial(a,qa,qs,same.book,true)==nil && choose(a,qa,qs,same.book,.adaptive)==nil)
        try check(try initial(a,qa2,qa2,a.book,true,true)==nil && choose(a,qa2,qa2,a.book,.adaptive,true)==nil)
        try check(try initial(a,nil,qa2,a.book,true)==nil && choose(b,qb,nil,b.book,.source)==nil)
        for (name,fmt) in [("complex.html",Format.html),("malformed.htm",Format.htm)] {
            let s=try capture(name,format:fmt),q=request(s)
            let source=String(decoding:s.bytes,as:UTF8.self)
            try check(try initial(s,q,q,s.book,true) == .source(source) && source.utf8.elementsEqual(s.bytes))
            do {_=try choose(s,q,q,s.book,.adaptive);throw Failure.refused}
            catch is LocalHTMLPreview.Failure {try check(store.retainedObservation(s.ticket))}
        }
        for (name,fmt) in [("invalid.html",Format.html),("empty.htm",Format.htm)] {
            let s=try capture(name,format:fmt),q=request(s)
            do {_=try initial(s,q,q,s.book,nil);throw Failure.refused}
            catch is LocalHTMLPreview.Failure {
                do {_=try choose(s,q,q,s.book,.adaptive);throw Failure.refused}
                catch is LocalHTMLPreview.Failure {try check(store.retainedObservation(s.ticket))}
            }
        }
        guard let rawEntity=a.bytes.range(of:Data("&amp;".utf8))?.lowerBound,
              let crlf=a.bytes.range(of:Data("\r\n".utf8))?.lowerBound else{throw Failure.refused}
        let sourceAnchor=Anchor(book:a.book,version:1,location:.sourceByte(rawEntity))
        let adaptiveAnchor=Anchor(book:a.book,version:1,location:.adaptiveRow(0,character:6))
        try check(compatible(sourceAnchor,book:a.book,view:.source(rawA)))
        try check(compatible(adaptiveAnchor,book:a.book,view:va))
        try check(!compatible(sourceAnchor,book:a.book,view:va) && !compatible(adaptiveAnchor,book:a.book,view:.source(rawA)))
        try check(!compatible(sourceAnchor,book:same.book,view:.source(rawSame)))
        try check(!compatible(adaptiveAnchor,book:b.book,view:vb))
        try check(!compatible(.init(book:a.book,version:2,location:.sourceByte(rawEntity)),book:a.book,view:.source(rawA)))
        try check(!compatible(.init(book:a.book,version:1,location:.sourceByte(crlf+1)),book:a.book,view:.source(rawA)) &&
                  !compatible(.init(book:a.book,version:1,location:.sourceByte(0)),book:a.book,view:.source(rawA)))
        try check(!compatible(.init(book:a.book,version:1,location:.adaptiveRow(0,character:5)),book:a.book,view:va) &&
                  !compatible(.init(book:a.book,version:1,location:.adaptiveRow(-1,character:0)),book:a.book,view:va))
        let before=try contents()
        for name in refused {
            do {_=try capture(name,format:.html);throw Failure.refused}
            catch StrictCopiedSourceRead.Failure.refused {try check(try contents()==before)}
        }
        do {_=try capture("alpha.html",format:.htm);throw Failure.refused}
        catch StrictCopiedSourceRead.Failure.refused {try check(try contents()==before)}
        let outside=root.appendingPathComponent("outside.html");try a.bytes.write(to:outside)
        guard outside.path.withCString({chmod($0,0o600)})==0 else{throw Failure.refused}
        do {_=try StrictCopiedSourceRead.capture(outside,format:.html,trustedRoot:src);throw Failure.refused}
        catch StrictCopiedSourceRead.Failure.refused {try check(try contents()==before)}
        let alias=src.appendingPathComponent("linked.html"),original=src.appendingPathComponent(a.name)
        guard original.path.withCString({target in alias.path.withCString{symlink(target,$0)}})==0 else{throw Failure.refused}
        do {_=try StrictCopiedSourceRead.capture(alias,format:.html,trustedRoot:src);throw Failure.refused}
        catch StrictCopiedSourceRead.Failure.refused {try check(try contents()==before)}
        do {_=try store.stage(request:a.request,format:.htm,bytes:a.bytes);throw Failure.refused}
        catch PendingFixtureStore.Failure.refused {try check(try contents()==before && store.retainedObservation(a.ticket))}
        for (name,raw) in originals{guard try Data(contentsOf:src.appendingPathComponent(name))==raw else{throw Failure.refused}}
        for s in stages {
            let path=pending.appendingPathComponent(s.request.uuidString.lowercased()+"."+s.book.format.rawValue)
            guard try Data(contentsOf:path)==s.bytes,store.retainedObservation(s.ticket) else{throw Failure.refused}
        }
        try check(stages.count==7 && before.count==7)
        let path=pending.appendingPathComponent(a.request.uuidString.lowercased()+".html")
        var changed=a.bytes;changed[changed.startIndex]^=1;try changed.write(to:path)
        try check(try initial(a,qa2,qa2,a.book,true)==nil && choose(a,qa2,qa2,a.book,.adaptive)==nil && !store.retainedObservation(a.ticket))
        try check(try initial(b,qb,qb,b.book,nil) == .source(rawB) && store.retainedObservation(b.ticket))
        try check(try initial(same,qs,qs,same.book,nil) == .source(rawSame) && store.retainedObservation(same.ticket))
        try check(try Data(contentsOf:src.appendingPathComponent(a.name))==a.bytes && Data(contentsOf:path)==changed && contents()==before)
        guard count==41 else{throw Failure.refused}
        print("D04 STRICT COPIED HTML POSITION SYNTHETIC OK 41")
    }
}
