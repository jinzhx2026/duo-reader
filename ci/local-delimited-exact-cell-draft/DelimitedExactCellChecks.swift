import Foundation

// Pure fixture: adaptive cells must retain their decoded spelling, not just
// compare Swift-canonically equal. No file, URL or spreadsheet engine.
@main struct DelimitedExactCellChecks {
    static func check(_ raw: String, format: LocalDelimitedPreview.Format,
                      expected: [[String]]) throws {
        let bytes = Data(raw.utf8)
        guard case .source(let source) = try LocalDelimitedPreview.prepare(bytes,format:format),
              source.utf8.elementsEqual(bytes),
              case .adaptive(let table) = try LocalDelimitedPreview.prepare(bytes,format:format,mode:.adaptive)
        else { preconditionFailure("wrong preview mode") }
        precondition(table.format == format && table.rows.count == expected.count)
        for (actualRow, expectedRow) in zip(table.rows, expected) {
            precondition(actualRow.count == expectedRow.count)
            for (actual, expected) in zip(actualRow, expectedRow) {
                precondition(actual.utf8.elementsEqual(expected.utf8))
            }
        }
    }

    static func main() throws {
        let nfc = "caf\u{e9}", nfd = "cafe\u{301}"
        precondition(nfc == nfd && !nfc.utf8.elementsEqual(nfd.utf8))
        try check(nfc + "," + nfd,format:.csv,expected:[[nfc,nfd]])
        try check(nfd + "\t" + nfc,format:.tsv,expected:[[nfd,nfc]])
        try check("\"" + nfc + ",\"\"" + nfd + "\"\"\",\"" + nfd + "\"",
                  format:.csv,expected:[[nfc + ",\"" + nfd + "\"",nfd]])
        try check("\u{FEFF}\"" + nfd + "\t" + nfc + "\"\t" + nfc + "\r\n" +
                  nfc + "\t\"" + nfd + "\n" + nfc + "\"",
                  format:.tsv,expected:[[nfd + "\t" + nfc,nfc],[nfc,nfd + "\n" + nfc]])
        print("DELIMITED_EXACT_ADAPTIVE_CELL_ONLY_OK")
    }
}
