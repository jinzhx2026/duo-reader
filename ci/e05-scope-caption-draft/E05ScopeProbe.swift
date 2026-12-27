import Foundation

// Pure model/presentation probe; no SwiftUI, persistence or external data.
@main struct E05ScopeProbe {
    static func main() {
        let text = LibraryText(subjects: ["灯塔"], pages: ["灯塔甲。", "灯塔乙。", "灯塔丙。"])
        var record = ReadingRecord()
        record.visit(ReadingWindow(count: 3, spread: false, anchor: 0))
        let seen = ReadingSource(key: "fixed", title: "固定", text: text, record: record)
        let partial = KnowledgeMap([seen])
        precondition(partial.passages.map(\.address.page) == [0])
        precondition(partial.scopeCaption([seen], whole: false) == "已翻阅 1 页")
        precondition(KnowledgeMap.offersWholeBook([seen]))
        let full = KnowledgeMap([seen], includeUnseen: true)
        precondition(full.passages.count == 3)
        precondition(full.scopeCaption([seen], whole: true) == "全书 3 页")
        precondition(seen.record == record && record.seen == [0] && record.page == 0)

        var marked = record
        marked.annotate(2, ReadingAnnotation(text: "线索", important: false, quote: text.pages[2], subject: "灯塔"))
        marked.bookmarks.insert(1)
        let fixed = ReadingSource(key: "fixed", title: "固定", text: text, record: marked)
        let annotationGraph = KnowledgeMap([fixed])
        precondition(annotationGraph.passages.count == 3 && fixed.record.seen == [0])
        precondition(annotationGraph.scopeCaption([fixed], whole: false) == "阅读线索 3 条")

        var candidate = ReadingRecord()
        candidate.paragraphCount = 16
        candidate.remember(8, text: "灯塔星光。", terms: ["灯塔"], verifiedRevision: "import-1:test", afterDwell: true)
        precondition(candidate.seen.isEmpty && candidate.shelfMark == .unopened)
        let imported = ReadingSource.imported(key: "owned.x", title: "导入", record: candidate, vocabulary: [])!
        let importGraph = KnowledgeMap([imported])
        precondition(imported.paragraphIDs == [8] && importGraph.passages.count == 1)
        precondition(importGraph.scopeCaption([imported], whole: false) == "阅读线索 1 条")
        precondition(importGraph.scopeCaption([imported], whole: true) == "阅读线索 1 条")
        precondition(!KnowledgeMap.offersWholeBook([imported]))
        precondition(imported.record == candidate && candidate.seen.isEmpty && candidate.page == 0)

        let mixed = KnowledgeMap([seen, imported])
        precondition(mixed.passages.count == 2)
        precondition(mixed.scopeCaption([seen, imported], whole: false) == "阅读线索 2 条")
        precondition(!KnowledgeMap.offersWholeBook([seen, imported]))
        let noEvidence = KnowledgeMap([ReadingSource(key: "empty", title: "空", text: text, record: ReadingRecord())])
        precondition(noEvidence.passages.isEmpty)
        var all = record
        for i in 1..<3 { all.visit(ReadingWindow(count: 3, spread: false, anchor: i)) }
        let finished = ReadingSource(key: "fixed",title: "固定",text: text,record: all)
        precondition(!KnowledgeMap.offersWholeBook([finished]))
        precondition(KnowledgeMap([finished]).scopeCaption([finished], whole: false) == "已翻阅 3 页")
        print("E05 truthful local graph scope and progress isolation OK")
    }
}
