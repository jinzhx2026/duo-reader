import Foundation

@main struct DraftSelectionChecks {
    static func evidence(_ cursor: String, marked: Bool = false, status: String = "open") -> DraftSelectionEvidence? {
        DraftSelectionEvidence("page=1 status=\(status) focus=true cursor=\(cursor) marked=\(marked) lang=zh-Hans")
    }
    static func main() {
        precondition(evidence("3:6")?.committedRange(in: "31 pencil 42") == NSRange(location: 3, length: 6))
        precondition(evidence("3:60")?.committedRange(in: "31 pencil 42") == nil)
        precondition(evidence("3:6", status: "opened")?.status != "open")
        precondition(DraftSelectionEvidence("page=1 status=open focus=true cursor=3:6 cursor=3:60 marked=false lang=en") == nil)
        precondition(evidence("-1:1") == nil)
        precondition(evidence("999999999999999999999999999999:1") == nil)
        let text = "甲e\u{301}👩‍🚀乙"
        let eStart = "甲".utf16.count
        let eLength = "e\u{301}".utf16.count
        let emojiStart = eStart + eLength
        let emojiLength = "👩‍🚀".utf16.count
        precondition(evidence("\(eStart):\(eLength)")?.committedRange(in: text) != nil)
        precondition(evidence("\(eStart):1")?.committedRange(in: text) == nil)
        precondition(evidence("\(emojiStart):\(emojiLength)")?.committedRange(in: text) != nil)
        precondition(evidence("\(emojiStart):1")?.committedRange(in: text) == nil)
        precondition(evidence("\(emojiStart):2")?.committedRange(in: text) == nil)
        precondition(evidence("\(text.utf16.count):0")?.committedRange(in: text) != nil)
        precondition(evidence("0:1", marked: true)?.committedRange(in: text) == nil)
        precondition(DraftSelectionEvidence("page=1 status=open focus=true cursor=3:6 marked=false lang=en word=1:NaN") == nil)
        precondition(DraftSelectionEvidence("page=1 status=open focus=true cursor=3:6 marked=false lang=en word=1:bad:2") == nil)
        precondition(DraftSelectionEvidence("page=1 status=open focus=unknown")?.focus == .unknown)
        print("B12_DRAFT_SELECTION_EVIDENCE_HOST_OK")
    }
}
