import Foundation
#if os(Linux)
import FoundationXML
#endif
enum ImportedBook { enum Failure: Error { case invalid } }

@main struct OPFResourceIdentityChecks {
    static func check(_ b: String, expected: String, same: Bool) throws {
        let xml = "<package xmlns=\"http://www.idpf.org/2007/opf\"><manifest><item id=\"a\" href=\"a.xhtml\"/><item id=\"b\" href=\"" + b + "\"/></manifest><spine><itemref idref=\"a\"/><itemref idref=\"b\"/></spine></package>"
        let raw = Data(xml.utf8)
        let old = try CandidateBookXML(raw)
        let identity = try CandidateBookXML(raw, strictManifestIdentity: true)
        let whole = try CandidateBookXML(raw, strictOPFReferences: true)
        for p in [old, identity, whole] {
            guard p.spine.map({ Data($0.utf8) }) == [Data("a".utf8), Data("b".utf8)], p.items.count == 2,
                  let first = p.spineHref(for: "a"), let second = p.spineHref(for: "b"),
                  first.utf8.elementsEqual("a.xhtml".utf8), second.utf8.elementsEqual(expected.utf8),
                  first.utf8.elementsEqual(second.utf8) == same
            else { throw ImportedBook.Failure.invalid }
        }
    }
    static func main() throws {
        try check("a.xhtml", expected: "a.xhtml", same: true)
        try check("&#97;.xhtml", expected: "a.xhtml", same: true)
        try check("b.xhtml", expected: "b.xhtml", same: false)
        try check("./a.xhtml", expected: "./a.xhtml", same: false)
        print("OPF_RESOURCE_IDENTITY_PRIOR_SCOPE_ONLY_OK")
    }
}
