import Foundation

/// One-command synthetic file bridge for the already actual Linux source APIs.
/// Not a root owner, App store, recovery implementation or power-loss guarantee.
/// No arbitrary replacement command. An immutable pending receipt fences the
/// sole actual rename attempt; a separate immutable ack records readback.
@MainActor
final class BundledFixtureCommandFileBridge {
    typealias D = BundledRootCommandDispatcher
    typealias E = BundledFixtureEnvelope
    enum State: Equatable { case initial(Data), settled(Data), hold }
    enum Outcome: Equatable { case acknowledged, unchanged, rejected, unsupported, hold, uncertain }
    private let path: String
    private let key: String
    private let source: E.Source
    private let legacy: IsolatedNoReplaceFile
    private let backup: IsolatedNoReplaceFile
    private let envelope: IsolatedNoReplaceFile
    private let pending: IsolatedNoReplaceFile
    private let ack: IsolatedNoReplaceFile
    private let overwrite: IsolatedRecordFile
    private var uncertain = false

    init(path: String, key: String) throws {
        self.path = path; self.key = key
        source = try E.Source.canonical(key)
        legacy = try IsolatedNoReplaceFile(path:path, member:.legacy)
        backup = try IsolatedNoReplaceFile(path:path, member:.backup)
        envelope = try IsolatedNoReplaceFile(path:path, member:.envelope)
        pending = try IsolatedNoReplaceFile(path:path, member:.pending)
        ack = try IsolatedNoReplaceFile(path:path, member:.ack)
        overwrite = try IsolatedRecordFile(path:path)
    }

    private static let initialNames = ["legacy.backup","legacy.fixture","migration.envelope"]
    private static let pendingName = "command.pending", ackName = "command.ack"
    private func names() throws -> [String] { try FileManager.default.contentsOfDirectory(atPath:path).sorted() }
    private func initialEnvelope(_ raw: Data) throws -> Data {
        E.wire(.init(version:1,revision:1,key:Data(key.utf8),sourceHash:source.identity,
            baselineHash:try E.digest(raw),current:raw))
    }
    private func updatedEnvelope(from header:E.Header, current:Data) throws -> Data {
        guard header.revision == 1 else { throw E.Failure.revision }
        return E.wire(.init(version:header.version,revision:2,key:header.key,sourceHash:header.sourceHash,
            baselineHash:header.baselineHash,current:current))
    }
    private func receipt(before:Data,after:Data,acknowledged:Bool) throws -> Data {
        // Fixed version, fixed 1→2 one-command receipt, key/source/baseline
        // are included inside both digested exact envelope byte images.
        let prefix = acknowledged ? "DUO-FIXTURE-COMMAND-1-ACK\0" : "DUO-FIXTURE-COMMAND-1-PENDING\0"
        return Data(prefix.utf8) + (try E.digest(before)) + (try E.digest(after))
    }
    // Test setup only. Fresh synthetic directory; no legacy defaults access.
    func seed(_ raw:Data) throws {
        guard try names().isEmpty else { throw E.Failure.format }
        let first = try initialEnvelope(raw)
        _ = try E.admit(first,legacy:raw,backup:raw,key:key)
        _ = try legacy.publishNoReplace(raw)
        _ = try backup.publishNoReplace(raw)
        _ = try envelope.publishNoReplace(first)
        guard inspect() == .initial(first) else { throw E.Failure.format }
    }

    // Read-only decision. Any missing/mismatched pair or unexpected artifact
    // is HOLD, including rev2 without both receipts and old rev1 with pending.
    // Settled means the observed valid single-command receipt, not durability
    // or proof that an acknowledgement reached a former UI.
    func inspect() -> State {
        guard !uncertain else { return .hold }
        do {
            let legacyImage = try legacy.readCurrent(), backupImage = try backup.readCurrent()
            let actual = try envelope.readCurrent()
            let admitted = try E.admit(actual.raw,legacy:legacyImage.raw,backup:backupImage.raw,key:key)
            let first = try initialEnvelope(backupImage.raw)
            if admitted.header.revision == 1 {
                guard actual.raw == first, try names() == Self.initialNames,
                      case .absent = try pending.presence(), case .absent = try ack.presence()
                else { return .hold }
                return .initial(actual.raw)
            }
            guard admitted.header.revision == 2,
                  try names() == (Self.initialNames+[Self.pendingName,Self.ackName]).sorted(),
                  case .present = try pending.presence(), case .present = try ack.presence()
            else { return .hold }
            guard try pending.readCurrent().raw == receipt(before:first,after:actual.raw,acknowledged:false),
                  try ack.readCurrent().raw == receipt(before:first,after:actual.raw,acknowledged:true)
            else { return .hold }
            return .settled(actual.raw)
        } catch { return .hold }
    }

    // One synthetic command only. No actual App lease or UI capability.
    // The omitAck flag is a controlled fixture checkpoint after genuine
    // publication/readback, not a fabricated write failure/crash.
    func commit(_ intent:D.Intent, omitAckForFixture:Bool = false) -> Outcome {
        guard case .initial(let initial) = inspect() else { return .hold }
        do {
            let before = try overwrite.readCurrent()
            guard before.raw == initial, try envelope.readCurrent().raw == initial else { return .hold }
            let legacyImage = try legacy.readCurrent(), backupImage = try backup.readCurrent()
            let old = try E.admit(before.raw,legacy:legacyImage.raw,backup:backupImage.raw,key:key)
            guard old.header.revision == 1 else { return .hold }
            let proposed:Data
            switch D.propose(currentRaw:old.header.current,key:key,intent:intent) {
            case .unchanged: return .unchanged
            case .rejected: return .rejected
            case .unsupported: return .unsupported
            case .proposed(let raw): proposed = raw
            }
            guard proposed != old.header.current else { return .hold }
            let after = try updatedEnvelope(from:old.header,current:proposed)
            _ = try E.admit(after,legacy:legacyImage.raw,backup:backupImage.raw,key:key)
            let pendingBytes = try receipt(before:initial,after:after,acknowledged:false)
            let ackBytes = try receipt(before:initial,after:after,acknowledged:true)
            guard try overwrite.readCurrent() == before,
                  try legacy.readCurrent() == legacyImage, try backup.readCurrent() == backupImage,
                  try names() == Self.initialNames else { return .hold }
            // From the first receipt write attempt, no retry or legacy fallback.
            // Acknowledgement cannot happen until the immutable pending record
            // and the actual rename + exact readback have both succeeded.
            var complete = false
            defer { if !complete { uncertain = true } }
            do {
                let prepared = try pending.publishNoReplace(pendingBytes)
                guard prepared.raw == pendingBytes, try pending.readCurrent() == prepared,
                      try overwrite.readCurrent() == before,
                      try legacy.readCurrent() == legacyImage, try backup.readCurrent() == backupImage
                else { return .uncertain }
                let written = try overwrite.publish(expected:before,replacement:after)
                guard written.raw == after, try overwrite.readCurrent() == written,
                      try envelope.readCurrent().raw == after,
                      try legacy.readCurrent() == legacyImage, try backup.readCurrent() == backupImage,
                      try pending.readCurrent() == prepared else { return .uncertain }
                if omitAckForFixture { return .uncertain }
                let acknowledged = try ack.publishNoReplace(ackBytes)
                guard acknowledged.raw == ackBytes, try ack.readCurrent() == acknowledged,
                      try overwrite.readCurrent() == written,
                      try envelope.readCurrent().raw == after,
                      try legacy.readCurrent() == legacyImage, try backup.readCurrent() == backupImage,
                      try pending.readCurrent() == prepared,
                      inspect() == .settled(after) else { return .uncertain }
                complete = true
                return .acknowledged
            } catch { return .uncertain }
        } catch { return .hold }
    }
}
