// Synthetic copied-source/stage/preview composition; no app ownership, catalog or UI.
import Foundation
import Glibc

@main struct StrictCopiedLocalPreviewChecks {
    enum Failure:Error {case refused}
    private enum Format:String,CaseIterable {case html,htm,csv,tsv,json}
    private struct Stage {
        let format:Format
        let bytes:Data
        let ticket:PendingFixtureStore.Ticket
        let request:UUID
        let id:String
    }
    private enum Preview {
        case html(LocalHTMLPreview.ViewData)
        case delimited(LocalDelimitedPreview.ViewData)
        case json(LocalJSONPreview.ViewData)
    }
    @MainActor static func main()throws {
        guard CommandLine.arguments.count==2 else {throw Failure.refused}
        let inputs=URL(fileURLWithPath:CommandLine.arguments[1],isDirectory:true)
        let hashes=try JSONDecoder().decode([String:String].self,from:Data(contentsOf:inputs.appendingPathComponent("hashes.json")))
        var template=Array((FileManager.default.temporaryDirectory.path+"/strictlocal.XXXXXX").utf8CString)
        guard let dir=template.withUnsafeMutableBufferPointer({ b -> String? in
            guard let base=b.baseAddress,let path=mkdtemp(base) else {return nil}
            return String(cString:path)
        }) else {throw Failure.refused}
        let root=URL(fileURLWithPath:dir,isDirectory:true)
        defer {try? FileManager.default.removeItem(at:root)}
        let src=root.appendingPathComponent("copy",isDirectory:true)
        let pendingRoot=root.appendingPathComponent("pending-root",isDirectory:true)
        for d in [src,pendingRoot] {
            guard d.path.withCString({mkdir($0,0o700)})==0 else {throw Failure.refused}
        }
        let samples=["good.html","good.htm","good.csv","good.tsv","good.json",
                     "bad.html","bad.csv","bad.json","malformed.json","empty.htm","oversize.tsv","other.data"]
        guard Set(hashes.keys)==Set(samples),Set(hashes.values).count==samples.count else {throw Failure.refused}
        var originals=[String:Data]()
        for name in samples {
            let bytes=try Data(contentsOf:inputs.appendingPathComponent(name))
            originals[name]=bytes
            let dst=src.appendingPathComponent(name)
            try bytes.write(to:dst)
            guard dst.path.withCString({chmod($0,0o600)})==0 else {throw Failure.refused}
        }
        let fd=pendingRoot.path.withCString{open($0,O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC)}
        guard fd>=0 else {throw Failure.refused}
        defer {_=close(fd)}
        let store=try PendingFixtureStore(ownedSyntheticParent:fd)
        let pending=pendingRoot.appendingPathComponent("AdmissionPending",isDirectory:true)
        var count=0
        var stages=[Stage]()
        func checked(_ ok:Bool)throws {guard ok else {throw Failure.refused}; count+=1}
        func contents()throws -> Set<String> {Set(try FileManager.default.contentsOfDirectory(atPath:pending.path))}
        // Format is always explicit, never sniffed from original bytes or arbitrary extension.
        func capture(_ name:String,as format:Format)throws -> Stage {
            guard let expected=originals[name],let id=hashes[name],
                  let inputFormat=StrictCopiedSourceRead.Format(rawValue:format.rawValue),
                  let stageFormat=PendingFixtureStore.Format(rawValue:format.rawValue)
            else {throw Failure.refused}
            let bytes=try StrictCopiedSourceRead.capture(src.appendingPathComponent(name),format:inputFormat,trustedRoot:src)
            guard bytes==expected else {throw Failure.refused}
            let request=UUID()
            let ticket=try store.stage(request:request,format:stageFormat,bytes:bytes)
            guard store.retainedObservation(ticket) else {throw Failure.refused}
            let s=Stage(format:format,bytes:bytes,ticket:ticket,request:request,id:id)
            stages.append(s);return s
        }
        // Synthetic current IDs only; no authority, persistence or user preferences.
        func preview(_ s:Stage,activeID:String,request:UUID,adaptive:Bool?,cancelled:Bool=false)throws -> Preview? {
            guard !cancelled,s.request==request,s.id==activeID,store.retainedObservation(s.ticket) else {return nil}
            defer {precondition(store.retainedObservation(s.ticket))}
            switch s.format {
            case .html,.htm: return .html(try LocalHTMLPreview.initial(s.bytes,adaptive:adaptive))
            case .csv: return .delimited(try LocalDelimitedPreview.initial(s.bytes,format:.csv,adaptive:adaptive))
            case .tsv: return .delimited(try LocalDelimitedPreview.initial(s.bytes,format:.tsv,adaptive:adaptive))
            case .json: return .json(try LocalJSONPreview.initial(s.bytes,adaptive:adaptive))
            }
        }
        func current(_ s:Stage,_ adaptive:Bool?)throws -> Preview? {
            try preview(s,activeID:s.id,request:s.request,adaptive:adaptive)
        }
        func exact(_ preview:Preview?,_ bytes:Data)->Bool {
            let text:String
            switch preview {
            case .html(.source(let value))?,.delimited(.source(let value))?,.json(.source(let value))?: text=value
            default:return false
            }
            return text.utf8.elementsEqual(bytes)
        }
        let positive:[(String,Format)]=[("good.html",.html),("good.htm",.htm),("good.csv",.csv),("good.tsv",.tsv),("good.json",.json)]
        try checked(Format.allCases.allSatisfy{
            StrictCopiedSourceRead.Format(rawValue:$0.rawValue)?.cap==1<<20 &&
            PendingFixtureStore.Format(rawValue:$0.rawValue)?.cap==1<<20
        } && StrictCopiedSourceRead.Format.md.cap==1<<20 && PendingFixtureStore.Format.md.cap==1<<20 &&
        StrictCopiedSourceRead.Format.epub.cap==128<<20 && PendingFixtureStore.Format.epub.cap==128<<20 &&
        StrictCopiedSourceRead.Format.docx.cap==8<<20 && PendingFixtureStore.Format.docx.cap==8<<20 &&
        StrictCopiedSourceRead.Format(rawValue:"data")==nil && PendingFixtureStore.Format(rawValue:"txt")==nil)
        var good=[Stage]()
        for (name,format) in positive {
            let s=try capture(name,as:format);good.append(s)
            try checked(exact(try current(s,nil),s.bytes))
        }
        guard case .html(.adaptive(let h))?=try current(good[0],true) else {throw Failure.refused}
        try checked(h.first?.text=="Alpha" && h.first?.heading==1 && h.contains{$0.text=="literal & plain"})
        guard case .html(.adaptive(let htm))?=try current(good[1],true) else {throw Failure.refused}
        try checked(htm.first?.text=="Beta" && htm.first?.heading==2)
        guard case .delimited(.adaptive(let csv))?=try current(good[2],true) else {throw Failure.refused}
        try checked(csv.format == .csv && csv.rows.count==2 && csv.rows[1][0].utf8.elementsEqual("e\u{301},x".utf8) && csv.rows[1][1]=="=1+1")
        guard case .delimited(.adaptive(let tsv))?=try current(good[3],true) else {throw Failure.refused}
        try checked(tsv.format == .tsv && tsv.rows==[["Name","Value"],["A\tB","@plain"]])
        guard case .json(.adaptive(let json))?=try current(good[4],true) else {throw Failure.refused}
        try checked(json.filter{$0.kind == .number}.map{$0.lexeme}==["900719925474099312345","-0.0100e+8000"])
        try checked(exact(try current(good[0],false),good[0].bytes) && exact(try current(good[1],nil),good[1].bytes))
        let crossed=try preview(good[0],activeID:good[1].id,request:good[0].request,adaptive:true)
        let stale=try preview(good[0],activeID:good[0].id,request:good[1].request,adaptive:true)
        let cancelled=try preview(good[0],activeID:good[0].id,request:good[0].request,adaptive:true,cancelled:true)
        try checked(crossed==nil && stale==nil && cancelled==nil)
        for (name,format) in [("bad.html",Format.html),("bad.csv",.csv),("bad.json",.json)] {
            let s=try capture(name,as:format)
            try checked(exact(try current(s,true),s.bytes))
        }
        let malformed=try capture("malformed.json",as:.json)
        do {_=try current(malformed,true);throw Failure.refused}
        catch LocalJSONPreview.Failure.invalid {try checked(store.retainedObservation(malformed.ticket))}
        let empty=try capture("empty.htm",as:.htm)
        do {_=try current(empty,true);throw Failure.refused}
        catch LocalHTMLPreview.Failure.empty {try checked(store.retainedObservation(empty.ticket))}
        let before=try contents()
        for (name,format) in [("oversize.tsv",Format.tsv),("good.csv",.tsv),("other.data",.json)] {
            do {_=try capture(name,as:format);throw Failure.refused}
            catch StrictCopiedSourceRead.Failure.refused {try checked(try contents()==before)}
        }
        guard let over=originals["oversize.tsv"] else {throw Failure.refused}
        do {_=try store.stage(request:UUID(),format:.tsv,bytes:over);throw Failure.refused}
        catch PendingFixtureStore.Failure.refused {try checked(try contents()==before)}
        do {_=try store.stage(request:good[0].request,format:.htm,bytes:good[0].bytes);throw Failure.refused}
        catch PendingFixtureStore.Failure.refused {try checked(try contents()==before && store.retainedObservation(good[0].ticket))}
        for name in samples {
            guard let expected=originals[name],try Data(contentsOf:src.appendingPathComponent(name))==expected else {throw Failure.refused}
        }
        for staged in stages {
            let leaf=pending.appendingPathComponent(staged.request.uuidString.lowercased()+"."+staged.format.rawValue)
            guard try Data(contentsOf:leaf)==staged.bytes,store.retainedObservation(staged.ticket) else {throw Failure.refused}
        }
        try checked(stages.count==10 && (try contents()).count==10)
        guard count==24 else {throw Failure.refused}
        print("D04 STRICT COPIED LOCAL PREVIEW SYNTHETIC OK 24")
    }
}
