import Foundation
import Glibc

@main struct IsolatedPDFPairMigrationFixtures {
    static let digest = "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
    static let wrongDigest = String(repeating: "a", count: 64)
    static let primaryRaw = Data(#" { "bookmarks":[2,0], "page":1,"visited":[0,1] } "#.utf8)
    static let sideRaw = Data(#" { "line":1,"page":1,"reflow":true,"points":26 } "#.utf8)
    static let mismatchedSide = Data(#" { "line":1,"page":0,"reflow":true,"points":26 } "#.utf8)
    static let cases = ["complete","orphan","mismatch","missing","ambiguous"]

    static func deny(_ op: () throws -> Void) {
        do { try op(); preconditionFailure("unexpected migration initiation") }
        catch {}
    }

    // Synthetic fixture metadata only. No paths or owner details in receipts.
    // Independently check real fixed member dev/inode across distinct processes.
    static func identity(_ path: String, _ member: String) -> String {
        let dir = Glibc.open(path, O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC)
        precondition(dir >= 0)
        defer { _ = Glibc.close(dir) }
        var s = stat()
        let rc = fstatat(dir, member, &s, AT_SYMLINK_NOFOLLOW)
        if rc != 0 {
            precondition(errno == ENOENT)
            return "-"
        }
        precondition((s.st_mode & mode_t(S_IFMT)) == mode_t(S_IFREG))
        precondition((s.st_mode & mode_t(0o7777)) == mode_t(0o600))
        precondition(s.st_uid == geteuid() && s.st_nlink == 1)
        return "\(UInt64(s.st_dev)):\(UInt64(s.st_ino))"
    }

    static func receipt(_ p: String, _ s: String) -> String {
        [identity(p,"legacy.fixture"), identity(s,"legacy.fixture"),
         identity(p,"legacy.backup"), identity(s,"legacy.backup"),
         identity(p,"migration.envelope"), identity(s,"migration.envelope")].joined(separator: ",")
    }

    static func main() throws {
        let a = CommandLine.arguments
        precondition((a.count == 5 && a[1] == "writer") ||
                     (a.count == 7 && a[1] == "reader"))
        let name = a[2], p = a[3], s = a[4]
        precondition(cases.contains(name) && p != s)
        let pid = ProcessInfo.processInfo.processIdentifier
        let primary = try IsolatedNoReplaceFile(path: p, member: .legacy)
        let sidecar = try IsolatedNoReplaceFile(path: s, member: .legacy)
        let bp = try IsolatedNoReplaceFile(path: p, member: .backup)
        let bs = try IsolatedNoReplaceFile(path: s, member: .backup)
        let e = try IsolatedNoReplaceFile(path: p, member: .envelope)
        let extra = try IsolatedNoReplaceFile(path: s, member: .envelope)
        let rawSide = name == "mismatch" ? mismatchedSide : sideRaw
        let lines: Int? = name == "ambiguous" ? nil : 2
        func makeGate(_ expected: String = IsolatedPDFPairMigrationFixtures.digest) throws -> IsolatedPDFPairMigration {
            try IsolatedPDFPairMigration(primaryDirectory: p, sidecarDirectory: s,
                                          expectedDigest: expected, pageCount: 3,
                                          lineCount: lines)
        }
        func exactState() throws {
            let pImage = try primary.readCurrent()
            precondition(pImage.raw == primaryRaw)
            if name == "missing" {
                guard case .absent = try sidecar.presence() else { preconditionFailure("missing sidecar changed") }
            } else {
                let sImage = try sidecar.readCurrent()
                precondition(sImage.raw == rawSide)
            }
            guard case .absent = try extra.presence() else { preconditionFailure("unexpected side envelope") }
            if name == "complete" {
                let pBackup = try bp.readCurrent(), sBackup = try bs.readCurrent()
                let sImage = try sidecar.readCurrent()
                precondition(pBackup.raw == primaryRaw && sBackup.raw == sideRaw)
                precondition(pBackup != pImage && sBackup != sImage)
                let expected = try IsolatedPDFPairEnvelope.admit(primary: primaryRaw, sidecar: sideRaw,
                                                expectedDigest: digest, pageCount: 3, lineCount: 2).frame()
                let image = try e.readCurrent()
                precondition(image.raw == expected)
                let decoded = try IsolatedPDFPairEnvelope.decode(image.raw, expectedDigest: digest,
                                                            pageCount: 3, lineCount: 2)
                precondition(decoded.primary == primaryRaw && decoded.sidecar == sideRaw)
            } else if name == "orphan" {
                let pBackup = try bp.readCurrent()
                precondition(pBackup.raw == primaryRaw && pBackup != pImage)
                guard case .absent = try bs.presence(), case .absent = try e.presence()
                else { preconditionFailure("orphan repaired") }
            } else {
                guard case .absent = try bp.presence(), case .absent = try bs.presence(),
                      case .absent = try e.presence() else { preconditionFailure("invalid migration changed files") }
            }
        }
        if a[1] == "writer" {
            precondition(receipt(p,s) == "-,-,-,-,-,-")
            let pImage = try primary.publishNoReplace(primaryRaw)
            let sImage: IsolatedNoReplaceFile.Image?
            if name == "missing" { sImage = nil }
            else { sImage = try sidecar.publishNoReplace(rawSide) }
            let oldP = identity(p,"legacy.fixture"), oldS = identity(s,"legacy.fixture")
            let gate = try makeGate()
            if name == "complete" {
                precondition(gate.inspect() == .eligible)
                try gate.beginOnce()
                precondition(gate.inspect() == .complete)
                let finished = receipt(p,s)
                deny { try gate.beginOnce() }
                let fresh = try makeGate()
                deny { try fresh.beginOnce() }
                precondition(fresh.inspect() == .complete && receipt(p,s) == finished)
                // Atomic real no-replace must reject distinct bytes even when
                // explicitly attempted in this synthetic fixture.
                do { _ = try e.publishNoReplace(Data([0])); preconditionFailure("overwrite") }
                catch IsolatedNoReplaceFile.Fault.destinationExists {}
                precondition(receipt(p,s) == finished)
                let wrong = try makeGate(wrongDigest)
                precondition(wrong.inspect() == .hold)
                deny { try wrong.beginOnce() }
                precondition(receipt(p,s) == finished)
            } else if name == "orphan" {
                // Actual partial publication fixture, not a simulated crash.
                precondition(gate.inspect() == .eligible)
                _ = try bp.publishNoReplace(primaryRaw)
                let partial = receipt(p,s)
                precondition(gate.inspect() == .hold)
                deny { try gate.beginOnce() }
                let fresh = try makeGate()
                deny { try fresh.beginOnce() }
                precondition(fresh.inspect() == .hold && receipt(p,s) == partial)
            } else {
                let initial = receipt(p,s)
                precondition(gate.inspect() == .hold)
                deny { try gate.beginOnce() }
                deny { try gate.beginOnce() }
                precondition(receipt(p,s) == initial)
            }
            let pAfter = try primary.readCurrent()
            precondition(pAfter == pImage && oldP == identity(p,"legacy.fixture"))
            if let sImage {
                let sAfter = try sidecar.readCurrent()
                precondition(sAfter == sImage)
            }
            precondition(oldS == identity(s,"legacy.fixture"))
            try exactState()
            let status = name == "complete" ? "OK" : "HOLD"
            print("DUO_PDF_MIGRATION_WRITER_\(status) case=\(name) pid=\(pid) identity=\(receipt(p,s))")
        } else {
            guard let writer = Int32(a[5]), writer > 0, writer != pid
            else { preconditionFailure("distinct PID") }
            precondition(receipt(p,s) == a[6])
            let gate = try makeGate()
            let expected: IsolatedPDFPairMigration.State = name == "complete" ? .complete : .hold
            precondition(gate.inspect() == expected)
            try exactState()
            precondition(receipt(p,s) == a[6])
            let status = name == "complete" ? "OK" : "HOLD"
            print("DUO_PDF_MIGRATION_READER_\(status) case=\(name) pid=\(pid) identity=\(receipt(p,s))")
        }
    }
}
