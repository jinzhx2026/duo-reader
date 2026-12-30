import Foundation

@main struct IsolatedPDFPairEnvelopeFixtures {
    static let digest = "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
    static let otherDigest = String(repeating: "a", count: 64)
    static let pages = 3
    static let oldPrimary = Data(#" { "bookmarks":[2,0], "annotations":{"1":{"text":"new \"page\":0","important":true,"quote":"e\u0301","evidenceTerms":[]}}, "pa\u0067e":0, "visited":[0] } "#.utf8)
    static let newPrimary = Data(#" { "bookmarks":[2,0], "annotations":{"1":{"text":"new \"page\":0","important":true,"quote":"e\u0301","evidenceTerms":[]}}, "pa\u0067e":1, "visited":[0,1] } "#.utf8)
    static let fixed = Data(#" { "page":0,"reflow":false,"line":1,"points":22 } "#.utf8)
    static let reflow = Data(#" { "line":1,"page":0,"reflow":true,"points":26 } "#.utf8)
    static let moved = Data(#" { "page":1,"reflow":true,"points":26 } "#.utf8)

    static func admit(_ p: Data, _ s: Data, digest: String = IsolatedPDFPairEnvelopeFixtures.digest,
                      lineCount: Int? = 2) throws -> IsolatedPDFPairEnvelope {
        try IsolatedPDFPairEnvelope.admit(primary: p, sidecar: s,
                                           expectedDigest: digest, pageCount: pages,
                                           lineCount: lineCount)
    }
    static func decode(_ raw: Data, digest: String = IsolatedPDFPairEnvelopeFixtures.digest,
                       lineCount: Int? = 2) throws -> IsolatedPDFPairEnvelope {
        try IsolatedPDFPairEnvelope.decode(raw, expectedDigest: digest,
                                            pageCount: pages, lineCount: lineCount)
    }
    static func deny(_ op: () throws -> Void) {
        do { try op(); preconditionFailure("unexpected fixture acceptance") }
        catch {}
    }

    static func main() throws {
        let args = CommandLine.arguments
        precondition((args.count == 3 && args[1] == "writer") ||
                     (args.count == 4 && args[1] == "reader"))
        let pid = ProcessInfo.processInfo.processIdentifier
        let store = try IsolatedRecordFile(path: args[2])
        let initial = try admit(oldPrimary, fixed)
        let mode = try initial.presentation(sidecar: reflow, pageCount: pages, lineCount: 2)
        let final = try mode.selection(primary: newPrimary, sidecar: moved, target: 1,
                                       pageCount: pages, lineCount: nil)
        let initialFrame = try initial.frame()
        let modeFrame = try mode.frame()
        let expectedFrame = try final.frame()
        precondition(mode.primary == oldPrimary && final.primary == newPrimary && final.sidecar == moved)
        precondition(final.record.page == 1 && final.record.seen == [0,1] &&
                     final.record.bookmarks == [0,2] && final.anchor.points == 26 &&
                     final.anchor.reflow && final.anchor.line == nil)
        precondition(final.record.notes[1]?.text == "new \"page\":0")
        precondition(final.record.notes[1]?.quote.utf8.elementsEqual("e\u{0301}".utf8) == true)
        if args[1] == "writer" {
            let seeded = try store.seedFixture(initialFrame)
            precondition(seeded.raw == initialFrame)
            deny { _ = try store.seedFixture(initialFrame) }
            let verified1 = try store.readCurrent()
            precondition(verified1 == seeded)

            // No single-key fallback or wrong source/shape authority.
            deny { _ = try admit(oldPrimary, Data()) }
            deny { _ = try admit(Data(), fixed) }
            deny { _ = try admit(newPrimary, fixed) }
            deny { _ = try decode(oldPrimary) }
            deny { _ = try decode(fixed) }
            deny { _ = try decode(initialFrame, digest: otherDigest) }
            deny { _ = try decode(initialFrame, lineCount: nil) }
            deny { _ = try decode(initialFrame, lineCount: 1) }
            deny { _ = try decode(initialFrame + Data([0])) }
            deny { _ = try decode(Data(initialFrame.dropLast())) }
            var badMagic = initialFrame; badMagic[0] = 0
            deny { _ = try decode(badMagic) }
            var badLength = initialFrame; badLength[72] = 255
            deny { _ = try decode(badLength) }
            var zeroLength = initialFrame
            zeroLength.replaceSubrange(76..<80, with: [UInt8](repeating: 0, count: 4))
            deny { _ = try decode(zeroLength) }
            deny { _ = try initial.presentation(sidecar: moved, pageCount: pages, lineCount: nil) }
            deny { _ = try mode.selection(primary: oldPrimary, sidecar: moved, target: 1,
                                          pageCount: pages, lineCount: nil) }
            let lostVisit = Data(#"{ "page":1,"bookmarks":[2,0] }"#.utf8)
            deny { _ = try mode.selection(primary: lostVisit, sidecar: moved, target: 1,
                                          pageCount: pages, lineCount: nil) }
            let wrongPreferences = Data(#"{"page":1,"reflow":false,"points":26}"#.utf8)
            deny { _ = try mode.selection(primary: newPrimary, sidecar: wrongPreferences, target: 1,
                                          pageCount: pages, lineCount: nil) }
            let verified2 = try store.readCurrent()
            precondition(verified2 == seeded)

            let changed = try store.publish(expected: seeded, replacement: modeFrame)
            let modeReadback = try decode(changed.raw)
            precondition(modeReadback.primary == oldPrimary && modeReadback.sidecar == reflow)
            deny { _ = try store.publish(expected: seeded, replacement: expectedFrame) }
            let verified3 = try store.readCurrent()
            precondition(verified3 == changed)
            let movedFile = try store.publish(expected: changed, replacement: expectedFrame)
            let finalReadback = try decode(movedFile.raw, lineCount: nil)
            precondition(finalReadback.primary == newPrimary && finalReadback.sidecar == moved)
            precondition(movedFile.raw == expectedFrame)
            let verified4 = try store.readCurrent()
            precondition(verified4 == movedFile)
            print("DUO_PDF_PAIR_FILE_WRITER_OK pid=\(pid) replacements=2")
        } else {
            guard let writerPID = Int32(args[3]), writerPID > 0, writerPID != pid
            else { preconditionFailure("distinct writer PID required") }
            let actual = try store.readCurrent()
            precondition(actual.raw == expectedFrame)
            let result = try decode(actual.raw, lineCount: nil)
            precondition(result.primary == newPrimary && result.sidecar == moved)
            precondition(result.record == final.record && result.anchor == final.anchor)
            let verified5 = try store.readCurrent()
            precondition(verified5 == actual)
            print("DUO_PDF_PAIR_FILE_READER_OK pid=\(pid)")
        }
    }
}
