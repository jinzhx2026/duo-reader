import Foundation

// Dormant app-free local HTML preview. Never use as HTML renderer.
// Strictly limited grammar; unsupported adaptive content retains literal source.
enum LocalHTMLPreview {
    static let maxBytes = 1 << 20
    static let maxRows = 20_000
    enum Mode: Equatable { case source, adaptive }
    enum Failure: Error, Equatable { case bounds, invalid, empty, unsupported, malformed }
    struct Row: Equatable { let text: String; let heading: Int? }
    enum ViewData: Equatable { case source(String); case adaptive([Row]) }

    static func prepare(_ bytes: Data, mode: Mode = .source) throws -> ViewData {
        guard !bytes.isEmpty, bytes.count <= maxBytes else { throw Failure.bounds }
        let original = String(decoding: bytes,as:UTF8.self)
        guard original.utf8.elementsEqual(bytes),
              !original.unicodeScalars.contains(where:{$0.value == 0}) else { throw Failure.invalid }
        guard original.unicodeScalars.contains(where:{
            !CharacterSet.whitespacesAndNewlines.contains($0) && $0.value != 0xFEFF
        }) else { throw Failure.empty }
        if mode == .source { return .source(original) }
        // BOM removal is representation-only. No URL/DOM/markup execution.
        let adaptive = original.replacingOccurrences(of:"\u{FEFF}",with:"",options:[.anchored,.literal])
        guard !adaptive.unicodeScalars.contains(where:{
            ($0.value < 32 && $0.value != 9 && $0.value != 10 && $0.value != 13) || $0.value == 127
        }) else { throw Failure.unsupported }
        var parser=Parser(bytes:Array(adaptive.utf8))
        return .adaptive(try parser.parse())
    }

    // Caller may use a stored explicit preference for rendering only;
    // failure yields original representation, never a preference-write result.
    static func initial(_ bytes: Data, adaptive: Bool?) throws -> ViewData {
        let original=try prepare(bytes)
        guard adaptive == true else { return original }
        return (try? prepare(bytes,mode:.adaptive)) ?? original
    }

    private struct Parser {
        let bytes:[UInt8]
        var index=0
        var stack=[String]()
        var rows=[Row]()
        var buffer=""
        var bufferBytes=0
        var tokens=0
        var doctype=false
        var headSeen=false
        var titleSeen=false
        var bodySeen=false
        var closed=false
        static let headings:Set<String> = ["h1","h2","h3","h4","h5","h6"]
        static let blocks:Set<String> = ["p","div","section","article","blockquote","ul","ol","li"]
        static let containers:Set<String> = ["body","div","section","article","blockquote"]
        static let inline:Set<String> = ["strong","em","b","i","span"]
        static let entities:[String:[UInt8]] = [
            "&amp;":[38],"&lt;":[60],"&gt;":[62],"&quot;":[34],"&apos;":[39],"&nbsp;":[0xc2,0xa0]
        ]

        mutating func parse() throws -> [Row] {
            while index<bytes.count {
                tokens += 1
                guard tokens<=100_000 else {throw Failure.bounds}
                if bytes[index]==60 {
                    try readTag()
                } else {
                    let start=index
                    while index<bytes.count && bytes[index] != 60 {index+=1}
                    let text=try decodeText(bytes[start..<index])
                    try consumeText(text)
                }
            }
            guard stack.isEmpty,bodySeen,closed else {throw Failure.malformed}
            guard rows.contains(where:{!$0.text.isEmpty}) else {throw Failure.empty}
            return rows
        }
        mutating func readTag() throws {
            let start=index+1
            var end=start
            while end<bytes.count && bytes[end] != 62 {
                guard end-start<128 else {throw Failure.unsupported}
                end+=1
            }
            guard end<bytes.count,end>start else {throw Failure.malformed}
            let token=bytes[start..<end]
            guard token.allSatisfy({$0>=32 && $0<=126}) else {throw Failure.unsupported}
            index=end+1
            let raw=String(decoding:token,as:UTF8.self).lowercased()
            if raw=="!doctype html" {
                guard stack.isEmpty,!closed,!doctype,!bodySeen,!headSeen else {throw Failure.malformed}
                doctype=true;return
            }
            if raw=="br" || raw=="br/" || raw=="br /" {
                guard let parent=stack.last,canInline(parent) else {throw Failure.malformed}
                try flush();return
            }
            if raw.first=="/" {
                let name=String(raw.dropFirst())
                guard isName(name) else {throw Failure.unsupported}
                try close(name);return
            }
            guard isName(raw) else {throw Failure.unsupported}
            try open(raw)
        }
        func isName(_ name:String)->Bool {
            name=="html" || name=="head" || name=="title" || name=="body" ||
            Self.headings.contains(name) || Self.blocks.contains(name) || Self.inline.contains(name)
        }
        func canInline(_ parent:String)->Bool {
            Self.containers.contains(parent) || parent=="p" || parent=="li" ||
            Self.headings.contains(parent) || Self.inline.contains(parent)
        }
        mutating func open(_ name:String)throws {
            guard !closed else {throw Failure.malformed}
            guard stack.count<32 else {throw Failure.bounds}
            let parent=stack.last
            switch name {
            case "html":
                guard parent==nil,!bodySeen,!headSeen else {throw Failure.malformed}
            case "head":
                guard parent=="html",!headSeen,!bodySeen else {throw Failure.malformed}
                headSeen=true
            case "title":
                guard parent=="head",!titleSeen else {throw Failure.malformed}
                titleSeen=true
            case "body":
                guard parent=="html",!bodySeen else {throw Failure.malformed}
                bodySeen=true
            default:
                guard let parent else {throw Failure.malformed}
                if Self.inline.contains(name) {
                    guard canInline(parent) else {throw Failure.malformed}
                } else if name=="li" {
                    guard parent=="ul" || parent=="ol" else {throw Failure.malformed}
                    try flush()
                } else {
                    guard Self.containers.contains(parent) else {throw Failure.malformed}
                    try flush()
                }
            }
            stack.append(name)
        }
        mutating func close(_ name:String)throws {
            guard stack.last==name else {throw Failure.malformed}
            if Self.blocks.contains(name) || Self.headings.contains(name) || name=="body" {try flush()}
            if name=="html" {
                guard stack.count==1,bodySeen else {throw Failure.malformed}
                closed=true
            }
            stack.removeLast()
        }
        mutating func consumeText(_ text:String)throws {
            if stack.last=="title" {return}
            guard let parent=stack.last,canInline(parent) else {
                guard text.allSatisfy({$0.isWhitespace}) else {throw Failure.malformed}
                return
            }
            let extra=text.utf8.count
            guard extra<=LocalHTMLPreview.maxBytes-bufferBytes else {throw Failure.bounds}
            buffer.append(text);bufferBytes+=extra
        }
        mutating func flush()throws {
            let text=buffer.split(whereSeparator:{$0.isWhitespace}).joined(separator:" ")
            buffer="";bufferBytes=0
            guard !text.isEmpty else {return}
            guard rows.count<LocalHTMLPreview.maxRows else {throw Failure.bounds}
            let h=stack.last(where:{Self.headings.contains($0)}).flatMap({Int($0.dropFirst())})
            rows.append(Row(text:text,heading:h))
        }
        func decodeText(_ slice:ArraySlice<UInt8>)throws -> String {
            var decoded=[UInt8]();decoded.reserveCapacity(slice.count)
            var p=slice.startIndex
            while p<slice.endIndex {
                if slice[p] != 38 {decoded.append(slice[p]);p+=1;continue}
                let start=p;var stop=p+1
                while stop<slice.endIndex && slice[stop] != 59 {
                    guard stop-start<8 else {throw Failure.unsupported}
                    stop+=1
                }
                guard stop<slice.endIndex else {throw Failure.malformed}
                let key=String(decoding:slice[start...stop],as:UTF8.self)
                guard let value=Self.entities[key] else {throw Failure.unsupported}
                decoded.append(contentsOf:value);p=stop+1
            }
            return String(decoding:decoded,as:UTF8.self)
        }
    }
}
