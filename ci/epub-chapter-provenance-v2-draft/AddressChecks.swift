import Foundation

/// Supplemental native Swift fixture; old helper fails the canonical path
/// counterexample before any ZIP parser integration check.
@main struct AddressChecks {
    static func main() throws {
        let nfc = "café.xhtml", nfd = "cafe\u{301}.xhtml"
        precondition(nfc == nfd && !nfc.utf8.elementsEqual(nfd.utf8))
        let part = EPUBChapterProvenance.SpinePart(id: "chapter", path: "OPS/text/" + nfc,
            paragraphs: 0..<1, explicitlyChapter: true)
        func link(_ spelling: String) -> EPUBChapterProvenance.Link {
            .init(href: "../text/" + spelling, label: "原文")
        }
        precondition(EPUBChapterProvenance.map(navPath: "OPS/nav/toc.xhtml",
            links: [link(nfc)], parts: [part], paragraphCount: 1)?.chapters.count == 1)
        precondition(EPUBChapterProvenance.map(navPath: "OPS/nav/toc.xhtml",
            links: [link(nfd)], parts: [part], paragraphCount: 1) == nil)
        let other = EPUBChapterProvenance.SpinePart(id: "other", path: "OPS/text/" + nfd,
            paragraphs: 1..<2, explicitlyChapter: true)
        precondition(EPUBChapterProvenance.map(navPath: "OPS/nav/toc.xhtml",
            links: [link(nfc),link(nfd)], parts: [part,other], paragraphCount: 2) == nil)
        for base in ["/OPS/book.opf", "OPS//book.opf", "OPS/../book.opf", "OPS/a%20b.opf"] {
            precondition(EPUBChapterProvenance.resolve("nav/toc.xhtml", relativeTo: base) == nil)
        }

        let root = URL(fileURLWithPath: CommandLine.arguments[1], isDirectory: true)
        let expected = ["封面说明。", "第一章", "灯塔。 潮汐。",
                        String(repeating: "甲", count: 350),
                        String(repeating: "甲", count: 10) + "。", "第二章", "海风。"]
        for name in ["canonical-target-missing","canonical-target-other","duplicate-zip-source",
                     "duplicate-zip-nav","canonical-nav-missing","canonical-spine-missing","canonical-idref"] {
            let url = root.appendingPathComponent(name + ".epub")
            let book = try ImportedBook.openSnapshot(Data(contentsOf: url), named: url)
            precondition(book.paragraphs == expected, name)
            precondition(book.chapterProvenance == nil, name)
        }
        print("EPUB exact address regression checks passed")
    }
}
