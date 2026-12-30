import Foundation
#if os(Linux)
import FoundationXML
#endif

/// Held data-only FictionBook XML subset. No native importer, file IO or renderer.
enum LocalFB2Preview {
    static let namespace="http://www.gribuser.ru/xml/fictionbook/2.0"
    static let xlink="http://www.w3.org/1999/xlink"
    static let byteCap=4<<20
    enum Fault:Error,Equatable {case size,encoding,syntax,unsupported}
    enum RowKind:Equatable {case title,paragraph,subtitle,blank}
    struct Row:Equatable {let kind:RowKind;let depth:Int;let text:String}
    enum View:Equatable {case originalHeld,adaptive([Row])}
    static func initial(_ bytes:Data,requestedAdaptive:Bool=false)->View {
        guard requestedAdaptive,let rows=try? adaptive(bytes) else{return .originalHeld}
        return .adaptive(rows)
    }
    static func adaptive(_ raw:Data)throws->[Row] {
        guard !raw.isEmpty,raw.count<=byteCap else{throw Fault.size}
        guard let s=String(data:raw,encoding:.utf8),Data(s.utf8)==raw,
              !s.hasPrefix("\u{feff}"),!s.contains("\u{0}") else{throw Fault.encoding}
        let declarations=["<?xml version=\"1.0\" encoding=\"UTF-8\"?>","<?xml version=\"1.0\" encoding=\"utf-8\"?>"]
        var body=s
        for h in declarations where s.hasPrefix(h) {body=String(s.dropFirst(h.count));break}
        guard !body.contains("<!"),!body.contains("<?") else{throw Fault.unsupported}
        // No custom/numeric entities or DTD. Only XML's five predefined escapes.
        let wire=Array(body.utf8),escapes=["&amp;","&lt;","&gt;","&quot;","&apos;"].map{Array($0.utf8)}
        var cursor=0
        while cursor<wire.count {
            if wire[cursor] != 38 {cursor+=1;continue}
            guard let token=escapes.first(where:{wire[cursor...].starts(with:$0)}) else{throw Fault.unsupported}
            cursor+=token.count
        }
        let d=Parser(),p=XMLParser(data:raw)
        p.shouldProcessNamespaces=true;p.shouldReportNamespacePrefixes=true
        p.shouldResolveExternalEntities=false;p.delegate=d
        guard p.parse(),!d.failed,d.rootEnded,d.stack.isEmpty,d.mapped[""]==namespace,
              !d.rows.isEmpty,d.rows.contains(where:{$0.kind == .paragraph})
        else{throw Fault.syntax}
        return d.rows
    }
    private final class Parser:NSObject,XMLParserDelegate {
        struct Frame {let name:String;var children:[String]=[]}
        var stack:[Frame]=[],mapped:[String:String]=[:],rows:[Row]=[]
        var rootStarted=false,rootEnded=false,failed=false,events=0,totalBytes=0
        var leaf="",leafBytes=0,active:RowKind?,rowDepth=0
        static let metadataLeaves:Set<String>=["genre","first-name","last-name","book-title","lang","date","id","version"]
        static let inline:Set<String>=["emphasis","strong"]
        func fail(_ p:XMLParser) {failed=true;p.abortParsing()}
        func parser(_ p:XMLParser,didStartMappingPrefix prefix:String,toURI uri:String) {
            guard !rootStarted,mapped[prefix]==nil,
                  (prefix.isEmpty && uri==LocalFB2Preview.namespace) ||
                  (["l","xlink"].contains(prefix) && uri==LocalFB2Preview.xlink)
            else{fail(p);return}
            mapped[prefix]=uri
        }
        func parser(_ p:XMLParser,didStartElement name:String,namespaceURI uri:String?,qualifiedName q:String?,attributes raw:[String:String]) {
            events+=1
            guard !failed,!rootEnded,events<=100_000,stack.count<32,uri==LocalFB2Preview.namespace,q==name else{fail(p);return}
            var a=raw
            if !rootStarted {
                guard mapped[""]==LocalFB2Preview.namespace else{fail(p);return}
                for (prefix,value) in mapped {
                    let key=prefix.isEmpty ? "xmlns":"xmlns:"+prefix
                    if let actual=a.removeValue(forKey:key),actual != value {fail(p);return}
                }
            }
            // No href, language/style id, metadata URL or other arbitrary attribute.
            guard a.isEmpty else{fail(p);return}
            let parent=stack.last?.name
            switch name {
            case "FictionBook":guard parent==nil,!rootStarted else{fail(p);return}
            case "description":guard parent=="FictionBook" else{fail(p);return}
            case "title-info","document-info":guard parent=="description" else{fail(p);return}
            case "genre","book-title","lang":guard parent=="title-info" else{fail(p);return}
            case "author":guard parent=="title-info"||parent=="document-info" else{fail(p);return}
            case "first-name","last-name":guard parent=="author" else{fail(p);return}
            case "date","id","version":guard parent=="document-info" else{fail(p);return}
            case "body":guard parent=="FictionBook" else{fail(p);return}
            case "section":guard parent=="body"||parent=="section" else{fail(p);return}
            case "title":guard parent=="body"||parent=="section" else{fail(p);return}
            case "p","subtitle":
                guard active==nil,leaf.isEmpty,leafBytes==0,
                      (name=="p" && (parent=="section"||parent=="title")) || (name=="subtitle" && parent=="section")
                else{fail(p);return}
                active=name=="subtitle" ? .subtitle:(parent=="title" ? .title:.paragraph)
                rowDepth=stack.filter{$0.name=="section"}.count
            case "empty-line":guard parent=="section",active==nil else{fail(p);return}
            case "emphasis","strong":
                guard active != nil,["p","subtitle","emphasis","strong"].contains(parent ?? "") else{fail(p);return}
            default:fail(p);return
            }
            if Self.metadataLeaves.contains(name) {
                guard active==nil,leaf.isEmpty,leafBytes==0 else{fail(p);return}
            }
            if !stack.isEmpty{stack[stack.count-1].children.append(name)}
            stack.append(Frame(name:name));rootStarted=true
        }
        func parser(_ p:XMLParser,foundCharacters s:String) {
            events+=1
            guard !failed,events<=100_000 else{fail(p);return}
            let parent=stack.last?.name ?? ""
            if active != nil || Self.metadataLeaves.contains(parent) {
                let cap=active==nil ? 4096 : 256<<10
                let n=s.utf8.count
                guard n<=cap-leafBytes,
                      s.unicodeScalars.allSatisfy({$0.value>=32 && !(127...159).contains($0.value) && $0.value != 0xfeff &&
                          !(0x2028...0x202e).contains($0.value) && !(0x2066...0x2069).contains($0.value)})
                else{fail(p);return}
                leaf+=s;leafBytes+=n
            } else if !s.unicodeScalars.allSatisfy({[9,10,13,32].contains($0.value)}) {fail(p)}
        }
        func parser(_ p:XMLParser,didEndElement name:String,namespaceURI uri:String?,qualifiedName q:String?) {
            guard !failed,uri==LocalFB2Preview.namespace,q==name,let f=stack.last,f.name==name else{fail(p);return}
            let c=f.children
            func optionalTitleThen(_ choices:Set<String>,requires:String)->Bool {
                let rest=c.first=="title" ? Array(c.dropFirst()):c
                return !rest.isEmpty && rest.allSatisfy({choices.contains($0)}) && rest.contains(requires)
            }
            switch name {
            case "FictionBook":guard c==["description","body"] else{fail(p);return}
            case "description":guard c==["title-info","document-info"] else{fail(p);return}
            case "title-info":guard c==["genre","author","book-title","lang"] else{fail(p);return}
            case "document-info":guard c==["author","date","id","version"] else{fail(p);return}
            case "author":guard c==["first-name","last-name"] else{fail(p);return}
            case "body":guard optionalTitleThen(["section"],requires:"section") else{fail(p);return}
            case "section":
                guard optionalTitleThen(["section"],requires:"section") ||
                      optionalTitleThen(["p","subtitle","empty-line"],requires:"p") else{fail(p);return}
            case "title":guard !c.isEmpty,c.allSatisfy({$0=="p"}) else{fail(p);return}
            case "empty-line":
                guard c.isEmpty,rows.count<20_000 else{fail(p);return}
                rows.append(Row(kind:.blank,depth:stack.filter{$0.name=="section"}.count,text:""))
            case "p","subtitle":
                guard let kind=active,rows.count<20_000,leafBytes>0,leafBytes<=(2<<20)-totalBytes,
                      leaf.unicodeScalars.contains(where:{!CharacterSet.whitespacesAndNewlines.contains($0)})
                else{fail(p);return}
                rows.append(Row(kind:kind,depth:rowDepth,text:leaf));totalBytes+=leafBytes
                active=nil;leaf="";leafBytes=0
            default:
                if Self.metadataLeaves.contains(name) {
                    guard c.isEmpty,leafBytes>0,leaf.unicodeScalars.contains(where:{!CharacterSet.whitespacesAndNewlines.contains($0)})
                    else{fail(p);return}
                    leaf="";leafBytes=0
                }
            }
            stack.removeLast()
            if stack.isEmpty {rootEnded=true}
        }
        func parser(_ p:XMLParser,resolveExternalEntityName name:String,systemID:String?)->Data? {fail(p);return nil}
    }
}
