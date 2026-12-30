// App-free, synthetic donor only. Appended to the exact candidate Word core.
import Glibc

@main
struct StrictCopiedWordAdmissionChecks {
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
        precondition(originalBytes.count == 837195 && originalBytes != aliasBytes && expected.count == 29)
        var template = Array((FileManager.default.temporaryDirectory.path + "/strictword.XXXXXX").utf8CString)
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
        let selectedGood = src.appendingPathComponent("original.docx")
        let selectedAlias = src.appendingPathComponent("alias.docx")
        for (url, bytes) in [(selectedGood, originalBytes), (selectedAlias, aliasBytes)] {
            try bytes.write(to: url)
            guard url.path.withCString({ chmod($0, 0o600) }) == 0 else { fatalError("chmod") }
        }
        let fd = stageRoot.path.withCString { open($0, O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC) }
        guard fd >= 0 else { fatalError("stage-root") }
        defer { _ = close(fd) }
        let store = try PendingFixtureStore(ownedSyntheticParent: fd)
        let pending = stageRoot.appendingPathComponent("AdmissionPending", isDirectory: true)
        func leaf(_ request: UUID) -> URL {
            pending.appendingPathComponent(request.uuidString.lowercased() + ".docx")
        }
        func same(_ book: ImportedBook) {
            precondition(book.paragraphs.map { Array($0.utf8) } == expected.map { Array($0.utf8) })
            precondition(book.wordHeadings == [0:1,2:2])
        }
        var calls = 0, checks = 0
        enum TestFailure: Error { case retainedCopyUnavailable }
        // One synthetic caller only. The exact immutable captured Data that was
        // passed to stage is used for parser input. No URL re-read by parser.
        func captureAndStage(_ selected: URL, id: UUID) throws -> StagedCapture {
            let bytes = try StrictCopiedSourceRead.capture(selected, format: .docx, trustedRoot: src)
            let ticket = try store.stage(request: id, format: .docx, bytes: bytes)
            guard store.retainedObservation(ticket) else { throw TestFailure.retainedCopyUnavailable }
            return StagedCapture(bytes: bytes, ticket: ticket)
        }
        func strict(_ staged: StagedCapture) throws -> ImportedBook {
            guard store.retainedObservation(staged.ticket) else { throw TestFailure.retainedCopyUnavailable }
            calls += 1
            do {
                let book = try WordPackage.read(staged.bytes, name: "HarborAnchorSentence", strictEmbeddingPathCase: true)
                guard store.retainedObservation(staged.ticket) else { throw TestFailure.retainedCopyUnavailable }
                return book
            } catch {
                guard store.retainedObservation(staged.ticket) else { throw TestFailure.retainedCopyUnavailable }
                throw error
            }
        }
        let goodID = UUID()
        let goodStage = try captureAndStage(selectedGood, id: goodID)
        let good = goodStage.bytes, goodTicket = goodStage.ticket
        precondition(good == originalBytes)
        same(try strict(goodStage))
        precondition(store.retainedObservation(goodTicket) && calls == 1)
        checks += 1
        let badID = UUID()
        let badStage = try captureAndStage(selectedAlias, id: badID)
        let bad = badStage.bytes, badTicket = badStage.ticket
        precondition(bad == aliasBytes)
        do { _ = try strict(badStage); fatalError("strict alias accepted") }
        catch ImportedBook.Failure.invalid {
            precondition(store.retainedObservation(badTicket) && calls == 2)
            checks += 1
        }
        // Existing default behavior is not an admission fallback; this explicit
        // independent regression directly checks the old parser default.
        same(try WordPackage.read(bad, name: "HarborAnchorSentence"))
        precondition(store.retainedObservation(badTicket) && calls == 2)
        checks += 1
        // Collision: no stage receipt, no parser call; existing bytes unchanged.
        let conflictID = UUID(), other = Data([8, 9, 7])
        try other.write(to: leaf(conflictID))
        do { _ = try store.stage(request: conflictID, format: .docx, bytes: good); fatalError("collision") }
        catch PendingFixtureStore.Failure.refused {
            let observed = try Data(contentsOf: leaf(conflictID))
            precondition(observed == other && calls == 2)
            checks += 1
        }
        do { _ = try store.stage(request: goodID, format: .docx, bytes: good); fatalError("duplicate request") }
        catch PendingFixtureStore.Failure.refused {
            precondition(store.retainedObservation(goodTicket) && calls == 2)
            checks += 1
        }
        // Same bytes, a different inode: keep original live in the fixture
        // under another name while creating replacement exclusively.
        let replacedID = UUID()
        let replacedStage = try captureAndStage(selectedGood, id: replacedID)
        let replacedTicket = replacedStage.ticket
        let held = pending.appendingPathComponent("fixture-held-original")
        try FileManager.default.moveItem(at: leaf(replacedID), to: held)
        try good.write(to: leaf(replacedID))
        guard leaf(replacedID).path.withCString({ chmod($0, 0o600) }) == 0 else { fatalError("chmod") }
        do { _ = try strict(replacedStage); fatalError("replacement accepted") }
        catch TestFailure.retainedCopyUnavailable {
            precondition(calls == 2 && !store.retainedObservation(replacedTicket))
            checks += 1
        }
        let finalGoods = try Data(contentsOf: leaf(goodID)), finalBad = try Data(contentsOf: leaf(badID))
        let finalSource = try Data(contentsOf: selectedGood), finalAlias = try Data(contentsOf: selectedAlias)
        let heldBytes = try Data(contentsOf: held), replacementBytes = try Data(contentsOf: leaf(replacedID))
        precondition(finalGoods == originalBytes && finalBad == aliasBytes && finalSource == originalBytes &&
                     finalAlias == aliasBytes && heldBytes == originalBytes && replacementBytes == originalBytes &&
                     store.retainedObservation(goodTicket) && store.retainedObservation(badTicket))
        precondition(checks == 6 && calls == 2)
        print("D04 STRICT COPIED WORD ADMISSION SYNTHETIC OK 6")
    }
}
