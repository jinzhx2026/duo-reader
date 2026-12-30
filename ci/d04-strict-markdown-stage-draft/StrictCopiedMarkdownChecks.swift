// Actual combined synthetic copy/stage/parser/mode fixture. No App or catalog.
import Foundation
import Glibc

@main
struct StrictCopiedMarkdownChecks {
    private struct Stage {
        let bytes: Data
        let ticket: PendingFixtureStore.Ticket
        let id: String
        let request: UUID
    }
    enum Failure:Error { case refused }
    @MainActor static func main() throws {
        let args=CommandLine.arguments
        precondition(args.count==2)
        let fixture=URL(fileURLWithPath:args[1],isDirectory:true)
        let hashes=try JSONDecoder().decode([String:String].self,from:Data(contentsOf:fixture.appendingPathComponent("hashes.json")))
        var template=Array((FileManager.default.temporaryDirectory.path+"/strictmd.XXXXXX").utf8CString)
        guard let dir=template.withUnsafeMutableBufferPointer({ b -> String? in
            guard let base=b.baseAddress,let path=mkdtemp(base) else { return nil }
            return String(cString:path)
        }) else { throw Failure.refused }
        let root=URL(fileURLWithPath:dir,isDirectory:true)
        defer { try? FileManager.default.removeItem(at:root) }
        let src=root.appendingPathComponent("copy",isDirectory:true)
        let pendingRoot=root.appendingPathComponent("pending-root",isDirectory:true)
        for d in [src,pendingRoot] {
            guard d.path.withCString({mkdir($0,0o700)})==0 else { throw Failure.refused }
        }
        let sources=["alpha.md","beta.md","malformed.md","feff.md","lines.md","oversize.md","other.html"]
        var originals=[String:Data]()
        for name in sources {
            let b=try Data(contentsOf:fixture.appendingPathComponent(name))
            originals[name]=b
            let dst=src.appendingPathComponent(name)
            try b.write(to:dst)
            guard dst.path.withCString({chmod($0,0o600)})==0 else { throw Failure.refused }
        }
        let fd=pendingRoot.path.withCString { open($0,O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC) }
        guard fd>=0 else { throw Failure.refused }
        defer { _=close(fd) }
        let store=try PendingFixtureStore(ownedSyntheticParent:fd)
        let pending=pendingRoot.appendingPathComponent("AdmissionPending",isDirectory:true)
        var cases=0
        func checked(_ ok:Bool) {precondition(ok);cases+=1}
        func captureAndStage(_ name:String) throws -> Stage {
            guard let expected=originals[name],let id=hashes[name],
                  try ArchiveScopeReview.cap(id:id,file:id+".md",markdownStage:true)==1<<20
            else { throw Failure.refused }
            let bytes=try StrictCopiedSourceRead.capture(src.appendingPathComponent(name),format:.md,trustedRoot:src)
            guard bytes==expected else { throw Failure.refused }
            let request=UUID()
            let ticket=try store.stage(request:request,format:.md,bytes:bytes)
            guard store.retainedObservation(ticket) else { throw Failure.refused }
            return Stage(bytes:bytes,ticket:ticket,id:id,request:request)
        }
        func verified<T>(_ stage:Stage,_ body:(Data)throws->T) throws -> T {
            guard store.retainedObservation(stage.ticket) else { throw Failure.refused }
            defer { precondition(store.retainedObservation(stage.ticket)) }
            return try body(stage.bytes)
        }
        func exactSource(_ view:MarkdownPreview.ViewData?,_ bytes:Data)->Bool {
            guard case .source(let text)?=view else { return false }
            return text.utf8.elementsEqual(bytes)
        }
        let alpha=try captureAndStage("alpha.md")
        let beta=try captureAndStage("beta.md")
        precondition(alpha.id != beta.id && alpha.bytes != beta.bytes)
        do { _=try ArchiveScopeReview.cap(id:alpha.id,file:alpha.id+".md");fatalError("default admitted md") }
        catch ArchiveScopeReview.Failure.invalidIdentity {
            checked(StrictCopiedSourceRead.Format.md.cap==1<<20 && PendingFixtureStore.Format.md.cap==1<<20 &&
                    StrictCopiedSourceRead.Format.epub.cap==128<<20 && StrictCopiedSourceRead.Format.docx.cap==8<<20 &&
                    PendingFixtureStore.Format.epub.cap==128<<20 && PendingFixtureStore.Format.docx.cap==8<<20)
        }
        let first=try verified(alpha) { try MarkdownReaderModeDecision.initial(bytes:$0,completedID:alpha.id,activeID:alpha.id,cancelled:false,preference:nil) }
        checked(exactSource(first,alpha.bytes))
        let second=try verified(beta) { try MarkdownReaderModeDecision.initial(bytes:$0,completedID:beta.id,activeID:beta.id,cancelled:false,preference:false) }
        checked(exactSource(second,beta.bytes))
        let a=try verified(alpha) { try MarkdownReaderModeDecision.choose(.adaptive,bytes:$0,loadedID:alpha.id,activeID:alpha.id,cancelled:false) }
        guard let a,case .adaptive(let rows)=a.content else { throw Failure.refused }
        checked(a.adaptive && a.key=="owned."+alpha.id+".md-adaptive-v1" &&
                rows.first==MarkdownPreview.Row(text:"Alpha",heading:1) &&
                rows.contains(MarkdownPreview.Row(text:"[link](https://example.invalid/a)",heading:nil)) &&
                rows.contains(MarkdownPreview.Row(text:"![image](https://example.invalid/b)",heading:nil)) &&
                rows.contains(MarkdownPreview.Row(text:"<script>literal()</script>",heading:nil)) &&
                rows.contains(MarkdownPreview.Row(text:"## fenced",heading:nil)))
        let b=try verified(beta) { try MarkdownReaderModeDecision.choose(.source,bytes:$0,loadedID:beta.id,activeID:beta.id,cancelled:false) }
        guard let b else { throw Failure.refused }
        checked(!b.adaptive && b.key=="owned."+beta.id+".md-adaptive-v1" && b.key != a.key &&
                exactSource(b.content,beta.bytes))
        let old=MarkdownReaderRequest(bookID:alpha.id,token:UUID()),current=MarkdownReaderRequest(bookID:alpha.id,token:UUID())
        let cross=try verified(alpha) { try MarkdownReaderModeDecision.choose(.adaptive,bytes:$0,loadedID:alpha.id,activeID:beta.id,cancelled:false) }
        let cancel=try verified(alpha) { try MarkdownReaderModeDecision.choose(.adaptive,bytes:$0,loadedID:alpha.id,activeID:alpha.id,cancelled:true) }
        checked(cross==nil && cancel==nil && !MarkdownReaderRequest.admits(old,current:current,activeID:alpha.id,cancelled:false))
        let malformed=try captureAndStage("malformed.md")
        do { _=try verified(malformed) { try MarkdownPreview.prepare($0) };fatalError("invalid admitted") }
        catch MarkdownPreview.Failure.invalid { checked(store.retainedObservation(malformed.ticket)) }
        let feff=try captureAndStage("feff.md")
        do { _=try verified(feff) { try MarkdownPreview.prepare($0) };fatalError("empty admitted") }
        catch MarkdownPreview.Failure.empty { checked(store.retainedObservation(feff.ticket)) }
        let lines=try captureAndStage("lines.md")
        let fallback=try verified(lines) { try MarkdownReaderModeDecision.initial(bytes:$0,completedID:lines.id,activeID:lines.id,cancelled:false,preference:true) }
        checked(exactSource(fallback,lines.bytes))
        do {
            _=try verified(lines) { try MarkdownReaderModeDecision.choose(.adaptive,bytes:$0,loadedID:lines.id,activeID:lines.id,cancelled:false) }
            fatalError("overscope adaptive")
        } catch MarkdownPreview.Failure.bounds { checked(store.retainedObservation(lines.ticket)) }
        let before=Set(try FileManager.default.contentsOfDirectory(atPath:pending.path))
        do { _=try captureAndStage("oversize.md");fatalError("oversize source") }
        catch StrictCopiedSourceRead.Failure.refused {
            checked(Set(try FileManager.default.contentsOfDirectory(atPath:pending.path))==before)
        }
        guard let oversized=originals["oversize.md"] else { throw Failure.refused }
        do { _=try store.stage(request:UUID(),format:.md,bytes:oversized);fatalError("oversize stage") }
        catch PendingFixtureStore.Failure.refused {
            checked(Set(try FileManager.default.contentsOfDirectory(atPath:pending.path))==before)
        }
        do { _=try captureAndStage("other.html");fatalError("HTML admitted") }
        catch StrictCopiedSourceRead.Failure.refused {
            checked(Set(try FileManager.default.contentsOfDirectory(atPath:pending.path))==before)
        }
        do { _=try store.stage(request:alpha.request,format:.md,bytes:alpha.bytes);fatalError("duplicate") }
        catch PendingFixtureStore.Failure.refused {
            checked(store.retainedObservation(alpha.ticket) && store.retainedObservation(beta.ticket))
        }
        // Independent source and all retained stages unchanged, no archive or preference persistence.
        for name in sources {
            let after=try Data(contentsOf:src.appendingPathComponent(name))
            guard let expected=originals[name] else { throw Failure.refused }
            precondition(after==expected)
        }
        for staged in [alpha,beta,malformed,feff,lines] {
            let leaf=pending.appendingPathComponent(staged.request.uuidString.lowercased()+".md")
            let raw=try Data(contentsOf:leaf)
            precondition(raw==staged.bytes && store.retainedObservation(staged.ticket))
        }
        precondition(cases==14)
        print("D04 STRICT COPIED MARKDOWN SYNTHETIC OK 14")
    }
}
