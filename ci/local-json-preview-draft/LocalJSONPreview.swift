import Foundation

// Dormant JSON lexical preview; no evaluation, object materialization, numeric conversion,
// serialization, IO, or automatic formatting of the original.
enum LocalJSONPreview {
    static let maxBytes = 1 << 20
    static let maxDepth = 24
    static let maxRows = 20_000
    static let maxTokenBytes = 64 << 10
    enum Failure: Error, Equatable { case bounds, invalid, empty, malformed, duplicateKey }
    enum Mode: Equatable { case source, adaptive }
    enum Kind: Equatable { case key, string, number, literal, punctuation }
    struct Row: Equatable { let indent: Int; let kind: Kind; let lexeme: String }
    enum ViewData: Equatable { case source(String); case adaptive([Row]) }
    static func prepare(_ bytes: Data, mode: Mode = .source)throws -> ViewData {
        guard !bytes.isEmpty, bytes.count <= maxBytes else { throw Failure.bounds }
        let original = String(decoding: bytes, as: UTF8.self)
        guard original.utf8.elementsEqual(bytes),
              !original.unicodeScalars.contains(where: { $0.value == 0 }) else { throw Failure.invalid }
        guard original.unicodeScalars.contains(where: {
            !CharacterSet.whitespacesAndNewlines.contains($0) && $0.value != 0xFEFF
        }) else { throw Failure.empty }
        if mode == .source { return .source(original) }
        var raw = Array(bytes)
        if raw.starts(with:[0xEF,0xBB,0xBF]) { raw.removeFirst(3) }
        var parser = Parser(bytes: raw)
        return .adaptive(try parser.parse())
    }
    static func initial(_ bytes: Data, adaptive: Bool?)throws -> ViewData {
        let original = try prepare(bytes)
        guard adaptive == true else { return original }
        return (try? prepare(bytes,mode:.adaptive)) ?? original
    }
    private struct Parser {
        let bytes:[UInt8]
        var i=0
        var rows=[Row]()
        var look:UInt8? { i<bytes.count ? bytes[i] : nil }
        mutating func whitespace() { while let b=look, [9,10,13,32].contains(b) { i+=1 } }
        mutating func parse()throws -> [Row] {
            whitespace(); try value(0); whitespace()
            guard i==bytes.count else { throw Failure.malformed }
            return rows
        }
        mutating func emit(_ start:Int,_ depth:Int,_ kind:Kind)throws -> String {
            guard i-start<=LocalJSONPreview.maxTokenBytes,rows.count<LocalJSONPreview.maxRows
            else { throw Failure.bounds }
            let token=String(decoding:bytes[start..<i],as:UTF8.self)
            rows.append(Row(indent:depth,kind:kind,lexeme:token))
            return token
        }
        mutating func punctuation(_ b:UInt8,_ depth:Int)throws {
            whitespace(); guard look==b else { throw Failure.malformed }
            let start=i;i+=1;_ = try emit(start,depth,.punctuation)
        }
        mutating func value(_ depth:Int)throws {
            whitespace()
            guard let byte=look else {throw Failure.malformed}
            switch byte {
            case 123: try object(depth)
            case 91: try array(depth)
            case 34: _ = try string(depth,.string)
            case 45,48...57: try number(depth)
            case 116: try literal(Array("true".utf8),depth)
            case 102: try literal(Array("false".utf8),depth)
            case 110: try literal(Array("null".utf8),depth)
            default: throw Failure.malformed
            }
        }
        mutating func object(_ depth:Int)throws {
            guard depth<LocalJSONPreview.maxDepth else { throw Failure.bounds }
            try punctuation(123,depth);whitespace()
            if look==125 {try punctuation(125,depth);return}
            // Only a decoded key string is materialized for duplicate detection.
            // Swift String canonical-equivalence collisions are conservatively refused too.
            var keys=Set<String>()
            while true {
                whitespace()
                let raw=try string(depth+1,.key)
                guard let key=try? JSONDecoder().decode(String.self,from:Data(raw.utf8))
                else {throw Failure.malformed}
                guard keys.insert(key).inserted else { throw Failure.duplicateKey }
                try punctuation(58,depth+1);try value(depth+1);whitespace()
                if look==125 { try punctuation(125,depth);return }
                try punctuation(44,depth+1)
            }
        }
        mutating func array(_ depth:Int)throws {
            guard depth<LocalJSONPreview.maxDepth else { throw Failure.bounds }
            try punctuation(91,depth);whitespace()
            if look==93 {try punctuation(93,depth);return}
            while true {
                try value(depth+1);whitespace()
                if look==93 { try punctuation(93,depth);return }
                try punctuation(44,depth+1)
            }
        }
        mutating func string(_ depth:Int,_ kind:Kind)throws -> String {
            guard look==34 else { throw Failure.malformed }
            let start=i;i+=1
            while let b=look {
                guard i-start<LocalJSONPreview.maxTokenBytes else { throw Failure.bounds }
                i+=1
                if b==34 { return try emit(start,depth,kind) }
                guard b>=32 else { throw Failure.malformed }
                if b==92 {
                    guard let e=look else { throw Failure.malformed }; i+=1
                    if e==117 {
                        let u=try hex4()
                        if (0xD800...0xDBFF).contains(u) {
                            guard look==92 else {throw Failure.malformed}; i+=1
                            guard look==117 else {throw Failure.malformed}; i+=1
                            let low=try hex4()
                            guard (0xDC00...0xDFFF).contains(low) else {throw Failure.malformed}
                        } else if (0xDC00...0xDFFF).contains(u) {throw Failure.malformed}
                    } else { guard [34,92,47,98,102,110,114,116].contains(e) else { throw Failure.malformed } }
                }
            }
            throw Failure.malformed
        }
        mutating func hex4()throws -> Int {
            var n=0
            for _ in 0..<4 {
                guard let b=look else {throw Failure.malformed};i+=1
                let d:Int
                switch b {
                case 48...57: d=Int(b)-48
                case 65...70: d=Int(b)-55
                case 97...102: d=Int(b)-87
                default: throw Failure.malformed
                }
                n=n*16+d
            }
            return n
        }
        func digit(_ b:UInt8?) -> Bool { guard let b else{return false};return (48...57).contains(b) }
        mutating func digits()throws {
            guard digit(look) else {throw Failure.malformed}
            while digit(look) {i+=1}
        }
        mutating func number(_ depth:Int)throws {
            let start=i
            if look==45 {i+=1}
            if look==48 {i+=1;guard !digit(look) else {throw Failure.malformed}}
            else {guard let b=look,(49...57).contains(b) else {throw Failure.malformed};try digits()}
            if look==46 {i+=1;try digits()}
            if look==69 || look==101 {i+=1;if look==43 || look==45 {i+=1};try digits()}
            _ = try emit(start,depth,.number)
        }
        mutating func literal(_ expected:[UInt8],_ depth:Int)throws {
            let start=i
            guard bytes[i...].starts(with:expected) else {throw Failure.malformed}
            i+=expected.count;_ = try emit(start,depth,.literal)
        }
    }
}
