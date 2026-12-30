import Foundation

@main struct LocalRTFPreviewChecks {
    enum Failure:Error {case refused}
    static func main()throws {
        let args=CommandLine.arguments
        guard args.count==2 else{throw Failure.refused}
        let root=URL(fileURLWithPath:args[1],isDirectory:true)
        let valid=try Data(contentsOf:root.appendingPathComponent("plain.rtf"))
        let hostile=try Data(contentsOf:root.appendingPathComponent("unsupported.rtf"))
        let h="{\\rtf1\\ansi\\ansicpg1252\\uc1 "
        let expected=["标题 {A} \\","line\tB","Visible A B"]
        var checks=0
        func check(_ ok:Bool)throws {guard ok else{throw Failure.refused};checks+=1}
        func doc(_ body:String)->Data {Data((h+body+"}").utf8)}
        func failed(_ body:String,_ fault:LocalRTFPreview.Fault)throws {
            let raw=doc(body)
            do {_=try LocalRTFPreview.adaptive(raw);throw Failure.refused}
            catch let e as LocalRTFPreview.Fault {try check(e==fault)}
        }
        func badSource(_ raw:Data,_ fault:LocalRTFPreview.Fault)throws {
            do {_=try LocalRTFPreview.source(raw);throw Failure.refused}
            catch let e as LocalRTFPreview.Fault {try check(e==fault)}
        }
        let validLiteral=String(decoding:valid,as:UTF8.self)
        let hostileLiteral=String(decoding:hostile,as:UTF8.self)
        try check(try LocalRTFPreview.source(valid)==validLiteral && Data(validLiteral.utf8)==valid)
        try check(try LocalRTFPreview.initial(valid) == .literal(validLiteral))
        try check(try LocalRTFPreview.initial(valid,requestedAdaptive:true) == .adaptive(expected))
        try check(try LocalRTFPreview.adaptive(valid)==expected)
        try check(try LocalRTFPreview.initial(hostile) == .literal(hostileLiteral))
        try check(try LocalRTFPreview.initial(hostile,requestedAdaptive:true) == .literal(hostileLiteral))
        do {_=try LocalRTFPreview.adaptive(hostile);throw Failure.refused}
        catch let e as LocalRTFPreview.Fault {try check(e == .unsupported)}
        try check(try LocalRTFPreview.adaptive(doc("plain\\par next\\line last"))==["plain","next","last"])
        try check(try LocalRTFPreview.adaptive(doc("{\\b A}{\\i0 B}\\ul C\\ulnone D"))==["ABCD"])
        try check(try LocalRTFPreview.adaptive(doc("\\u233?\\u20013?"))==["é中"])
        try check(try LocalRTFPreview.adaptive(doc("one\r\ntwo"))==["onetwo"])
        try check(try LocalRTFPreview.adaptive(doc("\\'41\\{\\}\\\\\\~"))==["A{}\\ "])
        try check(try LocalRTFPreview.adaptive(doc("\\fs24\\plain A\\pard B"))==["AB"])
        try check(try LocalRTFPreview.adaptive(doc("x{y{z}}"))==["xyz"])
        try failed("\\u-10179?",.unsupported)
        try failed("\\u65!",.unsupported)
        try failed("\\u65535?",.unsupported)
        try failed("\\u0?",.unsupported)
        try failed("\\u-257?",.unsupported) // FEFF
        try failed("\\u8238?",.unsupported) // bidi override
        try failed("\\u8232?",.unsupported) // raw Unicode line separator is not a row control
        try failed("\\'e9",.unsupported)
        try failed("\\'4g",.malformed)
        try failed("\\bin4 XXXX",.unsupported)
        try failed("{\\*\\unknown hidden}visible",.unsupported)
        try failed("{\\fonttbl{\\f0 Times;}}text",.unsupported)
        try failed("{\\pict 1234}text",.unsupported)
        try failed("{\\object embedded}text",.unsupported)
        try failed("{\\field{\\*\\fldinst INCLUDETEXT local.rtf}{\\fldrslt shown}}",.unsupported)
        try failed("\\v hidden",.unsupported)
        try failed("\\uc0\\u65",.unsupported)
        try failed("\\par1 x",.unsupported)
        try failed("\\fs999 x",.unsupported)
        try failed("\\i- x",.malformed)
        try failed("\\b123456 x",.bounds)
        try failed(String(repeating:"{",count:32)+"x"+String(repeating:"}",count:32),.bounds)
        try failed(String(repeating:"\\par ",count:20_001)+"x",.bounds)
        try failed(String(repeating:"x",count:100_001),.bounds)
        try failed("  ",.empty)
        try failed("x}junk",.malformed)
        do {_=try LocalRTFPreview.adaptive(Data((h+"unterminated").utf8));throw Failure.refused}
        catch let e as LocalRTFPreview.Fault {try check(e == .malformed)}
        let wrongHeader=Data("{\\rtf1\\ansi text}".utf8)
        try check(try LocalRTFPreview.initial(wrongHeader,requestedAdaptive:true) == .literal(String(decoding:wrongHeader,as:UTF8.self)))
        try badSource(Data(),.empty)
        try badSource(Data(" \r\n\t".utf8),.empty)
        try badSource(Data([0]),.encoding)
        try badSource(Data([0x80]),.encoding)
        try badSource(Data([0xef,0xbb,0xbf]),.encoding)
        try badSource(Data(repeating:65,count:LocalRTFPreview.byteCap+1),.oversized)
        try check(try Data(contentsOf:root.appendingPathComponent("plain.rtf"))==valid)
        try check(try Data(contentsOf:root.appendingPathComponent("unsupported.rtf"))==hostile)
        guard checks==50 else{throw Failure.refused}
        print("LOCAL RTF SOURCE ADAPTIVE SYNTHETIC OK 50")
    }
}
