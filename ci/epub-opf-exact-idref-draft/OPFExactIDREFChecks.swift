import Foundation
#if os(Linux)
import FoundationXML
#endif

// Only the non-public error referenced by the extracted actual XML class.
enum ImportedBook {
    enum Failure: Error { case invalid }
}

@main struct OPFExactIDREFChecks {
    static func check(_ id: String, _ ref: String, legacy: String?, strict: String?) throws {
        let raw = Data(("<package xmlns=\"http://www.idpf.org/2007/opf\"><manifest><item id=\"" + id + "\" href=\"a.xhtml\"/></manifest><spine><itemref idref=\"" + ref + "\"/></spine></package>").utf8)
        let old = try CandidateBookXML(raw)
        let new = try CandidateBookXML(raw, strictManifestIdentity: true)
        for parsed in [old, new] {
            precondition(parsed.items.count == 1 && parsed.spine.count == 1)
            precondition(parsed.items.keys.first!.utf8.elementsEqual(id.utf8))
            precondition(parsed.spine[0].utf8.elementsEqual(ref.utf8))
        }
        precondition(old.spineHref(for: old.spine[0]) == legacy)
        precondition(new.spineHref(for: new.spine[0]) == strict)
    }
    static func main() throws {
        let nfc = "caf\u{e9}", nfd = "cafe\u{301}"
        precondition(nfc == nfd && !nfc.utf8.elementsEqual(nfd.utf8))
        try check("chapter", "chapter", legacy: "a.xhtml", strict: "a.xhtml")
        try check(nfc, nfc, legacy: "a.xhtml", strict: "a.xhtml")
        try check(nfd, nfd, legacy: "a.xhtml", strict: "a.xhtml")
        try check(nfc, nfd, legacy: "a.xhtml", strict: nil)
        try check(nfd, nfc, legacy: "a.xhtml", strict: nil)
        try check("chapter", "missing", legacy: nil, strict: nil)
        print("DUO_OPF_EXACT_IDREF_SOURCE_ONLY_OK")
    }
}
