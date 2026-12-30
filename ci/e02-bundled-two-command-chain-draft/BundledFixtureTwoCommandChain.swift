import Foundation

/// Two-command Linux synthetic receipt chain, no actual App owner or migration.
/// The only mutable name is the current envelope. Immutable pending receipts
/// carry the exact proposed envelope, so a fresh process can reconstruct and
/// re-admit every predecessor rather than trust revision counters alone.
@MainActor
final class BundledFixtureTwoCommandChain {
    typealias D = BundledRootCommandDispatcher
    typealias E = BundledFixtureEnvelope
    typealias F = IsolatedNoReplaceFile
    enum State: Equatable { case admitted(revision: UInt64, envelope: Data), hold }
    enum Outcome: Equatable { case acknowledged, unchanged, rejected, unsupported, hold, uncertain }
    private struct Chain: Equatable {
        let legacy: F.Image
        let backup: F.Image
        let current: F.Image
        let revision: UInt64
        let receipts: [F.Image] // ordered P1,A1,P2,A2, all exact bytes and identity
    }
    private let path: String
    private let key: String
    private let source: E.Source
    private let legacy: F
    private let backup: F
    private let envelope: F
    private let markers: [F]
    private let overwrite: IsolatedRecordFile
    private var uncertain = false
    private static let base = ["legacy.backup","legacy.fixture","migration.envelope"]
    private static let markerNames = ["command.1.pending","command.1.ack","command.2.pending","command.2.ack"]
    private static let pendingMagic = Data("DUO-FIXTURE-CHAIN-P1\0".utf8)
    private static let ackMagic = Data("DUO-FIXTURE-CHAIN-A1\0".utf8)

    init(path: String, key: String) throws {
        self.path=path; self.key=key; source=try E.Source.canonical(key)
        legacy=try F(path:path,member:.legacy)
        backup=try F(path:path,member:.backup)
        envelope=try F(path:path,member:.envelope)
        markers=try [.pending1,.ack1,.pending2,.ack2].map { try F(path:path,member:$0) }
        overwrite=try IsolatedRecordFile(path:path)
    }
    private func names() throws -> [String] { try FileManager.default.contentsOfDirectory(atPath:path).sorted() }
    private func expectedNames(_ count:Int) -> [String] {
        (Self.base + Array(Self.markerNames.prefix(count))).sorted()
    }
    private func initialEnvelope(_ raw:Data) throws -> Data {
        E.wire(.init(version:1,revision:1,key:Data(key.utf8),sourceHash:source.identity,
            baselineHash:try E.digest(raw),current:raw))
    }
    private func nextEnvelope(_ h:E.Header, current:Data) throws -> Data {
        guard h.revision == 1 || h.revision == 2 else { throw E.Failure.revision }
        return E.wire(.init(version:h.version,revision:h.revision+1,key:h.key,sourceHash:h.sourceHash,
            baselineHash:h.baselineHash,current:current))
    }
    private func previousAckHash(_ previous:Data?) throws -> Data {
        if let previous { return try E.digest(previous) }
        return Data(repeating:0,count:32)
    }
    private func makePending(_ sequence:Int, before:Data, previousAck:Data?, after:Data) throws -> Data {
        guard (1...2).contains(sequence), (sequence == 1) == (previousAck == nil) else { throw E.Failure.revision }
        let out = Self.pendingMagic + Data([UInt8(sequence)]) + (try E.digest(before)) +
            (try previousAckHash(previousAck)) + after
        guard out.count <= (1<<18) else { throw E.Failure.bounds }
        return out
    }
    private func decodePending(_ p:Data, sequence:Int, before:Data, previousAck:Data?) throws -> Data {
        let prefix = Self.pendingMagic + Data([UInt8(sequence)]) + (try E.digest(before)) +
            (try previousAckHash(previousAck))
        guard p.count <= (1<<18), p.count > prefix.count, p.prefix(prefix.count) == prefix else { throw E.Failure.format }
        return Data(p.dropFirst(prefix.count))
    }
    private func makeAck(_ sequence:Int, pending:Data, after:Data) throws -> Data {
        Self.ackMagic + Data([UInt8(sequence)]) + (try E.digest(pending)) + (try E.digest(after))
    }

    // No receipt repair or fallback. The whole current chain is re-read and
    // each exact predecessor image is re-admitted from immutable receipts.
    private func loadChain() throws -> Chain {
        guard !uncertain else { throw E.Failure.format }
        let found=try names()
        guard let pairs=(0...2).first(where:{ found == expectedNames($0*2) }) else { throw E.Failure.format }
        let l=try legacy.readCurrent(), b=try backup.readCurrent(), live=try envelope.readCurrent()
        var earlier=try initialEnvelope(b.raw)
        _ = try E.admit(earlier,legacy:l.raw,backup:b.raw,key:key)
        var history:[F.Image]=[]
        var previousAck:Data?=nil
        if pairs > 0 {
            for n in 1...pairs {
                let p=try markers[2*n-2].readCurrent(), a=try markers[2*n-1].readCurrent()
                let after=try decodePending(p.raw,sequence:n,before:earlier,previousAck:previousAck)
                let admitted=try E.admit(after,legacy:l.raw,backup:b.raw,key:key)
                guard admitted.header.revision == UInt64(n+1),
                      a.raw == (try makeAck(n,pending:p.raw,after:after)) else { throw E.Failure.revision }
                earlier=after; previousAck=a.raw; history += [p,a]
            }
        }
        guard live.raw == earlier, try names()==found,
              try legacy.readCurrent()==l, try backup.readCurrent()==b, try envelope.readCurrent()==live
        else { throw E.Failure.format }
        for (i,h) in history.enumerated() { guard try markers[i].readCurrent()==h else { throw E.Failure.format } }
        return Chain(legacy:l,backup:b,current:live,revision:UInt64(pairs+1),receipts:history)
    }
    func inspect() -> State {
        guard let chain=try? loadChain() else { return .hold }
        return .admitted(revision:chain.revision,envelope:chain.current.raw)
    }

    func seed(_ raw:Data) throws {
        guard try names().isEmpty else { throw E.Failure.format }
        let first=try initialEnvelope(raw)
        _ = try E.admit(first,legacy:raw,backup:raw,key:key)
        _ = try legacy.publishNoReplace(raw); _ = try backup.publishNoReplace(raw); _ = try envelope.publishNoReplace(first)
        guard inspect() == .admitted(revision:1,envelope:first) else { throw E.Failure.format }
    }
    private func immutableHistory(_ chain:Chain) throws -> Bool {
        guard try legacy.readCurrent()==chain.legacy, try backup.readCurrent()==chain.backup else { return false }
        for (i,h) in chain.receipts.enumerated() { guard try markers[i].readCurrent()==h else { return false } }
        return true
    }

    // Bounded only to two acknowledged commands. Test omitAck leaves the
    // second (or first) genuine published bytes with unresolved pending.
    // Never deletes any receipt or retries a publication.
    func commit(_ intent:D.Intent, omitAckForFixture:Bool=false) -> Outcome {
        guard let chain=try? loadChain(), chain.revision<=2 else { return .hold }
        do {
            let before=try overwrite.readCurrent()
            guard before.raw==chain.current.raw, try envelope.readCurrent()==chain.current,
                  try loadChain()==chain else { return .hold }
            let admitted=try E.admit(before.raw,legacy:chain.legacy.raw,backup:chain.backup.raw,key:key)
            guard admitted.header.revision==chain.revision else { return .hold }
            let candidate:Data
            switch D.propose(currentRaw:admitted.header.current,key:key,intent:intent) {
            case .unchanged: return .unchanged
            case .rejected: return .rejected
            case .unsupported: return .unsupported
            case .proposed(let raw): candidate=raw
            }
            guard candidate != admitted.header.current else { return .hold }
            let after=try nextEnvelope(admitted.header,current:candidate)
            _ = try E.admit(after,legacy:chain.legacy.raw,backup:chain.backup.raw,key:key)
            let n=Int(chain.revision), i=chain.receipts.count
            let pBytes=try makePending(n,before:before.raw,previousAck:chain.receipts.last?.raw,after:after)
            let aBytes=try makeAck(n,pending:pBytes,after:after)
            guard try overwrite.readCurrent()==before, try loadChain()==chain,
                  case .absent = try markers[i].presence(), case .absent = try markers[i+1].presence()
            else { return .hold }
            var complete=false
            defer { if !complete { uncertain=true } }
            do {
                let pending=try markers[i].publishNoReplace(pBytes)
                guard pending.raw==pBytes, try markers[i].readCurrent()==pending,
                      try names()==expectedNames(i+1), try overwrite.readCurrent()==before,
                      try immutableHistory(chain) else { return .uncertain }
                let published=try overwrite.publish(expected:before,replacement:after)
                guard published.raw==after, try overwrite.readCurrent()==published,
                      try envelope.readCurrent().raw==after, try markers[i].readCurrent()==pending,
                      try immutableHistory(chain), try names()==expectedNames(i+1) else { return .uncertain }
                if omitAckForFixture { return .uncertain }
                let ack=try markers[i+1].publishNoReplace(aBytes)
                guard ack.raw==aBytes, try markers[i+1].readCurrent()==ack,
                      try overwrite.readCurrent()==published, try immutableHistory(chain) else { return .uncertain }
                let settled=try loadChain()
                guard settled.revision==chain.revision+1, settled.current.raw==after,
                      settled.legacy==chain.legacy, settled.backup==chain.backup,
                      settled.receipts==chain.receipts+[pending,ack] else { return .uncertain }
                complete=true
                return .acknowledged
            } catch { return .uncertain }
        } catch { return .hold }
    }
}
