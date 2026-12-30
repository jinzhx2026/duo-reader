import Foundation

/// Held, data-only reader for a deliberately small ASCII RTF subset.
/// Literal source shows syntax, not original document layout. No IO or native document engine.
enum LocalRTFPreview {
    static let byteCap=1<<20
    static let rowCap=20_000
    static let depthCap=32
    static let tokenCap=100_000
    enum Fault:Error,Equatable {case oversized,empty,encoding,unsupported,malformed,bounds}
    enum View:Equatable {case literal(String),adaptive([String])}
    static func source(_ bytes:Data)throws->String {
        guard bytes.count<=byteCap else{throw Fault.oversized}
        guard !bytes.isEmpty else{throw Fault.empty}
        guard bytes.allSatisfy({$0==9||$0==10||$0==13||(32...126).contains($0)}),
              let text=String(data:bytes,encoding:.ascii),Data(text.utf8)==bytes
        else{throw Fault.encoding}
        guard text.utf8.contains(where:{(33...126).contains($0)}) else{throw Fault.empty}
        return text
    }
    static func initial(_ bytes:Data,requestedAdaptive:Bool=false)throws->View {
        let raw=try source(bytes)
        guard requestedAdaptive,let rows=try? adaptive(bytes) else{return .literal(raw)}
        return .adaptive(rows)
    }
    static func adaptive(_ bytes:Data)throws->[String] {
        _=try source(bytes)
        let raw=Array(bytes)
        // Require the entire simple-header contract; no default codepage inference.
        let header=Array("{\\rtf1\\ansi\\ansicpg1252\\uc1 ".utf8)
        guard raw.starts(with:header) else{throw Fault.unsupported}
        var i=header.count,depth=1,tokens=0
        var row="",rows:[String]=[]
        func isLetter(_ c:UInt8)->Bool {(65...90).contains(c)||(97...122).contains(c)}
        func isDigit(_ c:UInt8)->Bool {(48...57).contains(c)}
        func hex(_ c:UInt8)->UInt8? {
            if (48...57).contains(c){return c-48}
            if (65...70).contains(c){return c-55}
            if (97...102).contains(c){return c-87}
            return nil
        }
        func append(_ scalar:UnicodeScalar)throws {
            let n=scalar.value
            // No represented control, BOM, noncharacter, or bidi format injection.
            guard n>=32,!(127...159).contains(n),n != 0xfeff,n != 0xfffe,n != 0xffff,
                  !(0xfdd0...0xfdef).contains(n),!(0x2028...0x202e).contains(n),
                  !(0x2066...0x2069).contains(n),n != 0x061c,n != 0x200e,n != 0x200f
            else{throw Fault.unsupported}
            row.unicodeScalars.append(scalar)
        }
        func flush()throws {
            guard rows.count<rowCap else{throw Fault.bounds}
            rows.append(row);row=""
        }
        while i<raw.count {
            tokens+=1;guard tokens<=tokenCap else{throw Fault.bounds}
            let c=raw[i];i+=1
            if c==123 {depth+=1;guard depth<=depthCap else{throw Fault.bounds};continue}
            if c==125 {
                depth-=1
                if depth==0 {
                    guard raw[i...].allSatisfy({$0==10||$0==13||$0==32||$0==9}) else{throw Fault.malformed}
                    try flush()
                    guard rows.contains(where:{$0.unicodeScalars.contains(where:{!CharacterSet.whitespacesAndNewlines.contains($0)})})
                    else{throw Fault.empty}
                    return rows
                }
                continue
            }
            if c==10||c==13 {continue} // raw source line breaks are syntax, not text
            if c==9 {throw Fault.unsupported}
            if c != 92 {
                try append(UnicodeScalar(c));continue
            }
            guard i<raw.count else{throw Fault.malformed}
            let next=raw[i];i+=1
            if next==92||next==123||next==125 {
                try append(UnicodeScalar(next));continue
            }
            if next==126 {try append(UnicodeScalar(160));continue}
            if next==39 {
                // Explicitly accept printable ASCII hex only. High-byte codepage decoding is absent.
                guard i+1<raw.count,let a=hex(raw[i]),let b=hex(raw[i+1]) else{throw Fault.malformed}
                i+=2;let n=a*16+b
                guard (32...126).contains(n) else{throw Fault.unsupported}
                try append(UnicodeScalar(n));continue
            }
            guard isLetter(next) else{throw Fault.unsupported}
            let start=i-1
            while i<raw.count,isLetter(raw[i]) {i+=1;guard i-start<=24 else{throw Fault.bounds}}
            let word=String(decoding:raw[start..<i],as:UTF8.self)
            var neg=false
            if i<raw.count,raw[i]==45 {neg=true;i+=1}
            let digits=i
            while i<raw.count,isDigit(raw[i]) {i+=1;guard i-digits<=5 else{throw Fault.bounds}}
            guard !neg||i>digits else{throw Fault.malformed}
            let n:Int?
            if i>digits {
                guard let value=Int(String(decoding:raw[digits..<i],as:UTF8.self)) else{throw Fault.malformed}
                n=neg ? -value:value
            } else {n=nil}
            if i<raw.count,raw[i]==32 {i+=1} // one control-word separator
            switch word {
            case "par","line":
                guard n==nil else{throw Fault.unsupported};try flush()
            case "tab":
                guard n==nil else{throw Fault.unsupported};row.append("\t")
            case "b","i","ul":
                guard n==nil||n==0||n==1 else{throw Fault.unsupported}
            case "ulnone","plain","pard":
                guard n==nil else{throw Fault.unsupported}
            case "fs":
                guard let n,(2...288).contains(n) else{throw Fault.unsupported}
            case "u":
                guard let n,let v=Int16(exactly:n),i<raw.count,raw[i]==63,
                      let scalar=UnicodeScalar(UInt32(UInt16(bitPattern:v)))
                else{throw Fault.unsupported}
                i+=1 // exact uc1 literal '?' only; never skip arbitrary control syntax
                try append(scalar)
            default:
                // Never skip destinations, embedded content, binary or unknown controls:
                // an unsupported document keeps literal source; no partial adaptive result.
                throw Fault.unsupported
            }
        }
        throw Fault.malformed
    }
}
