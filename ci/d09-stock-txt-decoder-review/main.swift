import Foundation

@main enum ExactExcerptFixture {
    static func main() throws {
        let url = URL(fileURLWithPath: "/nonexistent/stock-txt-excerpt-synthetic.txt")
        func expect(_ data: Data, _ expected: StockTXTExcerpt.Failure) throws {
            do {
                _ = try StockTXTExcerpt.read(url, snapshot: data)
                preconditionFailure("rejection expected")
            } catch let failure as StockTXTExcerpt.Failure {
                switch (failure, expected) {
                case (.invalid,.invalid), (.empty,.empty): break
                default: preconditionFailure("wrong first divergence")
                }
            }
        }
        try expect(Data([0x41,0xc3,0x28,0x0a]),.invalid)
        try expect(Data(" \t\r\n \n".utf8),.empty)
        try expect(Data("\u{00A0}\u{2003}\u{3000}\u{2028}\n".utf8),.empty)
        let literalReplacement = try StockTXTExcerpt.read(url, snapshot: Data("A\u{FFFD}(".utf8))
        precondition(literalReplacement == ["A\u{FFFD}("])
        let utf16BOM = try StockTXTExcerpt.read(url, snapshot: Data([0xff,0xfe,0x41,0x00]))
        precondition(utf16BOM == ["A"])
        let ordinary = try StockTXTExcerpt.read(url, snapshot: Data("A 文".utf8))
        precondition(ordinary == ["A 文"])
    }
}
