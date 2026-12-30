import Foundation
@main struct FB2MetadataBoundsChecks {
    enum Failure: Error { case refused }
    static func doc(_ genre:String,_ title:String,_ first:String="A",_ docID:String="i") -> Data {
        let m="<description><title-info><genre>"+genre+"</genre><author><first-name>"+first+"</first-name><last-name>B</last-name></author><book-title>"+title+"</book-title><lang>en</lang></title-info><document-info><author><first-name>C</first-name><last-name>D</last-name></author><date>2026</date><id>"+docID+"</id><version>1</version></document-info></description>"
        return Data(("<FictionBook xmlns=\""+LocalFB2Preview.namespace+"\">"+m+"<body><section><p>original e\u{0301}</p></section></body></FictionBook>").utf8)
    }
    static func accepts(_ raw:Data)throws {
        let got=try LocalFB2Preview.adaptive(raw)
        guard got.count==1,got[0].kind == .paragraph,got[0].depth==1,got[0].text.utf8.elementsEqual("original e\u{0301}".utf8) else {throw Failure.refused}
    }
    static func rejects(_ raw:Data)throws {
        do {_=try LocalFB2Preview.adaptive(raw);throw Failure.refused} catch is LocalFB2Preview.Fault {}
        guard LocalFB2Preview.initial(raw,requestedAdaptive:true) == .originalHeld else{throw Failure.refused}
    }
    static func main()throws {
        let exact=String(repeating:"\u{00e9}",count:2048)
        let escapes=String(repeating:"&amp;",count:4096)
        precondition(exact.utf8.count==4096 && escapes.utf8.count>4096)
        try accepts(doc(exact,exact,exact,exact))
        try rejects(doc(exact+"x","T"))
        try rejects(doc("g","T","A",exact+"x"))
        try accepts(doc("g",escapes))
        try rejects(doc("g",escapes+"x"))
        print("FB2_METADATA_DECODED_BOUNDS_ONLY_OK")
    }
}
