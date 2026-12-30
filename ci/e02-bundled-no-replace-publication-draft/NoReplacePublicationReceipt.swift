import Foundation

@main
struct NoReplacePublicationReceipt {
    static func fail(_ code: String) -> Never {
        FileHandle.standardOutput.write(Data(("E02_NOREPLACE_FAILURE code=" + code + "\n").utf8))
        preconditionFailure("bounded no-replace fixture")
    }
    static func exactNames(_ path: String, complete: Bool) throws {
        let expected = complete ? ["legacy.backup", "legacy.fixture", "migration.envelope"] : ["legacy.backup", "legacy.fixture"]
        guard try FileManager.default.contentsOfDirectory(atPath: path).sorted() == expected else { fail("names") }
    }
    static func run() throws {
        let args = CommandLine.arguments
        guard args.count == 3 || args.count == 4 else { fail("args") }
        let mode = args[1], path = args[2], pid = ProcessInfo.processInfo.processIdentifier
        let legacy = try IsolatedNoReplaceFile(path: path, member: .legacy)
        let backup = try IsolatedNoReplaceFile(path: path, member: .backup)
        let envelope = try IsolatedNoReplaceFile(path: path, member: .envelope)
        let prefix = #" { "bookmarks":[2,0], "annotations":{"1":{"text":"new \"page\":0","important":true,"quote":"e\u0301","evidenceTerms":[]}}, "pa\u0067e" : "#
        let ending = #" , "flowPosition":"AQI=", "flowPoints":24, "continuous":false "#
        let raw = Data((prefix + "0" + ending + "} ").utf8)
        let alternate = Data((prefix + "1" + ending + "} ").utf8)
        // Synthetic payload only; not a production migration envelope schema.
        let payload = Data(("fixture-v1:" + raw.base64EncodedString()).utf8)
        let otherPayload = Data(("fixture-v1:" + alternate.base64EncodedString()).utf8)
        let admitted = try StrictReadingRecordJSON.readingRecord(from: raw)
        guard admitted.page == 0, admitted.bookmarks == [0,2], admitted.notes[1]?.quote.utf8.elementsEqual("e\u{0301}".utf8) == true
        else { fail("strictRaw") }
        if mode == "complete-writer" || mode == "orphan-writer" {
            guard args.count == 3, case .absent = try legacy.presence(),
                  case .absent = try backup.presence(), case .absent = try envelope.presence()
            else { fail("initial") }
            let legacyImage = try legacy.publishNoReplace(raw)
            let backupImage = try backup.publishNoReplace(raw)
            // The real atomic link, rather than only a presence check, is tested
            // with a DIFFERENT payload and expected destination EEXIST.
            do { _ = try backup.publishNoReplace(alternate); fail("backupOverwrite") }
            catch IsolatedNoReplaceFile.Fault.destinationExists { }
            guard try legacy.readCurrent() == legacyImage, try backup.readCurrent() == backupImage,
                  legacyImage.raw == raw, backupImage.raw == raw, legacyImage != backupImage else { fail("backupExact") }
            if mode == "orphan-writer" {
                guard case .absent = try envelope.presence() else { fail("orphanEnvelope") }
                try exactNames(path, complete: false)
                print("E02_NOREPLACE_ORPHAN_WRITER_OK pid=\(pid) publish=2 exists=1")
                return
            }
            let published = try envelope.publishNoReplace(payload)
            do { _ = try envelope.publishNoReplace(otherPayload); fail("envelopeOverwrite") }
            catch IsolatedNoReplaceFile.Fault.destinationExists { }
            guard try envelope.readCurrent() == published, published.raw == payload,
                  try legacy.readCurrent() == legacyImage, try backup.readCurrent() == backupImage
            else { fail("publishExact") }
            try exactNames(path, complete: true)
            print("E02_NOREPLACE_COMPLETE_WRITER_OK pid=\(pid) publish=3 exists=2")
        } else {
            guard args.count == 4, let writer = Int32(args[3]), writer > 0, writer != pid,
                  case .present = try legacy.presence(), case .present = try backup.presence(),
                  try legacy.readCurrent().raw == raw, try backup.readCurrent().raw == raw
            else { fail("readerExact") }
            if mode == "orphan-reader" {
                // New-process orphan cannot distinguish incomplete first publish
                // from vanished published state. Always HOLD; no write call.
                guard case .absent = try envelope.presence() else { fail("orphanUnexpected") }
                try exactNames(path, complete: false)
                print("E02_NOREPLACE_ORPHAN_READER_HOLD pid=\(pid)")
            } else if mode == "complete-reader" {
                guard case .present = try envelope.presence(),
                      try envelope.readCurrent().raw == payload else { fail("completeReceipt") }
                try exactNames(path, complete: true)
                print("E02_NOREPLACE_COMPLETE_READER_OK pid=\(pid)")
            } else { fail("mode") }
        }
    }
    static func main() {
        do { try run() }
        catch let fault as IsolatedNoReplaceFile.Fault { fail(fault.rawValue) }
        catch { fail("strictRecord") }
    }
}
