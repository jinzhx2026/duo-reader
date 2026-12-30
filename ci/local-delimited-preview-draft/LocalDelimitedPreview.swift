import Foundation

// Dormant local CSV/TSV preview. Non-executing, no spreadsheet engine or IO.
enum LocalDelimitedPreview {
    static let maxBytes = 1 << 20
    static let maxRows = 10_000
    static let maxColumns = 128
    static let maxCells = 100_000
    static let maxCellBytes = 64 << 10
    enum Format:Equatable {
        case csv, tsv
        fileprivate var separator:UInt8 { self == .csv ? 44 : 9 }
    }
    enum Failure:Error,Equatable { case bounds, invalid, empty, malformed }
    enum Mode:Equatable { case source, adaptive }
    struct Table:Equatable { let format:Format;let rows:[[String]] }
    enum ViewData:Equatable { case source(String);case adaptive(Table) }

    static func prepare(_ bytes:Data,format:Format,mode:Mode = .source)throws -> ViewData {
        guard !bytes.isEmpty,bytes.count<=maxBytes else {throw Failure.bounds}
        let original=String(decoding:bytes,as:UTF8.self)
        guard original.utf8.elementsEqual(bytes),
              !original.unicodeScalars.contains(where:{$0.value==0}) else {throw Failure.invalid}
        guard original.unicodeScalars.contains(where:{
            !CharacterSet.whitespacesAndNewlines.contains($0) && $0.value != 0xFEFF
        }) else {throw Failure.empty}
        if mode == .source {return .source(original)}
        let adaptive=original.replacingOccurrences(of:"\u{FEFF}",with:"",options:[.anchored,.literal])
        guard !adaptive.unicodeScalars.contains(where:{
            ($0.value < 32 && $0.value != 9 && $0.value != 10 && $0.value != 13) || $0.value == 127
        }) else {throw Failure.invalid}
        var parser=Parser(bytes:Array(adaptive.utf8),separator:format.separator)
        return .adaptive(Table(format:format,rows:try parser.parse()))
    }
    static func initial(_ bytes:Data,format:Format,adaptive:Bool?)throws -> ViewData {
        let original=try prepare(bytes,format:format)
        guard adaptive == true else{return original}
        return (try? prepare(bytes,format:format,mode:.adaptive)) ?? original
    }

    private struct Parser {
        enum State:Equatable { case start,unquoted,quoted,afterQuote }
        let bytes:[UInt8]
        let separator:UInt8
        var state:State = .start
        var index=0
        var cell=[UInt8]()
        var row=[String]()
        var rows=[[String]]()
        var width:Int?
        var totalCells=0
        var pending=false
        var meaningful=false
        mutating func parse()throws -> [[String]] {
            while index<bytes.count {
                let c=bytes[index]
                switch state {
                case .quoted:
                    if c==34 {
                        if index+1<bytes.count,bytes[index+1]==34 {
                            try append(34);index+=2
                        } else {state = .afterQuote;index+=1}
                    } else {try append(c);index+=1}
                case .start,.unquoted,.afterQuote:
                    if c==separator {
                        try finishCell()
                        state = .start;pending=true;index+=1
                    } else if c==10 || c==13 {
                        // Strict record boundary: LF or CRLF, no lone CR.
                        if c==13 {
                            guard index+1<bytes.count,bytes[index+1]==10 else {throw Failure.malformed}
                            index+=2
                        } else {index+=1}
                        try finishRow()
                    } else if c==34 {
                        guard state == .start else {throw Failure.malformed}
                        pending=true;state = .quoted;index+=1
                    } else {
                        guard state != .afterQuote else {throw Failure.malformed}
                        try append(c);pending=true;state = .unquoted;index+=1
                    }
                }
            }
            guard state != .quoted else {throw Failure.malformed}
            if pending || !row.isEmpty || !cell.isEmpty {try finishRow()}
            guard !rows.isEmpty,meaningful else {throw Failure.empty}
            return rows
        }
        mutating func append(_ byte:UInt8)throws {
            guard cell.count<LocalDelimitedPreview.maxCellBytes else {throw Failure.bounds}
            cell.append(byte)
        }
        mutating func finishCell()throws {
            guard row.count<LocalDelimitedPreview.maxColumns,totalCells<LocalDelimitedPreview.maxCells
            else {throw Failure.bounds}
            let value=String(decoding:cell,as:UTF8.self)
            // ASCII delimiter/quotes preserve UTF8 boundaries. Fail closed if violated.
            guard value.utf8.elementsEqual(cell) else {throw Failure.invalid}
            row.append(value);totalCells+=1
            if value.unicodeScalars.contains(where:{
                !CharacterSet.whitespacesAndNewlines.contains($0) && $0.value != 0xFEFF
            }) {meaningful=true}
            cell.removeAll(keepingCapacity:true)
        }
        mutating func finishRow()throws {
            try finishCell()
            guard rows.count<LocalDelimitedPreview.maxRows else {throw Failure.bounds}
            if let width {
                guard width==row.count else {throw Failure.malformed}
            } else {width=row.count}
            rows.append(row);row=[]
            pending=false;state = .start
        }
    }
}
