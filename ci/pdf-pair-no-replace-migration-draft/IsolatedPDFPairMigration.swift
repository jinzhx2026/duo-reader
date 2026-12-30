import Foundation

/// Linux-only one-shot fixture coordinator using real no-replace file members.
/// No production migration, UserDefaults access or authorization of actual data.
final class IsolatedPDFPairMigration {
    enum State: Equatable { case eligible, complete, hold }
    enum Fault: Error { case notEligible, changed }
    typealias Image = IsolatedNoReplaceFile.Image

    private let primary: IsolatedNoReplaceFile
    private let sidecar: IsolatedNoReplaceFile
    private let primaryBackup: IsolatedNoReplaceFile
    private let sidecarBackup: IsolatedNoReplaceFile
    private let envelope: IsolatedNoReplaceFile
    private let extraEnvelope: IsolatedNoReplaceFile
    private let digest: String
    private let pageCount: Int
    private let lineCount: Int?
    private var attempted = false

    init(primaryDirectory: String, sidecarDirectory: String, expectedDigest: String,
         pageCount: Int, lineCount: Int?) throws {
        guard primaryDirectory != sidecarDirectory else { throw Fault.notEligible }
        primary = try IsolatedNoReplaceFile(path: primaryDirectory, member: .legacy)
        sidecar = try IsolatedNoReplaceFile(path: sidecarDirectory, member: .legacy)
        primaryBackup = try IsolatedNoReplaceFile(path: primaryDirectory, member: .backup)
        sidecarBackup = try IsolatedNoReplaceFile(path: sidecarDirectory, member: .backup)
        envelope = try IsolatedNoReplaceFile(path: primaryDirectory, member: .envelope)
        extraEnvelope = try IsolatedNoReplaceFile(path: sidecarDirectory, member: .envelope)
        digest = expectedDigest
        self.pageCount = pageCount
        self.lineCount = lineCount
    }

    private func frame(_ p: Image, _ s: Image) throws -> Data {
        try IsolatedPDFPairEnvelope.admit(primary: p.raw, sidecar: s.raw,
                                          expectedDigest: digest, pageCount: pageCount,
                                          lineCount: lineCount).frame()
    }

    /// A read-only classification, not a restart or migration command.
    func inspect() -> State {
        do {
            guard case .present = try primary.presence(),
                  case .present = try sidecar.presence(),
                  case .absent = try extraEnvelope.presence() else { return .hold }
            let p = try primary.readCurrent(), s = try sidecar.readCurrent()
            let expected = try frame(p,s)
            if case .absent = try primaryBackup.presence(),
               case .absent = try sidecarBackup.presence(),
               case .absent = try envelope.presence() {
                guard try primary.readCurrent() == p, try sidecar.readCurrent() == s
                else { return .hold }
                return .eligible
            }
            guard case .present = try primaryBackup.presence(),
                  case .present = try sidecarBackup.presence(),
                  case .present = try envelope.presence() else { return .hold }
            let bp = try primaryBackup.readCurrent(), bs = try sidecarBackup.readCurrent()
            let e = try envelope.readCurrent()
            guard bp.raw == p.raw, bs.raw == s.raw, bp != p, bs != s,
                  e.raw == expected else { return .hold }
            let admitted = try IsolatedPDFPairEnvelope.decode(e.raw, expectedDigest: digest,
                                                            pageCount: pageCount, lineCount: lineCount)
            guard admitted.primary == p.raw, admitted.sidecar == s.raw,
                  try primary.readCurrent() == p, try sidecar.readCurrent() == s,
                  try primaryBackup.readCurrent() == bp, try sidecarBackup.readCurrent() == bs,
                  try envelope.readCurrent() == e else { return .hold }
            return .complete
        } catch { return .hold }
    }

    /// Explicit synthetic fixture intent, at most once in this instance.
    /// Any existing publication or partial baseline prevents new initiation.
    /// No cleanup, overwrite, repair, retry, or rollback on an uncertain error.
    func beginOnce() throws {
        guard !attempted else { throw Fault.notEligible }
        attempted = true
        guard inspect() == .eligible else { throw Fault.notEligible }
        let p = try primary.readCurrent(), s = try sidecar.readCurrent()
        let expected = try frame(p,s)
        guard case .absent = try primaryBackup.presence(),
              case .absent = try sidecarBackup.presence(),
              case .absent = try envelope.presence(),
              case .absent = try extraEnvelope.presence(),
              try primary.readCurrent() == p, try sidecar.readCurrent() == s
        else { throw Fault.changed }
        let bp = try primaryBackup.publishNoReplace(p.raw)
        guard bp.raw == p.raw, bp != p, try primary.readCurrent() == p,
              try sidecar.readCurrent() == s else { throw Fault.changed }
        let bs = try sidecarBackup.publishNoReplace(s.raw)
        guard bs.raw == s.raw, bs != s, try primary.readCurrent() == p,
              try sidecar.readCurrent() == s,
              try primaryBackup.readCurrent() == bp, try sidecarBackup.readCurrent() == bs
        else { throw Fault.changed }
        let e = try envelope.publishNoReplace(expected)
        guard e.raw == expected, try primary.readCurrent() == p,
              try sidecar.readCurrent() == s, try primaryBackup.readCurrent() == bp,
              try sidecarBackup.readCurrent() == bs, try envelope.readCurrent() == e,
              inspect() == .complete else { throw Fault.changed }
    }
}
