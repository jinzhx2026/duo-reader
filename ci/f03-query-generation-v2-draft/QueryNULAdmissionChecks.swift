import Foundation

// Dormant value-only projection; no worker, index, storage, or SwiftUI.
// Pins: PassageIndex.swift 72e472042c6e72a7266eca34df66e2693b980120
// PassageSearchView.swift 2e9f80a5354621488313e0a4a752d48925250f76
// QUERY_NUL_INPUT_DOMAIN.review.md 56010be5e982cdc41bec412334b5839f17f91ebd
// V2 README a82e1512bd8cec19189ecf9f4bc52df7797e4d3d
// V2 delta 7708257a677a70f25a0a738089eeaefb1275aa04
// Standalone uncompiled/unexecuted candidate. No App or CI wiring.
private enum Admission: Equatable {
    case empty, invalidNUL, admitted([UInt8])
    static func classify(_ phraseUTF8: [UInt8]) -> Self {
        if phraseUTF8.contains(0) { return .invalidNUL }
        if phraseUTF8.isEmpty { return .empty }
        return .admitted(phraseUTF8)
    }
}
private struct Request: Equatable {
    let revision, attempt, generation: Int
    let phraseUTF8: [UInt8]
    var admission: Admission { .classify(phraseUTF8) }
}
private struct QueryInput: Equatable {
    private(set) var rawUTF8: [UInt8] = []
    private(set) var phraseUTF8: [UInt8] = []
    // Deterministic synthetic generation; production V2 uses UUID.
    private(set) var generation = 0
    mutating func replace(_ value: String) {
        let raw = Array(value.utf8)
        guard raw != rawUTF8 else { return }
        let phrase = Array(value.trimmingCharacters(in: .whitespacesAndNewlines).utf8)
        if phrase != phraseUTF8 { generation += 1 }
        rawUTF8 = raw
        phraseUTF8 = phrase
    }
    func request(revision: Int = 1, attempt: Int = 0) -> Request {
        Request(revision: revision, attempt: attempt, generation: generation, phraseUTF8: phraseUTF8)
    }
}
@main enum QueryNULAdmissionChecks {
    static func main() {
        let invalid = ["a\0", "ab\0", "\0", " \t\0\n ", "a\0b", "\0a"]
        for text in invalid {
            var input = QueryInput()
            input.replace(text)
            precondition(input.rawUTF8 == Array(text.utf8))
            precondition(input.phraseUTF8 == Array(text.trimmingCharacters(in: .whitespacesAndNewlines).utf8))
            precondition(input.request().admission == .invalidNUL)
        }
        let admitted = ["a", "abc", "。！？", " e\u{301}\t", "\u{e9}", "a\u{fffd}b", "a\u{200b}b"]
        for text in admitted {
            var input = QueryInput()
            input.replace(text)
            let expected = Array(text.trimmingCharacters(in: .whitespacesAndNewlines).utf8)
            precondition(input.request().admission == .admitted(expected))
            precondition(input.rawUTF8 == Array(text.utf8))
        }
        var input = QueryInput()
        input.replace(" \t\n")
        precondition(input.request().admission == .empty && input.generation == 0)
        input.replace("a")
        let first = input.request()
        input.replace(" a ")
        precondition(input.request() == first && input.rawUTF8 == Array(" a ".utf8))
        let same = input
        input.replace(" a ")
        precondition(input == same)
        input.replace("a\0")
        let bad = input.request()
        precondition(bad != first && bad.admission == .invalidNUL)
        input.replace(" a\0\n")
        precondition(input.request() == bad && input.rawUTF8 == Array(" a\0\n".utf8))
        input.replace("a")
        let fresh = input.request()
        precondition(fresh.phraseUTF8 == first.phraseUTF8 && fresh != first && fresh != bad)
        precondition(fresh.admission == .admitted([97]))
        precondition(input.request(revision: 2) != fresh && input.request(attempt: 1) != fresh)
        input.replace("\0")
        let badAlone = input.request()
        input.replace("")
        precondition(input.request() != badAlone && input.request().admission == .empty)
        input.replace("e\u{301}")
        let nfd = input.request()
        input.replace("\u{e9}")
        let nfc = input.request()
        precondition(nfd != nfc && nfd.phraseUTF8 != nfc.phraseUTF8)
        precondition(nfd.admission == .admitted(Array("e\u{301}".utf8)))
        precondition(nfc.admission == .admitted(Array("\u{e9}".utf8)))
        print("F03_QUERY_NUL_ADMISSION_VALUE_ONLY_OK")
    }
}
