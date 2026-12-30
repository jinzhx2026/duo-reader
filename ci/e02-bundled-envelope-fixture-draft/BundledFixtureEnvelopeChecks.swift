import Foundation

@main
struct BundledFixtureEnvelopeChecks {
    static func fail(_ code: String) -> Never {
        FileHandle.standardOutput.write(Data(("E02_ENVELOPE_FAILURE code=" + code + "\n").utf8))
        preconditionFailure("bounded envelope fixture")
    }
    static func run() throws {
        let args = CommandLine.arguments
        guard args.count == 3 else { fail("args") }
        let test = args[1], path = args[2]
        let legacyFile = try IsolatedNoReplaceFile(path: path, member: .legacy)
        let backupFile = try IsolatedNoReplaceFile(path: path, member: .backup)
        let envelopeFile = try IsolatedNoReplaceFile(path: path, member: .envelope)
        guard case .absent = try legacyFile.presence(), case .absent = try backupFile.presence(),
              case .absent = try envelopeFile.presence() else { fail("notFresh") }
        let prefix = #" { "bookmarks":[2,0], "annotations":{"1":{"text":"new \"page\":0","important":true,"quote":"e\u0301","evidenceTerms":[]}}, "pa\u0067e" : "#
        let ending = #" , "flowPosition":"AQI=", "flowPoints":24, "continuous":false } "#
        let raw = Data((prefix + "0" + ending).utf8)
        let next = Data((prefix + "1" + ending).utf8)
        let key = "reader.sample.mist"
        let source = try BundledFixtureEnvelope.Source.canonical(key)
        let foreign = try BundledFixtureEnvelope.Source.canonical("reader.sample.river")
        let digest = try BundledFixtureEnvelope.digest(raw)
        let known = try BundledFixtureEnvelope.digest(Data()).map { String(format: "%02x", $0) }.joined()
        guard known == "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
              source.identity != foreign.identity else { fail("digestControl") }
        let p = try StrictReadingRecordJSON.proposeFixedPageToken(in: raw, count: source.pageCount, expected: 0, target: 1)
        guard case .replacement(let proposed) = p, proposed == next else { fail("actualPageProposal") }

        var backup = raw, initialLegacy = raw, current = raw, revision: UInt64 = 1, version: UInt64 = 1
        var storedKey = Data(key.utf8), storedSource = source.identity, storedHash = digest
        var expected: BundledFixtureEnvelope.Failure?
        switch test {
        case "initial": break
        case "newer": revision = 2; current = proposed
        case "backupMismatch": backup = next; expected = .baseline
        case "legacyMismatch": initialLegacy = next; expected = .baseline
        case "baselineDigest": storedHash = try BundledFixtureEnvelope.digest(next); expected = .baseline
        case "version": version = 2; expected = .version
        case "key": storedKey = Data(foreign.key.utf8); expected = .key
        case "source": storedSource = foreign.identity; expected = .source
        case "revisionZero": revision = 0; expected = .revision
        case "revisionOneChanged": current = proposed; expected = .revision
        case "malformedCurrent": revision = 2; current = Data(#"{"page":0,"bookmarks":[],"unknown":1}"#.utf8); expected = .record
        case "trailing": expected = .format
        case "truncated": expected = .bounds
        case "orphan", "missingBackup": break
        default: fail("case")
        }
        var wire = BundledFixtureEnvelope.wire(.init(version: version, revision: revision,
            key: storedKey, sourceHash: storedSource, baselineHash: storedHash, current: current))
        if test == "trailing" { wire.append(0) }
        if test == "truncated" { wire.removeLast() }
        let legacyImage = try legacyFile.publishNoReplace(initialLegacy)
        let backupImage: IsolatedNoReplaceFile.Image?, envelopeImage: IsolatedNoReplaceFile.Image?
        if test == "missingBackup" { backupImage = nil } else { backupImage = try backupFile.publishNoReplace(backup) }
        if test == "orphan" { envelopeImage = nil } else { envelopeImage = try envelopeFile.publishNoReplace(wire) }
        // Real destination EEXIST, different payload. The new helper has no overwrite.
        if let envelopeImage {
            do { _ = try envelopeFile.publishNoReplace(Data("different".utf8)); fail("overwrite") }
            catch IsolatedNoReplaceFile.Fault.destinationExists {}
            guard try envelopeFile.readCurrent() == envelopeImage else { fail("existingChanged") }
        }

        // Read path; no write, rollback, default, automatic reconstruction or legacy fallback.
        var disposition: String
        if case .present = try backupFile.presence(), case .present = try envelopeFile.presence() {
            do {
                let admitted = try BundledFixtureEnvelope.admit(
                    envelopeFile.readCurrent().raw, legacy: legacyFile.readCurrent().raw,
                    backup: backupFile.readCurrent().raw, key: key)
                guard expected == nil, test == "initial" || test == "newer",
                      admitted.header.current == current, admitted.header.revision == revision,
                      admitted.record.page == (test == "newer" ? 1 : 0),
                      admitted.record.notes[1]?.quote.utf8.elementsEqual("e\u{0301}".utf8) == true
                else { fail("unexpectedAdmission") }
                disposition = "ADMITTED"
            } catch let f as BundledFixtureEnvelope.Failure {
                guard f.rawValue == expected?.rawValue else { fail("wrongFailure") }
                disposition = "HOLD_" + f.rawValue
            }
        } else {
            guard test == "orphan" || test == "missingBackup" else { fail("missingUnexpected") }
            disposition = "HOLD_missing"
        }
        guard try legacyFile.readCurrent() == legacyImage else { fail("legacyChanged") }
        if let backupImage {
            guard try backupFile.readCurrent() == backupImage else { fail("backupChanged") }
        } else { guard case .absent = try backupFile.presence() else { fail("backupCreated") } }
        if let envelopeImage {
            guard try envelopeFile.readCurrent() == envelopeImage else { fail("envelopeChanged") }
        } else { guard case .absent = try envelopeFile.presence() else { fail("envelopeCreated") } }
        var names = ["legacy.fixture"]
        if backupImage != nil { names.append("legacy.backup") }
        if envelopeImage != nil { names.append("migration.envelope") }
        guard try FileManager.default.contentsOfDirectory(atPath: path).sorted() == names.sorted()
        else { fail("unexpectedFiles") }
        print("E02_ENVELOPE_OK case=\(test) result=\(disposition)")
    }
    static func main() {
        do { try run() }
        catch let f as IsolatedNoReplaceFile.Fault { fail(f.rawValue) }
        catch let f as BundledFixtureEnvelope.Failure { fail(f.rawValue) }
        catch { fail("unexpected") }
    }
}
