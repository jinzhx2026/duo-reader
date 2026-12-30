import Foundation
import Glibc

/// Synthetic two-owner file receipt. OwnedVolume is extracted verbatim from
/// the stock source apart from Apple-only jacket properties by the CI recipe.
@main struct OwnedPDFPairFilesFixture {
    static let aDigest = "bd37ac7c115a4b1d23c03e56be8f72e61ffb150c90213737042a5bd07113a483"
    static let bDigest = "afeeb01309a961ab17ad047ff022eb49d031607e1dd64038fcb7b708af68db16"
    static let pageCount = 2 // Synthetic source fixture premise, not PDFKit.
    static let a0 = Data(#"{"page":0,"bookmarks":[],"visited":[0]}"#.utf8)
    static let a1 = Data(#"{"page":1,"bookmarks":[],"visited":[0,1]}"#.utf8)
    static let b1 = Data(#"{"page":1,"bookmarks":[1],"visited":[1]}"#.utf8)
    static let aStart = Data(#"{"page":0,"reflow":true,"points":20}"#.utf8)
    static let aTurn = Data(#"{"page":1,"reflow":true,"points":20}"#.utf8)
    static let aFinal = Data(#"{"page":1,"reflow":true,"points":22}"#.utf8)
    static let bAdaptive = Data(#"{"page":1,"reflow":true,"points":26}"#.utf8)
    static let bOriginal = Data(#"{"page":1,"reflow":false,"points":26}"#.utf8)

    static func volume(_ digest: String, _ title: String) -> OwnedVolume {
        OwnedVolume(id: digest, title: title, author: "fixture", file: digest + ".pdf",
                    source: nil, hints: "", group: "fixture", manual: false)
    }
    static func admit(_ primary: Data, _ sidecar: Data, _ book: OwnedVolume) throws -> IsolatedPDFPairEnvelope {
        try IsolatedPDFPairEnvelope.admit(primary: primary, sidecar: sidecar,
                                         expectedDigest: book.id, pageCount: pageCount, lineCount: nil)
    }
    static func decode(_ data: Data, _ book: OwnedVolume) throws -> IsolatedPDFPairEnvelope {
        try IsolatedPDFPairEnvelope.decode(data, expectedDigest: book.id,
                                          pageCount: pageCount, lineCount: nil)
    }
    static func identity(_ path: String) -> String {
        var s = stat()
        precondition(lstat(path, &s) == 0)
        precondition((s.st_mode & mode_t(S_IFMT)) == mode_t(S_IFREG))
        precondition((s.st_mode & mode_t(0o7777)) == mode_t(0o600))
        precondition(s.st_uid == geteuid() && s.st_nlink == 1)
        return "\(UInt64(s.st_dev)):\(UInt64(s.st_ino))"
    }
    static func immutableOriginal(_ root: String, _ book: OwnedVolume) throws -> Data {
        precondition(book.file == book.id + ".pdf")
        let actual = URL(fileURLWithPath: root).appendingPathComponent("originals").appendingPathComponent(book.file)
        let fixed = URL(fileURLWithPath: "/fixtures").appendingPathComponent(book.file)
        let info = try actual.resourceValues(forKeys: [.isRegularFileKey, .isSymbolicLinkKey, .fileSizeKey])
        precondition(info.isRegularFile == true && info.isSymbolicLink != true)
        let raw = try Data(contentsOf: actual), expected = try Data(contentsOf: fixed)
        precondition(info.fileSize == raw.count && raw == expected)
        precondition(raw.prefix(5) == Data("%PDF-".utf8))
        // Outer CI independently verifies actual SHA256 before AND after.
        return raw
    }
    static func denyForeign(_ data: Data, owner: OwnedVolume) throws {
        do { _ = try decode(data,owner); preconditionFailure("foreign PDF accepted") }
        catch IsolatedPDFPairEnvelope.Fault.identity {}
    }
    static func main() throws {
        let args = CommandLine.arguments
        precondition((args.count == 3 && args[1] == "writer") ||
                     (args.count == 5 && args[1] == "reader"))
        let root = args[2], pid = ProcessInfo.processInfo.processIdentifier
        let a = volume(aDigest,"A"), b = volume(bDigest,"B")
        precondition(a.id != b.id && a.storageKey != b.storageKey)
        precondition(a.storageKey == "owned." + a.id && b.storageKey == "owned." + b.id)
        let originalA = try immutableOriginal(root,a), originalB = try immutableOriginal(root,b)
        precondition(originalA != originalB)
        let originalAID = identity(root+"/originals/"+a.file), originalBID = identity(root+"/originals/"+b.file)
        let aDir = root + "/" + a.storageKey, bDir = root + "/" + b.storageKey
        let aStore = try IsolatedRecordFile(path: aDir), bStore = try IsolatedRecordFile(path: bDir)
        func receipt() -> String {
            [identity(aDir+"/record.json"), identity(bDir+"/record.json"),
             identity(root+"/originals/"+a.file), identity(root+"/originals/"+b.file)].joined(separator:",")
        }
        let oldA = try admit(a0,aStart,a)
        let turnA = try oldA.selection(primary: a1, sidecar: aTurn, target: 1,
                                       pageCount: pageCount, lineCount: nil)
        let finalA = try turnA.presentation(sidecar: aFinal,pageCount: pageCount,lineCount: nil)
        let adaptiveB = try admit(b1,bAdaptive,b)
        let originalModeB = try adaptiveB.presentation(sidecar: bOriginal,pageCount: pageCount,lineCount: nil)
        let expectedA = try finalA.frame(), expectedOriginalB = try originalModeB.frame()
        let expectedAdaptiveB = try adaptiveB.frame()
        if args[1] == "writer" {
            let aSeed = try aStore.seedFixture(oldA.frame())
            let bSeed = try bStore.seedFixture(expectedAdaptiveB)
            let aPage = try aStore.publish(expected: aSeed,replacement: turnA.frame())
            let unchangedB = try bStore.readCurrent()
            precondition(unchangedB == bSeed)
            let aFont = try aStore.publish(expected: aPage,replacement: expectedA)
            let bMode = try bStore.publish(expected: bSeed,replacement: expectedOriginalB)
            let afterA = try aStore.readCurrent(), afterB = try bStore.readCurrent()
            precondition(afterA == aFont && afterB == bMode)
            precondition(afterA.raw == expectedA && afterB.raw == expectedOriginalB)
            try denyForeign(afterA.raw,owner:b); try denyForeign(afterB.raw,owner:a)
            let rawA = try immutableOriginal(root,a), rawB = try immutableOriginal(root,b)
            precondition(rawA == originalA && rawB == originalB)
            precondition(identity(root+"/originals/"+a.file) == originalAID && identity(root+"/originals/"+b.file) == originalBID)
            print("DUO_TWO_PDF_WRITER_OK pid=\(pid) identity=\(receipt())")
        } else {
            guard let writerPID = Int32(args[3]), writerPID > 0, writerPID != pid
            else { preconditionFailure("distinct writer PID") }
            let before = receipt()
            precondition(before == args[4])
            let savedA = try aStore.readCurrent(), savedB = try bStore.readCurrent()
            precondition(savedA.raw == expectedA && savedB.raw == expectedOriginalB)
            let aState = try decode(savedA.raw,a), bState = try decode(savedB.raw,b)
            precondition(aState.anchor.page == 1 && aState.anchor.points == 22 && aState.anchor.reflow)
            precondition(bState.anchor.page == 1 && bState.anchor.points == 26 && !bState.anchor.reflow)
            let restored = try bState.presentation(sidecar: bAdaptive,pageCount: pageCount,lineCount: nil)
            precondition(restored.primary == bState.primary)
            let reflowB = try bStore.publish(expected: savedB,replacement: restored.frame())
            let afterA = try aStore.readCurrent(), afterB = try bStore.readCurrent()
            precondition(afterA == savedA && afterB == reflowB)
            precondition(afterB.raw == expectedAdaptiveB)
            let stateB = try decode(afterB.raw,b)
            precondition(stateB.anchor.page == 1 && stateB.anchor.points == 26 && stateB.anchor.reflow)
            let rawA = try immutableOriginal(root,a), rawB = try immutableOriginal(root,b)
            precondition(rawA == originalA && rawB == originalB)
            precondition(identity(root+"/originals/"+a.file) == originalAID && identity(root+"/originals/"+b.file) == originalBID)
            try denyForeign(afterA.raw,owner:b); try denyForeign(afterB.raw,owner:a)
            let old = before.split(separator:",").map(String.init)
            let after = receipt()
            let now = after.split(separator:",").map(String.init)
            precondition(old.count == 4 && now.count == 4)
            precondition(old[0] == now[0] && old[2] == now[2] && old[3] == now[3] && old[1] != now[1])
            print("DUO_TWO_PDF_READER_OK pid=\(pid) identity=\(after)")
        }
    }
}
