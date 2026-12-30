import Foundation

// Synthetic read-only fixtures, no formula evaluator or spreadsheet output.
@main
struct LocalDelimitedPreviewChecks {
    static func main() throws {
        let args=CommandLine.arguments
        precondition(args.count==2)
        let root=URL(fileURLWithPath:args[1],isDirectory:true)
        let csv=try Data(contentsOf:root.appendingPathComponent("sample.csv"))
        let tsv=try Data(contentsOf:root.appendingPathComponent("sample.tsv"))
        let beforeCSV=csv,beforeTSV=tsv
        var cases=0
        func checked(_ ok:Bool){precondition(ok);cases+=1}
        func d(_ text:String)->Data{Data(text.utf8)}
        func source(_ bytes:Data,_ view:LocalDelimitedPreview.ViewData)->Bool {
            guard case .source(let text)=view else{return false}
            return text.utf8.elementsEqual(bytes)
        }
        func table(_ bytes:Data,_ format:LocalDelimitedPreview.Format,_ rows:[[String]])throws {
            let actual=try LocalDelimitedPreview.prepare(bytes,format:format,mode:.adaptive)
            checked(actual == .adaptive(.init(format:format,rows:rows)))
        }
        func reject(_ text:Data,_ format:LocalDelimitedPreview.Format,_ mode:LocalDelimitedPreview.Mode,_ error:LocalDelimitedPreview.Failure) {
            do {_=try LocalDelimitedPreview.prepare(text,format:format,mode:mode);fatalError("unexpected success")}
            catch let actual as LocalDelimitedPreview.Failure {checked(actual==error)}
            catch {fatalError("unexpected error")}
        }
        checked(source(csv,try LocalDelimitedPreview.prepare(csv,format:.csv)))
        try table(csv,.csv,[["Name","Value","Note"],["Alpha, one","=1+1","quote \"x\""],["Beta","line\r\nbreak","@plain"]])
        checked(source(tsv,try LocalDelimitedPreview.prepare(tsv,format:.tsv)))
        try table(tsv,.tsv,[["Name","Value"],["Alpha\tone","+SUM(1,2)"],["Beta","line\nbreak"]])
        checked(source(csv,try LocalDelimitedPreview.initial(csv,format:.csv,adaptive:nil)))
        let malformed=d("a,\"unclosed")
        checked(source(malformed,try LocalDelimitedPreview.initial(malformed,format:.csv,adaptive:true)))
        reject(malformed,.csv,.adaptive,.malformed)
        reject(d("a,b\"x"),.csv,.adaptive,.malformed)
        reject(d("\"a\" ,b"),.csv,.adaptive,.malformed)
        reject(d("a,b\rc,d"),.csv,.adaptive,.malformed)
        reject(d("a,b\nc"),.csv,.adaptive,.malformed)
        try table(d("a,b,\n,,"),.csv,[["a","b",""],["","",""]])
        try table(d("a,b\r\n"),.csv,[["a","b"]])
        try table(d("a\tb"),.csv,[["a\tb"]])
        try table(d("a\tb"),.tsv,[["a","b"]])
        reject(d(",,"),.csv,.adaptive,.empty)
        reject(Data([65,0,66]),.csv,.source,.invalid)
        reject(Data([0xc3,0x28]),.tsv,.source,.invalid)
        reject(d("\u{FEFF} \r\n\t"),.tsv,.source,.empty)
        reject(Data(repeating:65,count:(1<<20)+1),.csv,.source,.bounds)
        try table(d(String(repeating:"x",count:65536)),.csv,[[String(repeating:"x",count:65536)]])
        reject(d(String(repeating:"x",count:65537)),.csv,.adaptive,.bounds)
        reject(d(String(repeating:"x\n",count:10_001)),.csv,.adaptive,.bounds)
        reject(d(Array(repeating:"x",count:129).joined(separator:",")),.csv,.adaptive,.bounds)
        let wide=Array(repeating:"x",count:101).joined(separator:",")+"\n"
        reject(d(String(repeating:wide,count:991)),.csv,.adaptive,.bounds)
        try table(d("=1,+2,-3,@x,https://example.invalid"),.csv,[["=1","+2","-3","@x","https://example.invalid"]])
        try table(d("\"a\rb\",c"),.csv,[["a\rb","c"]])
        try table(d("\"\"\"\",x"),.csv,[["\"","x"]])
        reject(d("a\t\"b\"x"),.tsv,.adaptive,.malformed)
        let tooMany=d(String(repeating:"x\n",count:10_001))
        checked(source(tooMany,try LocalDelimitedPreview.initial(tooMany,format:.csv,adaptive:true)))
        try table(d("字,e\u{0301},👩‍🚀"),.csv,[["字","e\u{0301}","👩‍🚀"]])
        try table(d("a,b\r\nc,d\ne,f"),.csv,[["a","b"],["c","d"],["e","f"]])
        try table(d("\u{FEFF}x,\u{FEFF}y"),.csv,[["x","\u{FEFF}y"]])
        let control=d("a,\u{0001}b")
        checked(source(control,try LocalDelimitedPreview.prepare(control,format:.csv)))
        reject(control,.csv,.adaptive,.invalid)
        let afterCSV=try Data(contentsOf:root.appendingPathComponent("sample.csv"))
        let afterTSV=try Data(contentsOf:root.appendingPathComponent("sample.tsv"))
        precondition(afterCSV==beforeCSV && afterTSV==beforeTSV)
        precondition(cases==35)
        print("LOCAL DELIMITED SOURCE ADAPTIVE SYNTHETIC OK 35")
    }
}
