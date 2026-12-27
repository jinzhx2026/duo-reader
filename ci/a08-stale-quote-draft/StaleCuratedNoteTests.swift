import Foundation

// Future distinct pure host: actual admitted legacy record and actual extracted
// CuratedNoteQuote. No UI, native simulator, private user record or K2 import.
@main enum StaleCuratedNoteTests {
    static func main() {
        let pages = LibraryText.harbor.pages
        let page = pages[0]
        let foreign = "雾港的最后一班渡船刚走，栈桥上只剩下替人看行李的老陈。"
        let first = "雾从港口漫进来的时候，灯塔的光一圈一圈扫过水面。"
        let full = "信封上是她自己的字。收信的地址却是一座早已停用的灯塔。"
        precondition(CuratedNoteQuote.isLiteral(foreign, in: pages[1]))
        precondition(!CuratedNoteQuote.isLiteral(foreign, in: page))
        precondition(CuratedNoteQuote.isLiteral(first, in: page))
        precondition(CuratedNoteQuote.isLiteral(full, in: page))
        var value = ReadingRecord(page: 0)
        var legacy = ReadingAnnotation(text: "我的旧笔记", important: true, quote: foreign, subject: "渡船")
        legacy.evidenceTerms = ["渡船"]
        value.annotate(0, legacy)
        let key = "reader.sample.mist"
        let suite = "A08.StaleCuratedNoteTests." + UUID().uuidString
        let store = UserDefaults(suiteName: suite)!
        defer { store.removePersistentDomain(forName: suite) }
        value.save(key: key, store: store)
        let loaded = ReadingRecord.load(key: key, count: pages.count, store: store)
        precondition(loaded == value && loaded.notes[0]?.quote.utf8.elementsEqual(foreign.utf8) == true)
        let original = loaded.notes[0]!
        let source = CuratedNoteQuote(page: page, tapped: nil, saved: original.quote, citation: first,
                                      fallback: first, lines: [first, foreign, full])
        precondition(source.sourceUnavailable && source.quote.utf8.elementsEqual(foreign.utf8))
        precondition(source.choices == [first, full])
        // Cancel does nothing: opening and evaluating an editor never writes.
        precondition(loaded == value && loaded.notes[0]?.text == "我的旧笔记")
        var edited = loaded
        edited.annotate(0, source.annotation(text: "只改我的想法", important: true, quote: source.quote,
                                             prior: original, subjects: ["渡船", "灯塔"]))
        precondition(edited.page == loaded.page && edited.seen == loaded.seen)
        precondition(edited.notes[0]?.text == "只改我的想法" && edited.notes[0]?.important == true)
        precondition(edited.notes[0]?.quote.utf8.elementsEqual(foreign.utf8) == true)
        precondition(edited.notes[0]?.subject == "渡船" && edited.notes[0]?.evidenceTerms == ["渡船"])
        // Explicit choice of a verified current-page source is the only relink.
        var relinked = edited
        relinked.annotate(0, source.annotation(text: "只改我的想法", important: true, quote: full,
                                               prior: edited.notes[0], subjects: ["渡船", "灯塔"]))
        precondition(relinked.notes[0]?.quote.utf8.elementsEqual(full.utf8) == true)
        precondition(relinked.notes[0]?.subject == "灯塔" && relinked.notes[0]?.important == true)
        let valid = CuratedNoteQuote(page: page, tapped: nil, saved: full, citation: first, fallback: first, lines: [first, full])
        precondition(!valid.sourceUnavailable && valid.quote.utf8.elementsEqual(full.utf8))
        let tapped = CuratedNoteQuote(page: page, tapped: first, saved: foreign, citation: nil, fallback: nil, lines: [first])
        precondition(!tapped.sourceUnavailable && tapped.quote == first)
        let badNew = CuratedNoteQuote(page: page, tapped: foreign, saved: nil, citation: foreign, fallback: first, lines: [foreign, first])
        precondition(!badNew.sourceUnavailable && badNew.quote == first && badNew.choices == [first])
        precondition(!CuratedNoteQuote.isLiteral("Caf\u{e9}。", in: "甲。Cafe\u{301}。尾句。"))
        precondition(!CuratedNoteQuote.isLiteral("\u{301}。", in: "甲。Cafe\u{301}。尾句。"))
        precondition(CuratedNoteQuote.isLiteral("Cafe\u{301}。", in: "甲。Cafe\u{301}。尾句。"))
        print("A08_STALE_CURATED_QUOTE_HOST_OK")
    }
}
