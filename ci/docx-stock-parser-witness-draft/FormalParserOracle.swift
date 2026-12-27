// Future parser-only client; use untouched ImportedBook.swift from exact 1cede001.
import Foundation

@main struct FormalParserOracle {
    struct Contract: Decodable {
        let expectedFormalRow, expectedParagraphCount: Int
        let text: String
        let a, b, separateLineBreak: [Int]
    }
    private static func require(_ ok: @autoclosure () -> Bool) {
        precondition(ok(), "formal parser witness contract mismatch")
    }
    static func main() throws {
        let args = CommandLine.arguments
        require(args.count == 4)
        let archive = URL(fileURLWithPath: args[1])
        let before = URL(fileURLWithPath: args[2])
        let f = try JSONDecoder().decode(Contract.self, from: Data(contentsOf: URL(fileURLWithPath: args[3])))
        let current = try ImportedBook.open(archive)
        let old = try ImportedBook.open(before)
        let currentRows = current.paragraphs.map { Array($0.utf8) }
        let oldRows = old.paragraphs.map { Array($0.utf8) }
        let target = Array(f.text.utf8)
        require(f.expectedFormalRow == 10 && f.expectedParagraphCount == 29)
        require(currentRows.count == f.expectedParagraphCount && oldRows.count == currentRows.count)
        require(currentRows[f.expectedFormalRow] == target)
        require(currentRows.indices.filter { currentRows[$0] == target } == [f.expectedFormalRow])
        require(currentRows.indices.filter { currentRows[$0] != oldRows[$0] } == [f.expectedFormalRow])
        require(current.wordHeadings == old.wordHeadings && current.wordHeadings[f.expectedFormalRow] == nil)
        require(f.a == [0, 1178] && f.b == [1179, 2604] && f.separateLineBreak == [1178, 1179] && target.count == 2604)
        require(target[1178] == 10)
        require(target[0..<1178].starts(with: "甲句灯塔收卷".utf8))
        require(target[1179..<2604].starts(with: "乙句潮汐开卷".utf8))
        print("FORMAL DOCX PARSER UNIQUE ROW 10 OK")
    }
}
