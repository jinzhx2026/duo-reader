// App-free behavior fixture. No URL access or rendering engine.
import Foundation

@main
struct LocalHTMLPreviewChecks {
    static func main() throws {
        let args=CommandLine.arguments
        precondition(args.count==2)
        let root=URL(fileURLWithPath:args[1],isDirectory:true)
        let supported=try Data(contentsOf:root.appendingPathComponent("supported.html"))
        let unsafe=try Data(contentsOf:root.appendingPathComponent("unsupported.htm"))
        let beforeSupported=supported,beforeUnsafe=unsafe
        var cases=0
        func checked(_ ok:Bool){precondition(ok);cases+=1}
        func source(_ bytes:Data,_ view:LocalHTMLPreview.ViewData)->Bool {
            guard case .source(let text)=view else {return false}
            return text.utf8.elementsEqual(bytes)
        }
        func rejects(_ bytes:Data,_ mode:LocalHTMLPreview.Mode,_ error:LocalHTMLPreview.Failure) {
            do {_=try LocalHTMLPreview.prepare(bytes,mode:mode);fatalError("unexpected success")}
            catch let actual as LocalHTMLPreview.Failure {checked(actual==error)}
            catch {fatalError("unexpected error")}
        }
        func html(_ body:String)->Data {Data(("<html><body>"+body+"</body></html>").utf8)}
        checked(source(supported,try LocalHTMLPreview.prepare(supported)))
        let valid=try LocalHTMLPreview.prepare(supported,mode:.adaptive)
        guard case .adaptive(let rows)=valid else {fatalError("expected rows")}
        checked(rows==[
            .init(text:"Alpha & Beta",heading:1),
            .init(text:"One two",heading:nil),
            .init(text:"Three <script>",heading:nil),
            .init(text:"Item A",heading:nil),
            .init(text:"Item B",heading:nil),
            .init(text:"Tail",heading:nil)
        ])
        checked(source(unsafe,try LocalHTMLPreview.prepare(unsafe)))
        checked(source(unsafe,try LocalHTMLPreview.initial(unsafe,adaptive:true)))
        rejects(unsafe,.adaptive,.unsupported)
        rejects(html("<p onclick=\"literal()\">X</p>"),.adaptive,.unsupported)
        rejects(Data("<html lang=\"en\"><body>x</body></html>".utf8),.adaptive,.unsupported)
        rejects(html("<a href=\"https://example.invalid/\">x</a>"),.adaptive,.unsupported)
        rejects(html("<img src=\"https://example.invalid/a\"/>"),.adaptive,.unsupported)
        rejects(html("<iframe>x</iframe>"),.adaptive,.unsupported)
        rejects(Data("<!DOCTYPE html SYSTEM \"https://example.invalid/dtd\"><html><body>x</body></html>".utf8),.adaptive,.unsupported)
        rejects(Data("<!DOCTYPE html [<!ENTITY x SYSTEM \"file:///synthetic\">]><html><body>&x;</body></html>".utf8),.adaptive,.unsupported)
        rejects(html("<!-- comment --><p>x</p>"),.adaptive,.unsupported)
        rejects(html("<p>&#65;</p>"),.adaptive,.unsupported)
        rejects(html("<p>&custom;</p>"),.adaptive,.unsupported)
        rejects(html("<p>bad</div>"),.adaptive,.malformed)
        rejects(Data("<html><head><title>x</title></head></html>".utf8),.adaptive,.malformed)
        rejects(Data("<html><body><p".utf8),.adaptive,.malformed)
        rejects(html(String(repeating:"<div>",count:33)+"x"+String(repeating:"</div>",count:33)),.adaptive,.bounds)
        rejects(html(String(repeating:"<p>x</p>",count:20_001)),.adaptive,.bounds)
        rejects(Data(repeating:65,count:(1<<20)+1),.source,.bounds)
        rejects(Data([0xc3,0x28]),.source,.invalid)
        rejects(Data([65,0,66]),.source,.invalid)
        rejects(Data("\u{FEFF} \r\n\t".utf8),.source,.empty)
        let control=html("<p>A\u{0001}B</p>")
        checked(source(control,try LocalHTMLPreview.prepare(control)))
        rejects(control,.adaptive,.unsupported)
        rejects(html("  "),.adaptive,.empty)
        let escaped=try LocalHTMLPreview.prepare(html("<p>&amp;lt;script&amp;gt;</p>"),mode:.adaptive)
        checked(escaped == .adaptive([.init(text:"&lt;script&gt;",heading:nil)]))
        let upper=try LocalHTMLPreview.prepare(Data("<HTML><BODY><H2>Case</H2></BODY></HTML>".utf8),mode:.adaptive)
        checked(upper == .adaptive([.init(text:"Case",heading:2)]))
        let fragment=Data("Plain literal <p>x</p>".utf8)
        checked(source(fragment,try LocalHTMLPreview.initial(fragment,adaptive:nil)))
        rejects(fragment,.adaptive,.malformed)
        rejects(html("<style>p{color:red}</style>"),.adaptive,.unsupported)
        let afterSupported=try Data(contentsOf:root.appendingPathComponent("supported.html"))
        let afterUnsafe=try Data(contentsOf:root.appendingPathComponent("unsupported.htm"))
        precondition(afterSupported==beforeSupported && afterUnsafe==beforeUnsafe)
        precondition(cases==32)
        print("LOCAL HTML SOURCE ADAPTIVE SYNTHETIC OK 32")
    }
}
