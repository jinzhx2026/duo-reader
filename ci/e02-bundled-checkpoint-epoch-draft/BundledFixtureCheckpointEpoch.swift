import Foundation

/// One disposable Linux checkpoint epoch, after an actual validated two-command
/// chain. Prunes only four exact synthetic old receipt files. Cold uncertainty
/// never resumes cleanup; no production schema, external CAS or power-loss proof.
@MainActor final class BundledFixtureCheckpointEpoch {
    typealias D=BundledRootCommandDispatcher
    typealias C=BundledFixtureTwoCommandChain
    typealias E=BundledFixtureEnvelope
    typealias F=IsolatedNoReplaceFile
    enum State:Equatable { case admitted(UInt64,Data), hold }
    enum Cut:Equatable { case none, afterAck, afterOnePrune, beforeClean }
    private struct Stable:Equatable {
        let legacy:F.Image;let backup:F.Image;let current:F.Image
        let checkpoint:[F.Image] // pending, ack, clean in exact order
        let history:[F.Image]    // P3,A3,P4,A4 in exact order
        let revision:UInt64
    }
    private let key:String
    private let path:String
    private let legacy:F
    private let backup:F
    private let envelope:F
    private let old:[F]
    private let cp:[F]
    private let tail:[F]
    private let overwrite:IsolatedRecordFile
    private var held=false
    private static let base=["legacy.backup","legacy.fixture","migration.envelope"]
    private static let oldNames=["command.1.pending","command.1.ack","command.2.pending","command.2.ack"]
    private static let cpNames=["checkpoint.pending","checkpoint.ack","checkpoint.clean"]
    private static let tailNames=["command.3.pending","command.3.ack","command.4.pending","command.4.ack"]
    private static let pendingMagic=Data("DUO-FIXTURE-CHECKPOINT-3-PENDING\0".utf8)
    private static let ackMagic=Data("DUO-FIXTURE-CHECKPOINT-3-ACK\0".utf8)
    private static let cleanMagic=Data("DUO-FIXTURE-CHECKPOINT-3-CLEAN\0".utf8)
    private static let turnMagic=Data("DUO-FIXTURE-CHECKPOINT-TURN-P\0".utf8)
    private static let turnAckMagic=Data("DUO-FIXTURE-CHECKPOINT-TURN-A\0".utf8)
    private static let cap=1<<18
    init(path:String,key:String) throws {
        self.path=path;self.key=key
        _ = try E.Source.canonical(key)
        legacy=try F(path:path,member:.legacy);backup=try F(path:path,member:.backup)
        envelope=try F(path:path,member:.envelope);overwrite=try IsolatedRecordFile(path:path)
        old=try [.pending1,.ack1,.pending2,.ack2].map { try F(path:path,member:$0) }
        cp=try [.checkpointPending,.checkpointAck,.checkpointClean].map { try F(path:path,member:$0) }
        tail=try [.pending3,.ack3,.pending4,.ack4].map { try F(path:path,member:$0) }
    }
    private func names() throws -> [String] { try FileManager.default.contentsOfDirectory(atPath:path).sorted() }
    private func expected(_ tailCount:Int) -> [String] {
        (Self.base+Self.cpNames+Array(Self.tailNames.prefix(tailCount))).sorted()
    }
    private func basePrefix(legacy:Data,backup:Data) throws -> Data {
        Self.pendingMagic+(try E.digest(legacy))+(try E.digest(backup))
    }
    private func makeCheckpoint(legacy:Data,backup:Data,history:[F.Image],current:Data) throws -> Data {
        guard history.count==4 else { throw E.Failure.format }
        var raw=try basePrefix(legacy:legacy,backup:backup)
        for item in history { raw.append(try E.digest(item.raw)) }
        raw.append(current)
        guard raw.count<=Self.cap else { throw E.Failure.bounds }
        return raw
    }
    private func decodeCheckpoint(_ raw:Data,legacy:Data,backup:Data) throws -> Data {
        let prefix=try basePrefix(legacy:legacy,backup:backup)
        // Four fixed 32-byte digests of already verified/pruned receipt
        // images. Digests retain audit identity, not old restorable contents.
        let header=prefix.count+4*32
        guard raw.count<=Self.cap,raw.count>header,raw.prefix(prefix.count)==prefix
        else { throw E.Failure.format }
        let base=Data(raw.dropFirst(header))
        guard try E.admit(base,legacy:legacy,backup:backup,key:key).header.revision==3
        else { throw E.Failure.revision }
        return base
    }
    private func checkpointAck(pending:Data,base:Data) throws -> Data {
        Self.ackMagic+(try E.digest(pending))+(try E.digest(base))
    }
    private func checkpointClean(pending:Data,ack:Data,base:Data) throws -> Data {
        Self.cleanMagic+(try E.digest(pending))+(try E.digest(ack))+(try E.digest(base))
    }
    private func oldExact(_ images:[F.Image],from:Int) throws -> Bool {
        for i in from..<old.count { if try old[i].readCurrent() != images[i] { return false } }
        for i in 0..<from { guard case .absent = try old[i].presence() else { return false } }
        return true
    }
    private func stableBase(_ l:F.Image,_ b:F.Image,_ live:F.Image) throws -> Bool {
        try legacy.readCurrent()==l && backup.readCurrent()==b && envelope.readCurrent()==live
    }

    // Caller is the uninterrupted same synthetic root; no cold retry.
    // C.inspect genuinely verifies every old predecessor/receipt before
    // checkpoint; then exact identity/bytes remain checked through pruning.
    func compact(cut:Cut = .none) -> Bool {
        guard !held,let oldChain=try? C(path:path,key:key),
              case .admitted(let revision,let base)=oldChain.inspect(),revision==3
        else { return false }
        do {
            let l=try legacy.readCurrent(),b=try backup.readCurrent(),live=try envelope.readCurrent()
            let history=try old.map { try $0.readCurrent() }
            guard live.raw==base,try names()==(Self.base+Self.oldNames).sorted(),
                  oldChain.inspect() == .admitted(revision:3,envelope:base),
                  try stableBase(l,b,live),try oldExact(history,from:0)
            else { return false }
            let pendingBytes=try makeCheckpoint(legacy:l.raw,backup:b.raw,history:history,current:base)
            guard try decodeCheckpoint(pendingBytes,legacy:l.raw,backup:b.raw)==base,
                  case .absent = try cp[0].presence(),case .absent = try cp[1].presence(),
                  case .absent = try cp[2].presence() else { return false }
            // No failure after first attempted publication becomes retry-able.
            var complete=false
            defer { if !complete { held=true } }
            let pending=try cp[0].publishNoReplace(pendingBytes)
            guard pending.raw==pendingBytes,try cp[0].readCurrent()==pending,
                  try names()==(Self.base+Self.oldNames+[Self.cpNames[0]]).sorted(),
                  try stableBase(l,b,live),try oldExact(history,from:0)
            else { return false }
            let ackBytes=try checkpointAck(pending:pendingBytes,base:base)
            let ack=try cp[1].publishNoReplace(ackBytes)
            guard ack.raw==ackBytes,try cp[1].readCurrent()==ack,try cp[0].readCurrent()==pending,
                  try names()==(Self.base+Self.oldNames+Array(Self.cpNames.prefix(2))).sorted(),
                  try stableBase(l,b,live),try oldExact(history,from:0)
            else { return false }
            if cut == .afterAck { return false }
            for i in 0..<old.count {
                guard try stableBase(l,b,live),try oldExact(history,from:i),
                      try cp[0].readCurrent()==pending,try cp[1].readCurrent()==ack
                else { return false }
                try old[i].pruneRetiredCheckpointReceipt(expected:history[i])
                guard try oldExact(history,from:i+1),
                      try names()==(Self.base+Array(Self.oldNames.dropFirst(i+1))+Array(Self.cpNames.prefix(2))).sorted()
                else { return false }
                if i==0 && cut == .afterOnePrune { return false }
            }
            if cut == .beforeClean { return false }
            guard try stableBase(l,b,live),try oldExact(history,from:4),
                  try cp[0].readCurrent()==pending,try cp[1].readCurrent()==ack else { return false }
            let cleanBytes=try checkpointClean(pending:pendingBytes,ack:ackBytes,base:base)
            let clean=try cp[2].publishNoReplace(cleanBytes)
            guard clean.raw==cleanBytes,try cp[2].readCurrent()==clean,
                  inspect() == .admitted(3,base) else { return false }
            complete=true
            return true
        } catch { held=true;return false }
    }
    private func makeTurn(_ sequence:Int,before:Data,previous:Data,after:Data) throws -> Data {
        guard (3...4).contains(sequence) else { throw E.Failure.revision }
        let bytes=Self.turnMagic+Data([UInt8(sequence)])+(try E.digest(before))+(try E.digest(previous))+after
        guard bytes.count<=Self.cap else { throw E.Failure.bounds }
        return bytes
    }
    private func decodeTurn(_ raw:Data,sequence:Int,before:Data,previous:Data) throws -> Data {
        let prefix=Self.turnMagic+Data([UInt8(sequence)])+(try E.digest(before))+(try E.digest(previous))
        guard raw.count<=Self.cap,raw.count>prefix.count,raw.prefix(prefix.count)==prefix
        else { throw E.Failure.format }
        return Data(raw.dropFirst(prefix.count))
    }
    private func turnAck(_ sequence:Int,pending:Data,after:Data) throws -> Data {
        Self.turnAckMagic+Data([UInt8(sequence)])+(try E.digest(pending))+(try E.digest(after))
    }
    private func load() throws -> Stable {
        guard !held else { throw E.Failure.format }
        let visible=try names()
        guard let pairs=(0...2).first(where:{ visible==expected($0*2) }) else { throw E.Failure.format }
        let l=try legacy.readCurrent(),b=try backup.readCurrent(),live=try envelope.readCurrent()
        let checkpoint=try cp.map { try $0.readCurrent() }
        var before=try decodeCheckpoint(checkpoint[0].raw,legacy:l.raw,backup:b.raw)
        guard checkpoint[1].raw == (try checkpointAck(pending:checkpoint[0].raw,base:before)),
              checkpoint[2].raw == (try checkpointClean(pending:checkpoint[0].raw,ack:checkpoint[1].raw,base:before))
        else { throw E.Failure.format }
        var previous=checkpoint[2].raw,history:[F.Image]=[]
        for i in 0..<pairs {
            let p=try tail[2*i].readCurrent(),a=try tail[2*i+1].readCurrent(),sequence=i+3
            let after=try decodeTurn(p.raw,sequence:sequence,before:before,previous:previous)
            guard try E.admit(after,legacy:l.raw,backup:b.raw,key:key).header.revision==UInt64(sequence+1),
                  a.raw == (try turnAck(sequence,pending:p.raw,after:after))
            else { throw E.Failure.format }
            before=after;previous=a.raw;history += [p,a]
        }
        guard live.raw==before,try names()==visible,try stableBase(l,b,live) else { throw E.Failure.format }
        for i in cp.indices { guard try cp[i].readCurrent()==checkpoint[i] else { throw E.Failure.format } }
        for i in history.indices { guard try tail[i].readCurrent()==history[i] else { throw E.Failure.format } }
        return Stable(legacy:l,backup:b,current:live,checkpoint:checkpoint,history:history,revision:UInt64(3+pairs))
    }
    func inspect() -> State {
        guard let c=try? load() else { held=true;return .hold }
        return .admitted(c.revision,c.current.raw)
    }
    private func immutable(_ c:Stable) throws -> Bool {
        guard try legacy.readCurrent()==c.legacy,try backup.readCurrent()==c.backup else { return false }
        for i in cp.indices { if try cp[i].readCurrent() != c.checkpoint[i] { return false } }
        for i in c.history.indices { if try tail[i].readCurrent() != c.history[i] { return false } }
        return true
    }
    func commit(_ intent:D.Intent,omitAckForFixture:Bool=false) -> C.Outcome {
        guard let c=try? load() else { held=true;return .hold }
        guard c.revision==3 || c.revision==4 else { return .hold }
        do {
            let before=try overwrite.readCurrent()
            guard before.raw==c.current.raw,try envelope.readCurrent()==c.current,try load()==c
            else { return .hold }
            let admitted=try E.admit(before.raw,legacy:c.legacy.raw,backup:c.backup.raw,key:key)
            let raw:Data
            switch D.propose(currentRaw:admitted.header.current,key:key,intent:intent) {
            case .unchanged: return .unchanged
            case .rejected: return .rejected
            case .unsupported: return .unsupported
            case .proposed(let bytes): raw=bytes
            }
            guard raw != admitted.header.current else { return .hold }
            let h=admitted.header
            let after=E.wire(.init(version:h.version,revision:h.revision+1,key:h.key,sourceHash:h.sourceHash,
                baselineHash:h.baselineHash,current:raw))
            _ = try E.admit(after,legacy:c.legacy.raw,backup:c.backup.raw,key:key)
            let n=Int(c.revision),i=c.history.count,previous=c.history.last?.raw ?? c.checkpoint[2].raw
            let pBytes=try makeTurn(n,before:before.raw,previous:previous,after:after)
            let aBytes=try turnAck(n,pending:pBytes,after:after)
            guard try load()==c,try overwrite.readCurrent()==before,
                  case .absent = try tail[i].presence(),case .absent = try tail[i+1].presence()
            else { return .hold }
            var complete=false
            defer { if !complete { held=true } }
            let pending=try tail[i].publishNoReplace(pBytes)
            guard pending.raw==pBytes,try tail[i].readCurrent()==pending,
                  try names()==expected(i+1),try overwrite.readCurrent()==before,try immutable(c)
            else { return .uncertain }
            let published=try overwrite.publish(expected:before,replacement:after)
            guard published.raw==after,try overwrite.readCurrent()==published,
                  try envelope.readCurrent().raw==after,try tail[i].readCurrent()==pending,
                  try immutable(c),try names()==expected(i+1) else { return .uncertain }
            if omitAckForFixture { return .uncertain }
            let ack=try tail[i+1].publishNoReplace(aBytes)
            guard ack.raw==aBytes,try tail[i+1].readCurrent()==ack,try overwrite.readCurrent()==published,
                  try immutable(c) else { return .uncertain }
            let settled=try load()
            guard settled.revision==c.revision+1,settled.current.raw==after,
                  settled.legacy==c.legacy,settled.backup==c.backup,settled.checkpoint==c.checkpoint,
                  settled.history==c.history+[pending,ack] else { return .uncertain }
            complete=true;return .acknowledged
        } catch { held=true;return .uncertain }
    }
}
