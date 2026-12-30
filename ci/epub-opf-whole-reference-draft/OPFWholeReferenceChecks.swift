import Foundation
#if os(Linux)
import FoundationXML
#endif
enum ImportedBook { enum Failure:Error { case invalid } }

@main struct OPFWholeReferenceChecks {
    static let ns="http://www.idpf.org/2007/opf"
    static let item=#"<item id="a" href="a.xhtml"/>"#
    static let itemB=#"<item id="b" href="b.xhtml"/>"#
    static let itemN=#"<item id="n" href="nav.xhtml"/>"#
    static let a=#"<itemref idref="a"/>"#
    static let manifest="<manifest>"+item+itemB+itemN+"</manifest>"
    static func package(_ s:String)->String {
        "<package xmlns=\""+ns+"\" xmlns:x=\"urn:foreign\">"+s+"</package>"
    }
    static func spine(_ s:String)->String {"<spine>"+s+"</spine>"}
    static func exact(_ values:[String])->[Data] {values.map{Data($0.utf8)}}
    static func prior(_ xml:String,_ projected:[String])throws -> CandidateBookXML {
        let bytes=Data(xml.utf8),old=try CandidateBookXML(bytes),identity=try CandidateBookXML(bytes,strictManifestIdentity:true)
        guard exact(old.spine)==exact(projected),exact(identity.spine)==exact(projected),old.items==identity.items
        else{throw ImportedBook.Failure.invalid}
        return identity
    }
    static func positive(_ xml:String,_ projected:[String])throws {
        let p=try prior(xml,projected),next=try CandidateBookXML(Data(xml.utf8),strictOPFReferences:true)
        guard exact(next.spine)==exact(projected),next.items==p.items,
              next.spine.allSatisfy({next.spineHref(for:$0) != nil})
        else{throw ImportedBook.Failure.invalid}
    }
    static func negative(_ xml:String,_ projected:[String])throws {
        _=try prior(xml,projected)
        do {
            _=try CandidateBookXML(Data(xml.utf8),strictOPFReferences:true)
            fatalError("new structural mode admitted invalid projection")
        } catch ImportedBook.Failure.invalid {}
    }
    static func main()throws {
        guard CommandLine.arguments.count==2 else{throw ImportedBook.Failure.invalid}
        let dir=URL(fileURLWithPath:CommandLine.arguments[1],isDirectory:true)
        let opf=try Data(contentsOf:dir.appendingPathComponent("book.opf"))
        let old=try CandidateBookXML(opf),identity=try CandidateBookXML(opf,strictManifestIdentity:true),new=try CandidateBookXML(opf,strictOPFReferences:true)
        let first=try Data(contentsOf:dir.appendingPathComponent("a.xhtml")),second=try Data(contentsOf:dir.appendingPathComponent("b.xhtml"))
        let nav=try Data(contentsOf:dir.appendingPathComponent("nav.xhtml"))
        let expected=(1...16).map { i -> String in
            let n=String(format:"%02d",i)
            return "第"+n+"段潮汐回声：晨光照着石桥和木船，记录员沿着旧码头逐一核对标牌。远处的灯塔闪了一下，眼前的蓝色小旗在河风里轻轻摆动。这是合成阅读校验段"+n+"。"
        }
        for parsed in [old,identity,new] {
            guard exact(parsed.spine)==exact(["first","second"]),parsed.items["nav"]=="nav.xhtml",
                  parsed.language=="zh-CN",parsed.metadata["title"]==["潮汐回声"],parsed.metadata["creator"]==["合成校验"]
            else {throw ImportedBook.Failure.invalid}
            var rows=[String]()
            for id in parsed.spine {
                guard let href=parsed.spineHref(for:id),href=="a.xhtml" || href=="b.xhtml" else {throw ImportedBook.Failure.invalid}
                let content=try CandidateBookXML(href=="a.xhtml" ? first:second)
                rows.append(contentsOf:content.blocks)
            }
            guard exact(rows)==exact(expected),rows[7].hasPrefix("第08段潮汐回声：晨光照着石桥和木船，记录员沿着旧码头逐一核对标牌。"),
                  try CandidateBookXML(nav).blocks.isEmpty
            else {throw ImportedBook.Failure.invalid}
        }
        var count=1
        func yes(_ xml:String,_ rows:[String])throws {try positive(xml,rows);count+=1}
        func no(_ xml:String,_ rows:[String])throws {try negative(xml,rows);count+=1}
        try yes(package(manifest+spine(a)),["a"])
        try yes("<p:package xmlns:p=\""+ns+"\"><p:manifest><p:item id=\"a\" href=\"a.xhtml\"/></p:manifest><p:spine><p:itemref idref=\"a\"/></p:spine></p:package>",["a"])
        try yes(package(manifest+spine(a+#"<itemref idref="n" linear="no"/><itemref idref="b" linear="yes"/>"#)),["a","b"])
        try yes(package("<manifest>"+#"<item id="&#97;" href="a.xhtml"/>"#+"</manifest>"+spine(a)),["a"])
        // Exact hierarchy negatives from the peer review, plus ordering/namespace.
        try no("<root xmlns=\""+ns+"\">"+manifest+spine(a)+"</root>",["a"])
        try no(package("<manifest/>"+item+spine(a)),["a"])
        try no(package("<manifest><x:wrapper>"+item+"</x:wrapper></manifest>"+spine(a)),["a"])
        try no(package("<manifest xmlns=\"\">"+item+"</manifest>"+spine(a)),["a"])
        try no(package(manifest+spine(#"<x:itemref idref="a"/>"#)),["a"])
        try no(package("<manifest/>"+manifest+spine(a)),["a"])
        try no(package(manifest+"<spine/>"+spine(a)),["a"])
        try no(package(manifest+"<spine/>"+a),["a"])
        try no(package(manifest+"<spine/>"+#"<itemref linear="no" idref="a"/>"#),[])
        try no(package(spine(a)+manifest),["a"])
        try no(package("<manifest>"+#"<x:item id="a" href="a.xhtml"/>"#+"</manifest>"+spine(a)),["a"])
        // All decoded IDREFs, including nonlinear; prior default/projection unchanged.
        try no(package(manifest+spine(a+a+#"<itemref idref="b"/>"#)),["a","a","b"])
        try no(package(manifest+spine(#"<itemref idref="a" linear="no"/>"#+a)),["a"])
        try no(package(manifest+spine(a+#"<itemref idref="a" linear="no"/>"#)),["a"])
        try no(package(manifest+spine(#"<itemref idref="a" linear="no"/><itemref idref="a" linear="no"/>"#+#"<itemref idref="b"/>"#)),["b"])
        try no(package(manifest+spine(a+#"<itemref idref="absent" linear="no"/>"#)),["a"])
        try no(package(manifest+spine(a+#"<itemref linear="no"/>"#)),["a"])
        let unknown=package(manifest+spine(a+#"<itemref idref="absent"/>"#))
        try no(unknown,["a","absent"])
        guard try prior(unknown,["a","absent"]).spineHref(for:"absent")==nil else {throw ImportedBook.Failure.invalid}
        try no(package(manifest+spine(a+"<itemref/>")),["a"])
        let canonicalManifest="<manifest>"+#"<item id="é" href="a.xhtml"/>"#+itemB+"</manifest>"
        let alias="e\u{301}"
        try no(package(canonicalManifest+spine("<itemref idref=\""+alias+"\" linear=\"no\"/>"+#"<itemref idref="b"/>"#)),["b"])
        let linearAlias=package(canonicalManifest+spine("<itemref idref=\""+alias+"\"/>"))
        try no(linearAlias,[alias])
        guard try prior(linearAlias,[alias]).spineHref(for:alias)==nil else {throw ImportedBook.Failure.invalid}
        try no(package(manifest+spine(a+#"<itemref idref="&#97;"/>"#)),["a","a"])
        try no(package(manifest+spine(#"<itemref idref="a" linear="maybe"/>"#)),["a"])
        try no(package(manifest+spine(#"<itemref idref=""/>"#)),[""])
        try no(package("<manifest>"+#"<item id="a"/>"#+"</manifest>"+spine(a)),["a"])
        try no(package(manifest+"<spine/>"),[])
        try no(package(manifest+spine(a)+String(repeating:"<x:d>",count:64)+String(repeating:"</x:d>",count:64)),["a"])
        try no(package(manifest+spine(a)+"<!--"+String(repeating:"x",count:(2<<20))+"-->"),["a"])
        guard count==33 else{throw ImportedBook.Failure.invalid}
        print("DUO_OPF_WHOLE_REFERENCES SOURCE ONLY OK 33")
    }
}
