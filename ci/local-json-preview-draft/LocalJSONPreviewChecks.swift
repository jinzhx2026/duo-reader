import Foundation

@main enum LocalJSONPreviewChecks {
    static func main() throws {
        var count=0
        func check(_ result: @autoclosure ()throws -> Bool) throws {
            guard try result() else {throw LocalJSONPreview.Failure.invalid}
            count+=1
        }
        func data(_ s:String)->Data {Data(s.utf8)}
        func literal(_ s:String)throws -> Bool {
            guard case .source(let text)=try LocalJSONPreview.prepare(data(s)) else{return false}
            return data(text)==data(s)
        }
        func tokenRows(_ s:String)throws -> [LocalJSONPreview.Row] {
            guard case .adaptive(let rows)=try LocalJSONPreview.prepare(data(s),mode:.adaptive)
            else {throw LocalJSONPreview.Failure.invalid}
            return rows
        }
        func fallback(_ s:String)throws -> Bool {
            guard case .source(let text)=try LocalJSONPreview.initial(data(s),adaptive:true)
            else{return false};return data(text)==data(s)
        }
        func rejects(_ d:Data,_ mode:LocalJSONPreview.Mode = .source)throws -> Bool {
            do {_ = try LocalJSONPreview.prepare(d,mode:mode);return false}
            catch is LocalJSONPreview.Failure {return true}
        }
        let first="\u{FEFF}"+#"{"title":"河湾","n":9007199254740993123456789,"rate":-0.0100E+8000,"children":[true,false,null,{},[]],"literal":"https://example.invalid/a"}"#+"\r\n"
        let second = #"{"escaped":"\uD83D\uDE80\n\/","formula":"=SUM(A1:A2)","literal":"<script>","nested":{"n":1}}"#
        guard CommandLine.arguments.count==3 else {throw LocalJSONPreview.Failure.invalid}
        let originalA=try Data(contentsOf: URL(fileURLWithPath:CommandLine.arguments[1]))
        let originalB=try Data(contentsOf: URL(fileURLWithPath:CommandLine.arguments[2]))
        guard originalA==data(first),originalB==data(second) else {throw LocalJSONPreview.Failure.invalid}
        try check(literal(first));try check(literal(second))
        try check(LocalJSONPreview.initial(originalA,adaptive:nil) == .source(first))
        try check(LocalJSONPreview.initial(originalB,adaptive:false) == .source(second))
        let rows=try tokenRows(first),other=try tokenRows(second)
        try check(rows.filter{$0.kind == .number}.map{$0.lexeme} == ["9007199254740993123456789","-0.0100E+8000"])
        try check(rows.filter{$0.kind == .literal}.map{$0.lexeme} == ["true","false","null"])
        try check(rows.filter{$0.kind == .key}.map{$0.lexeme} == [#""title""#,#""n""#,#""rate""#,#""children""#,#""literal""#])
        try check(rows.first?.indent == 0 && rows.last?.indent == 0 && rows.contains{$0.indent == 2})
        try check(rows.contains{$0.lexeme == #""https://example.invalid/a""#})
        try check(other.contains{$0.lexeme == #""\uD83D\uDE80\n\/""#})
        try check(other.contains{$0.lexeme == #""=SUM(A1:A2)""#} && other.contains{$0.lexeme == #""<script>""#})
        try check(other.map{$0.lexeme}.joined() == second)
        try check(tokenRows(#"{"a":1,"b":{"a":2}}"#).count == 13)
        try check(tokenRows(" -0 ").map{$0.lexeme} == ["-0"])
        try check(tokenRows(#""\u0000""#).map{$0.lexeme} == [#""\u0000""#])
        let bad=[
          #"{"a":1,"a":2}"#,#"{"a":1,"\u0061":2}"#,#"{"é":1,"e\u0301":2}"#,
          #"{"a":01}"#,"1.","1e+","-","truefalse","[1,]","{\"a\":1,}","{a:1}",
          #""\uD800""#,#""\uDC00""#,#""\uD800\u0041""#,#""\uZZZZ""#,#""\q""#,
          "\"raw\nline\"","/*comment*/{}","{}[]","{\"x\":NaN}","Infinity","{\"x\":+1}"
        ]
        for s in bad {try check(rejects(data(s),.adaptive));try check(fallback(s))}
        try check(rejects(Data([0xC0,0xAF])))
        try check(rejects(data("x\u{0}")))
        try check(rejects(data("\u{FEFF} \r\n")))
        try check(rejects(Data()))
        try check(rejects(Data(repeating:97,count:LocalJSONPreview.maxBytes+1)))
        let goodDepth=String(repeating:"[",count:24)+"0"+String(repeating:"]",count:24)
        let badDepth="["+goodDepth+"]"
        try check(tokenRows(goodDepth).count == 49)
        try check(fallback(badDepth))
        try check(fallback("\""+String(repeating:"a",count:LocalJSONPreview.maxTokenBytes)+"\""))
        let many="["+Array(repeating:"0",count:10_001).joined(separator:",")+"]"
        try check(fallback(many))
        let afterA=try Data(contentsOf:URL(fileURLWithPath:CommandLine.arguments[1]))
        let afterB=try Data(contentsOf:URL(fileURLWithPath:CommandLine.arguments[2]))
        try check(afterA==originalA && afterB==originalB)
        guard count==69 else {throw LocalJSONPreview.Failure.invalid}
        print("LOCAL JSON LITERAL OPT-IN CHECKS OK 69")
    }
}
