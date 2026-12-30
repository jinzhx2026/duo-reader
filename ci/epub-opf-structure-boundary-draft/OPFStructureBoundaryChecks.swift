import Foundation
#if os(Linux)
import FoundationXML
#endif

enum ImportedBook { enum Failure: Error { case invalid } }

@main struct OPFStructureBoundaryChecks {
    static let ns = "http://www.idpf.org/2007/opf"
    static let item = "<item id=\"a\" href=\"a.xhtml\"/>"
    static let ref = "<itemref idref=\"a\"/>"
    static func package(_ contents: String) -> String {
        "<package xmlns=\"" + ns + "\" xmlns:x=\"urn:foreign\">" + contents + "</package>"
    }
    static func prior(_ xml: String, expectedSpine: Int = 1) throws {
        let bytes = Data(xml.utf8)
        let old = try CandidateBookXML(bytes)
        let strict = try CandidateBookXML(bytes, strictManifestIdentity: true)
        for p in [old, strict] {
            precondition(p.items.count == 1 && p.spine.count == expectedSpine)
            if expectedSpine != 0 {
                precondition(p.spine[0].utf8.elementsEqual("a".utf8))
                precondition(p.spineHref(for: p.spine[0]) == "a.xhtml")
            }
        }
        precondition(old.items == strict.items && old.spine == strict.spine)
    }
    static func main() throws {
        let manifest = "<manifest>" + item + "</manifest>"
        let spine = "<spine>" + ref + "</spine>"
        // Future structural mode positive: valid exact hierarchy and prefix alias.
        try prior(package(manifest + spine))
        try prior("<p:package xmlns:p=\"" + ns + "\"><p:manifest><p:item id=\"a\" href=\"a.xhtml\"/></p:manifest><p:spine><p:itemref idref=\"a\"/></p:spine></p:package>")
        // These witness current scope only: future structural mode must reject.
        try prior("<root xmlns=\"" + ns + "\">" + manifest + spine + "</root>")
        try prior(package("<manifest/>" + item + spine))
        try prior(package("<manifest><x:wrapper>" + item + "</x:wrapper></manifest>" + spine))
        try prior(package("<manifest xmlns=\"\">" + item + "</manifest>" + spine))
        try prior(package(manifest + "<spine><x:itemref idref=\"a\"/></spine>"))
        try prior(package("<manifest/>" + manifest + spine))
        try prior(package(manifest + "<spine/>" + spine))
        try prior(package(manifest + "<spine/>" + ref))
        // Even nonreading references must obey structure; prior parser discards this.
        try prior(package(manifest + "<spine/><itemref linear=\"no\" idref=\"a\"/>"), expectedSpine: 0)
        print("OPF_STRUCTURE_PRIOR_SCOPE_ONLY_OK")
    }
}
