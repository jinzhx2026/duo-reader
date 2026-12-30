// App-free exact XML delegate comparison; appended to generated main.swift.
@main
struct OPFDuplicateManifestFixtures {
    static func check(_ value: Bool, _ label: String) {
        precondition(value, label)
    }
    static func package(_ first: String, _ second: String, _ firstHref: String, _ secondHref: String, opf: Bool = true) -> Data {
        let ns = opf ? "http://www.idpf.org/2007/opf" : "urn:synthetic:non-opf"
        return Data(("<package xmlns=\"" + ns + "\"><manifest><item id=\"" + first +
                     "\" href=\"" + firstHref + "\"/><item id=\"" + second + "\" href=\"" +
                     secondHref + "\"/></manifest><spine><itemref idref=\"" + first +
                     "\"/></spine></package>").utf8)
    }
    static func main() throws {
        check(CommandLine.arguments.count == 2, "fixture argument")
        let valid = try Data(contentsOf: URL(fileURLWithPath: CommandLine.arguments[1]))
        let old = try StockBookXML(valid), new = try CandidateBookXML(valid)
        check(old.items == new.items && new.items == ["first":"a.xhtml","second":"b.xhtml","nav":"nav.xhtml"]
              && old.spine == new.spine && new.spine == ["first","second"]
              && old.metadata == new.metadata && new.metadata["title"] == ["潮汐回声"]
              && new.metadata["creator"] == ["合成校验"] && old.language == new.language && new.language == "zh-CN", "valid donor")
        let cases = [
            (package("chapter","chapter","a.xhtml","b.xhtml"), "chapter", "b.xhtml"),
            (package("chapter","chapter","b.xhtml","a.xhtml"), "chapter", "a.xhtml"),
            (package("chapter","chapter","a.xhtml","a.xhtml"), "chapter", "a.xhtml"),
            (package("e\u{0301}","\u{00e9}","a.xhtml","b.xhtml"), "e\u{0301}", "b.xhtml")
        ]
        for (raw, key, overwritten) in cases {
            let prior = try StockBookXML(raw)
            check(prior.items.count == 1 && prior.items[key] == overwritten, "stock overwrite")
            do {
                _ = try CandidateBookXML(raw)
                preconditionFailure("ambiguous OPF accepted")
            } catch ImportedBook.Failure.invalid {}
        }
        let outside = package("chapter","chapter","a.xhtml","b.xhtml",opf:false)
        let outsideOld = try StockBookXML(outside), outsideNew = try CandidateBookXML(outside)
        check(outsideOld.items == outsideNew.items && outsideNew.items["chapter"] == "b.xhtml", "non-OPF unchanged")
        print("DUO_OPF_DUPLICATE_MANIFEST_SOURCE_FIXTURE_OK")
    }
}
