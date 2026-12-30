import Foundation
@main struct FB2ExactBoundsChecks {
    enum Failure: Error { case refused }
    static func require(_ ok: Bool) throws { guard ok else { throw Failure.refused } }
    static func doc(_ sections: String) -> Data {
        let m = "<description><title-info><genre>g</genre><author><first-name>A</first-name><last-name>B</last-name></author><book-title>T</book-title><lang>en</lang></title-info><document-info><author><first-name>A</first-name><last-name>B</last-name></author><date>2026</date><id>i</id><version>1</version></document-info></description>"
        return Data(("<FictionBook xmlns=\""+LocalFB2Preview.namespace+"\">"+m+"<body>"+sections+"</body></FictionBook>").utf8)
    }
    static func rows(_ bytes: Data, _ expected: [LocalFB2Preview.Row]) throws {
        let got = try LocalFB2Preview.adaptive(bytes)
        try require(got.count == expected.count)
        for (a,b) in zip(got,expected) { try require(a.kind==b.kind && a.depth==b.depth && a.text.utf8.elementsEqual(b.text.utf8)) }
    }
    static func rejects(_ bytes: Data) throws {
        do { _ = try LocalFB2Preview.adaptive(bytes); throw Failure.refused }
        catch is LocalFB2Preview.Fault { }
        try require(LocalFB2Preview.initial(bytes,requestedAdaptive:true) == .originalHeld)
    }
    static func main() throws {
        let nfc="\u{00e9}", nfd="e\u{0301}"
        try require(nfc==nfd && !nfc.utf8.elementsEqual(nfd.utf8))
        let exact=doc("<section><p>"+nfc+"</p><p>e<emphasis>\u{0301}</emphasis></p><p><strong>"+nfc+"</strong>"+nfd+" &amp;lt; &lt; &gt; &quot; &apos;</p></section>")
        try rows(exact,[.init(kind:.paragraph,depth:1,text:nfc),.init(kind:.paragraph,depth:1,text:nfd),.init(kind:.paragraph,depth:1,text:nfc+nfd+" &lt; < > \" '")])
        let row=String(repeating:nfc,count:1<<17)
        let p="<p>"+row+"</p>"
        try require(row.utf8.count == 256<<10)
        try rows(doc("<section>"+p+"</section>"),[.init(kind:.paragraph,depth:1,text:row)])
        try rejects(doc("<section><p>"+row+"x</p></section>"))
        let eight=String(repeating:p,count:8)
        try rows(doc("<section>"+eight+"</section>"),Array(repeating:.init(kind:.paragraph,depth:1,text:row),count:8))
        try rejects(doc("<section>"+eight+"<p>x</p></section>"))
        let open="<section>",close="</section>"
        try rows(doc(String(repeating:open,count:29)+"<p>x</p>"+String(repeating:close,count:29)),[.init(kind:.paragraph,depth:29,text:"x")])
        try rejects(doc(String(repeating:open,count:30)+"<p>x</p>"+String(repeating:close,count:30)))
        let blanks=String(repeating:"<empty-line/>",count:19_999)
        try rows(doc(open+blanks+"<p>x</p>"+close),Array(repeating:.init(kind:.blank,depth:1,text:""),count:19_999)+[.init(kind:.paragraph,depth:1,text:"x")])
        try rejects(doc(open+blanks+"<empty-line/><p>x</p>"+close))
        print("FB2_EXACT_ADAPTIVE_BOUNDS_ONLY_OK")
    }
}
