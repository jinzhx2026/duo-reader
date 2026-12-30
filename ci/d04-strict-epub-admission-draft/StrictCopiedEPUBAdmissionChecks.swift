// Exact full ImportedBook + ZIPFoundation; synthetic fixture only, no App.
import Foundation
import Glibc

@main
struct StrictCopiedEPUBAdmissionChecks {
    private struct StagedCapture {
        let bytes: Data
        let ticket: PendingFixtureStore.Ticket
    }
    @MainActor static func main() throws {
        let args = CommandLine.arguments
        precondition(args.count == 4)
        let orig = URL(fileURLWithPath: args[1]), alias = URL(fileURLWithPath: args[2])
        let expected = try JSONDecoder().decode([String].self, from: Data(contentsOf: URL(fileURLWithPath: args[3])))
        let originalBytes = try Data(contentsOf: orig), aliasBytes = try Data(contentsOf: alias)
        precondition(originalBytes.count == 5481 && originalBytes != aliasBytes && expected.count == 16)
        var template = Array((FileManager.default.temporaryDirectory.path + "/strictepub.XXXXXX").utf8CString)
        guard let dir = template.withUnsafeMutableBufferPointer({ b -> String? in
            guard let base = b.baseAddress, let path = mkdtemp(base) else { return nil }
            return String(cString: path)
        }) else { fatalError("fixture-root") }
        let root = URL(fileURLWithPath: dir, isDirectory: true)
        defer { try? FileManager.default.removeItem(at: root) }
        let src = root.appendingPathComponent("copy", isDirectory: true)
        let stageRoot = root.appendingPathComponent("pending-root", isDirectory: true)
        for d in [src, stageRoot] {
            guard d.path.withCString({ mkdir($0, 0o700) }) == 0 else { fatalError("mkdir") }
        }
        let selectedGood = src.appendingPathComponent("original.epub")
        let selectedAlias = src.appendingPathComponent("alias.epub")
        for (url, bytes) in [(selectedGood, originalBytes), (selectedAlias, aliasBytes)] {
            try bytes.write(to: url)
            guard url.path.withCString({ chmod($0, 0o600) }) == 0 else { fatalError("chmod") }
        }
        let fd = stageRoot.path.withCString { open($0, O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC) }
        guard fd >= 0 else { fatalError("stage-root") }
        defer { _ = close(fd) }
        let store = try PendingFixtureStore(ownedSyntheticParent: fd)
        let pending = stageRoot.appendingPathComponent("AdmissionPending", isDirectory: true)
        // Only supplies a name/type to actual snapshot parser, intentionally absent.
        let named = root.appendingPathComponent("not-created.epub")
        precondition(!FileManager.default.fileExists(atPath:named.path))
        func leaf(_ request: UUID) -> URL {
            pending.appendingPathComponent(request.uuidString.lowercased() + ".epub")
        }
        func same(_ book: ImportedBook, _ rows: [String]) {
            precondition(book.paragraphs.map { Array($0.utf8) } == rows.map { Array($0.utf8) })
            precondition(book.publicationTitle == "潮汐回声" && book.creator == "合成校验" &&
                         book.language == "zh-CN" && book.wordHeadings.isEmpty)
        }
        var calls = 0, checks = 0
        enum TestFailure: Error { case retainedCopyUnavailable }
        func captureAndStage(_ selected: URL, id: UUID) throws -> StagedCapture {
            let bytes = try StrictCopiedSourceRead.capture(selected, format: .epub, trustedRoot: src)
            let ticket = try store.stage(request:id, format:.epub, bytes:bytes)
            guard store.retainedObservation(ticket) else { throw TestFailure.retainedCopyUnavailable }
            return StagedCapture(bytes:bytes,ticket:ticket)
        }
        func strict(_ staged: StagedCapture) throws -> ImportedBook {
            guard store.retainedObservation(staged.ticket) else { throw TestFailure.retainedCopyUnavailable }
            calls += 1
            do {
                let book = try ImportedBook.openNewEPUBSnapshot(staged.bytes,named:named)
                guard store.retainedObservation(staged.ticket) else { throw TestFailure.retainedCopyUnavailable }
                return book
            } catch {
                guard store.retainedObservation(staged.ticket) else { throw TestFailure.retainedCopyUnavailable }
                throw error
            }
        }
        let goodID = UUID()
        let good = try captureAndStage(selectedGood,id:goodID)
        precondition(good.bytes == originalBytes)
        same(try strict(good), expected)
        precondition(store.retainedObservation(good.ticket) && calls == 1)
        checks += 1
        let badID = UUID()
        let bad = try captureAndStage(selectedAlias,id:badID)
        precondition(bad.bytes == aliasBytes)
        do { _ = try strict(bad); fatalError("strict duplicate accepted") }
        catch ImportedBook.Failure.invalid {
            precondition(store.retainedObservation(bad.ticket) && calls == 2)
            checks += 1
        }
        // The legacy snapshot explicitly continues to follow last duplicate ID,
        // never a fallback from strict new admission.
        let second = Array(expected.dropFirst(8))
        same(try ImportedBook.openSnapshot(bad.bytes,named:named), second+second)
        precondition(store.retainedObservation(bad.ticket) && calls == 2)
        checks += 1
        // Verify default good exact original order, not just title or count.
        same(try ImportedBook.openSnapshot(good.bytes,named:named), expected)
        checks += 1
        // Stage collision is pre-parser and unrelated bytes remain held.
        let conflictID = UUID(), unrelated = Data([3,4,5])
        try unrelated.write(to:leaf(conflictID))
        do { _ = try store.stage(request:conflictID,format:.epub,bytes:good.bytes); fatalError("collision") }
        catch PendingFixtureStore.Failure.refused {
            let observed = try Data(contentsOf:leaf(conflictID))
            precondition(observed == unrelated && calls == 2)
            checks += 1
        }
        let changedID = UUID()
        let changed = try captureAndStage(selectedGood,id:changedID)
        let held = pending.appendingPathComponent("fixture-held-original")
        try FileManager.default.moveItem(at:leaf(changedID),to:held)
        try changed.bytes.write(to:leaf(changedID))
        guard leaf(changedID).path.withCString({ chmod($0,0o600) }) == 0 else { fatalError("chmod") }
        do { _ = try strict(changed); fatalError("replacement accepted") }
        catch TestFailure.retainedCopyUnavailable {
            precondition(calls == 2 && !store.retainedObservation(changed.ticket))
            checks += 1
        }
        let finalGood = try Data(contentsOf:leaf(goodID)), finalBad = try Data(contentsOf:leaf(badID))
        let finalSource = try Data(contentsOf:selectedGood), finalAlias = try Data(contentsOf:selectedAlias)
        let heldBytes = try Data(contentsOf:held), replacementBytes = try Data(contentsOf:leaf(changedID))
        precondition(finalGood == originalBytes && finalBad == aliasBytes &&
                     finalSource == originalBytes && finalAlias == aliasBytes &&
                     heldBytes == originalBytes && replacementBytes == originalBytes &&
                     store.retainedObservation(good.ticket) && store.retainedObservation(bad.ticket) &&
                     !FileManager.default.fileExists(atPath:named.path))
        precondition(checks == 6 && calls == 2)
        print("D04 STRICT COPIED EPUB ADMISSION SYNTHETIC OK 6")
    }
}
