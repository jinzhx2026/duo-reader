import Foundation
import ZIPFoundation
#if os(Linux)
import FoundationXML
#endif

/// Held ODT subset. Original bytes belong to the caller. No renderer or IO.
enum LocalODTPreview {
    static let mime="application/vnd.oasis.opendocument.text"
    static let packageCap=8<<20
    static let xmlCap=1<<20
    enum Fault:Error,Equatable {case size,zipShape,entry,checksum,xml,unsupported,empty}
    struct Row:Equatable {let text:String;let heading:Int?}
    enum View:Equatable {case originalHeld,adaptive([Row])}
    static func initial(_ bytes:Data,requestedAdaptive:Bool=false)->View {
        guard requestedAdaptive,let rows=try? adaptive(bytes) else{return .originalHeld}
        return .adaptive(rows)
    }
    private struct Part {let path:String;let size:Int;let crc:UInt32;let range:Range<Int>}
    private static func structure(_ data:Data)throws->[Part] {
        guard data.count>=22,data.count<=packageCap else{throw Fault.size}
        let b=Array(data),end=b.count-22
        func u16(_ i:Int)->Int {Int(b[i]) | Int(b[i+1])<<8}
        func u32(_ i:Int)->Int {u16(i) | u16(i+2)<<16}
        guard u32(end)==0x06054b50,u32(end+4)==0,u16(end+8)==3,u16(end+10)==3,u16(end+20)==0
        else{throw Fault.zipShape}
        let dir=u32(end+16)
        guard dir<=end,dir+u32(end+12)==end else{throw Fault.zipShape}
        let allowed:Set<String>=["mimetype","content.xml","META-INF/manifest.xml"]
        var seen=Set<String>(),parts:[Part]=[],cursor=dir,totalXML=0
        for _ in 0..<3 {
            guard cursor+46<=end,u32(cursor)==0x02014b50 else{throw Fault.zipShape}
            let flags=u16(cursor+8),method=u16(cursor+10),crc=u32(cursor+16),packed=u32(cursor+20),size=u32(cursor+24)
            let n=u16(cursor+28),local=u32(cursor+42),start=cursor+46
            guard flags & ~0x800==0,method==0||method==8,
                  u16(cursor+30)==0,u16(cursor+32)==0,u16(cursor+34)==0,u16(cursor+38)&0x10==0,
                  u16(cursor+6)==20,
                  u16(cursor+40)&0xf000==0||u16(cursor+40)&0xf000==0x8000,
                  (1...21).contains(n),start+n<=end,
                  let path=String(bytes:b[start..<start+n],encoding:.ascii),allowed.contains(path),seen.insert(path).inserted,
                  local+30+n<=dir,u32(local)==0x04034b50,u16(local+4)==20,u16(local+6)==flags,u16(local+8)==method,
                  u32(local+14)==crc,u32(local+18)==packed,u32(local+22)==size,u16(local+26)==n,u16(local+28)==0,
                  b[local+30..<local+30+n].elementsEqual(b[start..<start+n])
            else{throw Fault.zipShape}
            let offset=local+30+n
            guard offset+packed<=dir,packed>0,size>0 else{throw Fault.zipShape}
            if method==0 {guard packed==size else{throw Fault.zipShape}}
            if path=="mimetype" {
                guard local==0,method==0,size==mime.utf8.count,
                      b[offset..<offset+packed].elementsEqual(mime.utf8)
                else{throw Fault.entry}
            } else {
                guard size<=xmlCap-totalXML else{throw Fault.size}
                totalXML+=size
            }
            parts.append(Part(path:path,size:size,crc:UInt32(crc),range:local..<offset+packed))
            cursor=start+n
        }
        guard cursor==end,seen==allowed else{throw Fault.zipShape}
        var previous=0
        for part in parts.sorted(by:{$0.range.lowerBound<$1.range.lowerBound}) {
            guard part.range.lowerBound==previous else{throw Fault.zipShape}
            previous=part.range.upperBound
        }
        guard previous==dir else{throw Fault.zipShape}
        return parts
    }
    static func adaptive(_ data:Data)throws->[Row] {
        let parts=try structure(data)
        let archive=try Archive(data:data,accessMode:.read)
        var result:[String:Data]=[:]
        var seen=Set<String>()
        for entry in archive {
            guard let p=parts.first(where:{$0.path==entry.path}),seen.insert(entry.path).inserted,
                  entry.type == .file,entry.uncompressedSize==UInt64(p.size),
                  entry.checksum==p.crc else{throw Fault.entry}
            var raw=Data()
            let crc=try archive.extract(entry) {chunk in
                guard chunk.count<=p.size-raw.count else{throw Fault.size}
                raw.append(chunk)
            }
            guard raw.count==p.size,crc==p.crc else{throw Fault.checksum}
            result[p.path]=raw
        }
        guard seen.count==3,result["mimetype"]==Data(mime.utf8),
              let manifest=result["META-INF/manifest.xml"],let content=result["content.xml"]
        else{throw Fault.entry}
        _=try XML.read(manifest,kind:.manifest)
        return try XML.read(content,kind:.content)
    }

    private final class XML:NSObject,XMLParserDelegate {
        static let office="urn:oasis:names:tc:opendocument:xmlns:office:1.0"
        static let text="urn:oasis:names:tc:opendocument:xmlns:text:1.0"
        static let manifest="urn:oasis:names:tc:opendocument:xmlns:manifest:1.0"
        enum Kind:Equatable {case manifest,content}
        let kind:Kind
        let expected:[String:String]
        var mapped:[String:String]=[:],stack:[String]=[],entries:[String:String]=[:]
        var rows:[Row]=[],row="",heading:Int?,rootStarted=false,rootEnded=false
        var failed=false,bodySeen=false,textSeen=false,events=0
        init(_ kind:Kind) {
            self.kind=kind
            expected=kind == .manifest ? ["manifest":Self.manifest]:["office":Self.office,"text":Self.text]
        }
        static func read(_ raw:Data,kind:Kind)throws->[Row] {
            // No encoded/prolog tricks, DTD/comments/CDATA/processing instruction or external resolution.
            guard raw.count<=LocalODTPreview.xmlCap,let s=String(data:raw,encoding:.utf8),
                  Data(s.utf8)==raw,!s.hasPrefix("\u{feff}"),!s.contains("\u{0}") else{throw Fault.xml}
            let header="<?xml version=\"1.0\" encoding=\"UTF-8\"?>"
            let body=s.hasPrefix(header) ? String(s.dropFirst(header.count)):s
            guard !body.contains("<!"),!body.contains("<?") else{throw Fault.unsupported}
            let d=XML(kind),p=XMLParser(data:raw)
            p.shouldProcessNamespaces=true;p.shouldReportNamespacePrefixes=true
            p.shouldResolveExternalEntities=false;p.delegate=d
            guard p.parse(),!d.failed,d.rootEnded,d.stack.isEmpty,d.mapped==d.expected else{throw Fault.xml}
            if kind == .manifest {
                guard d.entries==["/":LocalODTPreview.mime,"content.xml":"text/xml"] else{throw Fault.entry}
            } else {
                guard d.bodySeen,d.textSeen,!d.rows.isEmpty else{throw Fault.empty}
            }
            return d.rows
        }
        func fail(_ p:XMLParser) {failed=true;p.abortParsing()}
        func parser(_ p:XMLParser,didStartMappingPrefix prefix:String,toURI uri:String) {
            guard !rootStarted,expected[prefix]==uri,mapped[prefix]==nil else{fail(p);return}
            mapped[prefix]=uri
        }
        func parser(_ p:XMLParser,didStartElement name:String,namespaceURI uri:String?,qualifiedName q:String?,attributes raw:[String:String]) {
            events+=1
            guard !failed,!rootEnded,events<=100_000,stack.count<32,let q,
                  let colon=q.firstIndex(of:":"),let known=expected[String(q[..<colon])],uri==known,
                  name==String(q[q.index(after:colon)...]) else{fail(p);return}
            var a=raw
            // Some XMLParser backends include declaration attrs; only exact locked root bindings may be removed.
            if !rootStarted {
                guard mapped==expected else{fail(p);return}
                for (prefix,value) in expected {
                    if let v=a.removeValue(forKey:"xmlns:"+prefix),v != value {fail(p);return}
                }
            }
            let parent=stack.last
            if kind == .manifest {
                if parent==nil {
                    guard !rootStarted,q=="manifest:manifest",a==["manifest:version":"1.3"] else{fail(p);return}
                } else {
                    guard parent=="manifest:manifest",q=="manifest:file-entry",
                          let path=a["manifest:full-path"],let media=a["manifest:media-type"],
                          ["/","content.xml"].contains(path),entries[path]==nil else{fail(p);return}
                    guard path=="/" ? (a.count==3 && a["manifest:version"]=="1.3") : a.count==2 else{fail(p);return}
                    entries[path]=media
                }
            } else {
                switch q {
                case "office:document-content":
                    guard parent==nil,!rootStarted,a==["office:version":"1.3"] else{fail(p);return}
                case "office:body":
                    guard parent=="office:document-content",!bodySeen,a.isEmpty else{fail(p);return};bodySeen=true
                case "office:text":
                    guard parent=="office:body",!textSeen,a.isEmpty else{fail(p);return};textSeen=true
                case "text:p","text:h":
                    guard parent=="office:text",rows.count<20_000,row.isEmpty,heading==nil else{fail(p);return}
                    if q=="text:p" {guard a.isEmpty else{fail(p);return}}
                    else {
                        guard a.count==1,let v=a["text:outline-level"],let n=Int(v),(1...6).contains(n),String(n)==v else{fail(p);return}
                        heading=n
                    }
                case "text:span":
                    guard ["text:p","text:h","text:span"].contains(parent ?? ""),a.isEmpty else{fail(p);return}
                default:fail(p);return
                }
            }
            rootStarted=true;stack.append(q)
        }
        func parser(_ p:XMLParser,foundCharacters s:String) {
            guard !failed else{return}
            if kind == .content,["text:p","text:h","text:span"].contains(stack.last ?? "") {
                // Explicitly refuse ambiguous raw ODF whitespace instead of silently approximating.
                guard s.unicodeScalars.allSatisfy({$0.value>=32 && $0.value != 0xfeff && !(127...159).contains($0.value)}),
                      s.utf8.count<=LocalODTPreview.xmlCap-row.utf8.count else{fail(p);return}
                row+=s
            } else if !s.unicodeScalars.allSatisfy({[9,10,13,32].contains($0.value)}) {fail(p)}
        }
        func parser(_ p:XMLParser,didEndElement name:String,namespaceURI uri:String?,qualifiedName q:String?) {
            guard !failed,let q,stack.last==q else{fail(p);return}
            if kind == .content,q=="text:p"||q=="text:h" {
                guard !row.isEmpty,row.first != " ",row.last != " ",!row.contains("  "),
                      row.unicodeScalars.contains(where:{!CharacterSet.whitespacesAndNewlines.contains($0)})
                else{fail(p);return}
                rows.append(Row(text:row,heading:heading));row="";heading=nil
            }
            stack.removeLast()
            if stack.isEmpty {rootEnded=true}
        }
        func parser(_ p:XMLParser,resolveExternalEntityName name:String,systemID:String?)->Data? {fail(p);return nil}
    }
}
