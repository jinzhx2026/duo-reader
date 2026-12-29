import Foundation

// Pure actual selected KnowledgeMap regression for the new verifiedRows path.
// No source-store IO, user data, model, SwiftUI, persistence or legacy test rerun.
@main enum E05VerifiedRowsScopeChecks {
    static func main() {
        let digest = String(repeating: "a", count: 64)
        let key = "owned." + digest
        func row(page: Int, book: String? = nil,
                 revision: String? = nil) -> KnowledgeMap.VerifiedRow {
            .init(address: PageAddress(book: book ?? key, page: page), title: "合成导入原件",
                  revision: revision ?? ("import-1:" + digest), fullRow: "光合作用的英文是 photosynthesis。",
                  bookmarked: false, note: nil)
        }
        let checked = row(page: 8)
        let ownedOnly = KnowledgeMap(samples: [], verifiedRows: [checked])
        precondition(ownedOnly.passages.count == 1)
        precondition(ownedOnly.passages[0].address == checked.address)
        precondition(ownedOnly.passages[0].verifiedRow == checked)
        precondition(ownedOnly.passages[0].original.utf8.elementsEqual(checked.fullRow.utf8))
        // The strict global graph no longer receives imported ReadingSource
        // records. No absent row from the fixed-page visit map may claim read.
        precondition(ownedOnly.scopeCaption([], whole: false) == "阅读线索 1 条")
        precondition(ownedOnly.scopeCaption([], whole: true) == "阅读线索 1 条")
        precondition(!KnowledgeMap.offersWholeBook([]))

        var seen = ReadingRecord()
        seen.visit(ReadingWindow(count: LibraryText.harbor.pages.count, spread: false, anchor: 0))
        let empty = ReadingRecord()
        // Exact actual four bundled source identities used by the global
        // atlas owner, with only a single independently committed visit.
        let samples = [
            ReadingSource(key: "reader.sample.mist", title: "雾港来信", text: .harbor, record: seen),
            ReadingSource(key: "reader.sample.river", title: "长河落日", text: .river, record: empty),
            ReadingSource(key: "reader.sample.night", title: "夜行手记", text: .night, record: empty),
            ReadingSource(key: "reader.sample.hills", title: "纸上山河", text: .maps, record: empty)
        ]
        let records = samples.map(\.record)
        let fixedOnly = KnowledgeMap(samples: samples, verifiedRows: [])
        precondition(fixedOnly.passages.count == 1)
        precondition(fixedOnly.scopeCaption(samples, whole: false) == "已翻阅 1 页")
        let mixed = KnowledgeMap(samples: samples, verifiedRows: [checked])
        precondition(mixed.passages.count == 2)
        precondition(mixed.passages.filter { $0.verifiedRow != nil }.map(\.address) == [checked.address])
        precondition(mixed.scopeCaption(samples, whole: false) == "阅读线索 2 条")
        precondition(!KnowledgeMap.offersWholeBook(samples))
        // Includes all fixed pages only; this is a direct graph admission
        // probe, not a claim that the multi-book UI offers whole mode.
        let all = KnowledgeMap(samples: samples, verifiedRows: [checked], includeUnseen: true)
        let samplePages = samples.reduce(0) { $0 + $1.text.pages.count }
        precondition(all.passages.count == samplePages + 1)
        precondition(all.passages.filter { $0.verifiedRow != nil }.map(\.address) == [checked.address])
        precondition(all.scopeCaption(samples, whole: true) == "阅读线索 \(samplePages + 1) 条")
        precondition(samples.map(\.record) == records && seen.seen == [0] && empty.seen.isEmpty)

        // Strict graph rejects structurally invalid or duplicated supplied
        // rows. Real file/provenance verification is outside this pure graph.
        let invalid = [row(page: 1, revision: "import-1:wrong"),
                       row(page: 2, book: "owned.X", revision: "import-1:X"),
                       row(page: -1)]
        let badRows = KnowledgeMap(samples: samples, verifiedRows: [checked, checked] + invalid)
        precondition(badRows.passages.map(\.address) == fixedOnly.passages.map(\.address))
        precondition(badRows.scopeCaption(samples, whole: false) == "已翻阅 1 页")
        let withBad = KnowledgeMap(samples: samples, verifiedRows: [checked] + invalid)
        precondition(withBad.passages.map(\.address) == mixed.passages.map(\.address))
        precondition(withBad.scopeCaption(samples, whole: false) == "阅读线索 2 条")

        // A claimed owned legacy source, even with a record marked visited,
        // must not sneak into the strict graph through the samples argument.
        let legacyOwned = ReadingSource(key: key, title: "伪导入旧记录",
            text: LibraryText(subjects: ["光合作用"], pages: ["未核对旧线索"]),
            record: seen, paragraphIDs: [0])
        let quarantined = KnowledgeMap(samples: samples + [legacyOwned], verifiedRows: [])
        precondition(quarantined.passages.map(\.address) == fixedOnly.passages.map(\.address))
        let quarantineAll = KnowledgeMap(samples: samples + [legacyOwned],
            verifiedRows: [checked], includeUnseen: true)
        precondition(quarantineAll.passages.count == samplePages + 1)
        precondition(quarantineAll.passages.filter { $0.address.book == key }.map(\.address) == [checked.address])
        precondition(quarantineAll.scopeCaption(samples, whole: true) == "阅读线索 \(samplePages + 1) 条")
        precondition(samples.map(\.record) == records)
        print("E05_VERIFIED_ROWS_SCOPE_OK")
    }
}
