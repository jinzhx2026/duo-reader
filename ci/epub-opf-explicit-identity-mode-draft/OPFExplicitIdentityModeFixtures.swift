import Foundation
#if os(Linux)
import FoundationXML
#endif

// Source-only fixture: concatenate actual stock BookXML renamed StockBookXML,
// exact selected candidate renamed CandidateBookXML, and a minimal Failure shim.
// No production caller invokes strict mode in this draft.
@main
struct OPFExplicitIdentityModeFixtures {
    static func item(_ foreign: Bool, _ id: String, _ href: String?) -> String {
        let tag = foreign ? "x:item" : "item"
        return "<" + tag + " id=\"" + id + "\"" + (href.map { " href=\"" + $0 + "\"" } ?? "") + "/>"
    }
    static func package(_ members: [String], idref: String = "chapter") -> Data {
        Data(("<package xmlns=\"http://www.idpf.org/2007/opf\" xmlns:x=\"urn:synthetic:foreign\"><manifest>" +
              members.joined() + "</manifest><spine><itemref idref=\"" + idref + "\"/></spine></package>").utf8)
    }
    static func same(_ bytes: Data, strict: Bool) throws {
        let old = try StockBookXML(bytes)
        let new = try CandidateBookXML(bytes, strictManifestIdentity: strict)
        precondition(old.items == new.items && old.spine == new.spine &&
                     old.language == new.language && old.metadata == new.metadata &&
                     old.blocks == new.blocks && old.modernCover == new.modernCover &&
                     old.legacyCover == new.legacyCover && old.package == new.package)
    }
    static func reject(_ bytes: Data) throws {
        try same(bytes, strict: false)
        let legacy = try CandidateBookXML(bytes)
        let old = try StockBookXML(bytes)
        precondition(legacy.items == old.items && legacy.spine == old.spine)
        do {
            _ = try CandidateBookXML(bytes, strictManifestIdentity: true)
            preconditionFailure("ambiguous OPF identity accepted")
        } catch ImportedBook.Failure.invalid {}
    }
    static func main() throws {
        for (first, second) in [
            ("chapter", "chapter"), ("e\u{0301}", "\u{00e9}")
        ] {
            for foreignFirst in [false, true] {
                try reject(package([item(foreignFirst, first, "a.xhtml"),
                                    item(!foreignFirst, second, "b.xhtml")], idref: first))
                try reject(package([item(foreignFirst, first, "same.xhtml"),
                                    item(!foreignFirst, second, "same.xhtml")], idref: first))
                try reject(package([item(foreignFirst, first, "a.xhtml"),
                                    item(!foreignFirst, second, nil)], idref: first))
            }
            try reject(package([item(false, first, "a.xhtml"), item(false, second, "b.xhtml")], idref: first))
        }
        try same(package([item(false, "chapter", "a.xhtml"), item(true, "other", "b.xhtml")]), strict: true)
        try same(package([item(true, "chapter", "a.xhtml"), item(false, "other", "b.xhtml")]), strict: true)
        // Pure foreign repeats preserve the old scope; no OPF ID participates.
        try same(package([item(true, "chapter", "a.xhtml"), item(true, "chapter", "b.xhtml")]), strict: true)
        let xhtml = Data("<html xmlns=\"http://www.w3.org/1999/xhtml\"><body><p>Alpha</p><p>Beta</p><item id=\"x\"/><item id=\"x\"/></body></html>".utf8)
        try same(xhtml, strict: false)
        try same(xhtml, strict: true)
        print("DUO_OPF_EXPLICIT_IDENTITY_MODE_SOURCE_FIXTURE_OK")
    }
}
