import Foundation

// Actual full stock ImportedBook.open/openSnapshot + dormant source anchor gate.
// The supplied source interval is intentionally not claimed to come from pixels.
@main struct ParserAnchorJoin {
    struct Contract: Decodable {
        struct Fixture: Decodable {
            let name, archiveDigest, revision: String
            let a, b: [Int]
        }
        let row: Int
        let fixtures: [Fixture]
    }
    static func require(_ ok: @autoclosure () -> Bool) {
        precondition(ok(), "DOCX parser/source anchor mismatch")
    }
    static func framed(_ rows: [String]) -> Data {
        var d = Data()
        func append(_ n: Int) {
            var v = UInt64(n).bigEndian
            withUnsafeBytes(of: &v) { d.append(contentsOf: $0) }
        }
        append(rows.count)
        for row in rows { append(row.utf8.count); d.append(contentsOf: row.utf8) }
        return d
    }
    static func unique(_ row: [UInt8], _ term: [UInt8]) -> Int {
        precondition(!term.isEmpty && term.count <= row.count)
        let whereFound = (0...(row.count-term.count)).filter { row[$0..<$0+term.count].elementsEqual(term) }
        precondition(whereFound.count == 1)
        return whereFound[0]
    }
    static func main() throws {
        let args = CommandLine.arguments
        require(args.count == 2)
        let root = URL(fileURLWithPath: args[1], isDirectory: true)
        let contract = try JSONDecoder().decode(Contract.self, from: Data(contentsOf: root.appendingPathComponent("contract.json")))
        require(contract.row == 10 && contract.fixtures.count == 2)
        require(contract.fixtures.map(\.name) == ["HarborAnchorSentence", "HarborAnchorLongControl"])
        require(Set(contract.fixtures.map(\.archiveDigest)).count == 2)
        require(Set(contract.fixtures.map(\.revision)).count == 2)
        var cases = 0
        func check(_ ok: @autoclosure () -> Bool) {
            require(ok()); cases += 1
        }
        for (i, f) in contract.fixtures.enumerated() {
            let url = root.appendingPathComponent(f.name+".docx")
            let data = try Data(contentsOf: url)
            let expected = try Data(contentsOf: root.appendingPathComponent(f.name+".frame"))
            let direct = try ImportedBook.open(url)
            let snapshot = try ImportedBook.openSnapshot(data, named: url)
            let rows = direct.paragraphs
            let row = contract.row
            require(rows.count == 29 && snapshot.paragraphs.count == 29)
            require(direct.wordHeadings == [0:1,2:2] && snapshot.wordHeadings == direct.wordHeadings)
            check(framed(rows) == expected)
            check(framed(snapshot.paragraphs) == expected)
            require(f.a.count == 2 && f.b.count == 2 && f.a[0] >= 0 && f.a[0] < f.a[1] &&
                    f.a[1] <= f.b[0] && f.b[0] < f.b[1])
            let source = Array(rows[row].utf8)
            require(f.b[1] <= source.count)
            let a = Array(source[f.a[0]..<f.a[1]]), b = Array(source[f.b[0]..<f.b[1]])
            check(a != b && unique(source,a) == f.a[0] && unique(source,b) == f.b[0])
            if i == 0 {
                require(String(decoding:a,as:UTF8.self).hasSuffix("第03号标记。"))
                require(String(decoding:b,as:UTF8.self).hasSuffix("第06号标记。"))
            } else {
                require(f.a == [0,1178] && f.b == [1179,2604] && source[1178] == 10)
            }
            let owner = "owned."+f.archiveDigest
            let foreign = contract.fixtures[1-i]
            func record(_ range: [Int], _ point: Int) -> SentenceAnchor.Record {
                .init(version: 1, ownedKey: owner, semanticRevision: f.revision,
                      row: row, start: range[0], end: range[1], point: point)
            }
            func plan(_ value: SentenceAnchor.Record?, _ part: [Int], input: [String]? = nil,
                      key: String? = nil, revision: String? = nil, mapping: Bool = true,
                      citation: Int? = nil) -> SentenceAnchor.Plan {
                SentenceAnchor.plan(rows: input ?? rows, originalPart: (row,part[0],part[1]),
                    ownedKey: key ?? owner, semanticRevision: revision ?? f.revision, legacy: row,
                    citation: citation, exactMappingVerified: mapping, record: value)
            }
            let aa = record(f.a, f.a[0]), bb = record(f.b, f.b[0])
            check(plan(aa,f.a) == .exact(aa))
            check(plan(bb,f.b) == .exact(bb))
            let encoded = try JSONEncoder().encode(bb)
            check(SentenceAnchor.decode(encoded) == bb)
            check(plan(SentenceAnchor.decode(encoded),f.b,input:snapshot.paragraphs) == .exact(bb))
            check(plan(bb,f.a) == .paragraph(row))
            check(plan(aa,f.b) == .paragraph(row))
            check(plan(bb,f.b,key:"owned."+foreign.archiveDigest) == .paragraph(row))
            check(plan(bb,f.b,revision:foreign.revision) == .paragraph(row))
            check(plan(bb,f.b,mapping:false) == .paragraph(row))
            check(plan(bb,f.b,citation:0) == .citation(0))
            check(plan(nil,f.b) == .paragraph(row))
            check(plan(record(f.b,f.b[1]),f.b) == .paragraph(row))
            if i == 1 {
                let emoji = unique(source,Array("👩‍🔬".utf8))
                check(plan(record(f.a,emoji+4),f.a) == .paragraph(row))
                let combining = unique(source,Array("e\u{301} 标注的南湾".utf8))
                check(plan(record(f.b,combining+1),f.b) == .paragraph(row))
            }
            let after = try Data(contentsOf:url)
            check(after == data)
        }
        require(cases == 34)
        print("DOCX_STOCK_PARSER_ANCHOR_JOIN_ONLY_OK controls=34")
    }
}
