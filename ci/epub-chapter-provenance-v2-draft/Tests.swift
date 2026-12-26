import Foundation

@main struct Tests {
    static func main() throws {
        let root = URL(fileURLWithPath: CommandLine.arguments[1], isDirectory: true)
        func load(_ name: String) throws -> ImportedBook {
            let url = root.appendingPathComponent(name + ".epub")
            return try ImportedBook.openSnapshot(Data(contentsOf: url), named: url)
        }
        let good = try load("valid")
        let expected = ["封面说明。", "第一章", "灯塔。 潮汐。",
                        String(repeating: "甲", count: 350),
                        String(repeating: "甲", count: 10) + "。", "第二章", "海风。"]
        precondition(good.paragraphs == expected)
        let chapters = good.chapterProvenance!.chapters
        precondition(chapters.count == 2)
        precondition(chapters[0].path == "OPS/text/a.xhtml" && chapters[0].spineID == "a")
        precondition(chapters[0].label == "第一章" && chapters[0].paragraphs == 1..<5)
        precondition(chapters[1].paragraphs == 5..<7 && chapters[1].label == "第二章")
        for name in ["no-nav","fragment","external","duplicate-link","missing-chapter",
                     "wrong-order","duplicate-manifest","nested-toc","not-chapter","nested-chapter"] {
            let book = try load(name)
            precondition(book.paragraphs == expected, name)
            precondition(book.chapterProvenance == nil, name)
        }
        let repeated = try load("duplicate-spine")
        precondition(repeated.paragraphs == expected + Array(expected[1..<5]))
        precondition(repeated.chapterProvenance == nil)
        let file = try ImportedBook.open(root.appendingPathComponent("valid.epub"))
        precondition(file.paragraphs == expected && file.chapterProvenance == nil)
        let txt = try ImportedBook.openSnapshot(Data("第一章\n灯塔。".utf8),
                  named: root.appendingPathComponent("same.txt"))
        precondition(txt.paragraphs == ["第一章", "灯塔。"] && txt.chapterProvenance == nil)
        print("EPUB source chapter provenance checks passed")
    }
}
