import Foundation

/// Disposable same-process Linux origin join only. Neither origin is inferred
/// from absent files. Actual creator and legacy handoff complete before this
/// facade accepts either. No production wire, App root, or recurring history.
@MainActor final class BundledFixtureJoinedOriginStore {
    typealias A=BundledLegacyPersistentDomainAdmission
    typealias C=BundledFixtureTwoCommandChain
    typealias E=BundledFixtureEnvelope
    typealias F=IsolatedNoReplaceFile
    typealias D=BundledRootCommandDispatcher
    typealias L=BundledFixtureStockLegacyHandoff
    typealias N=BundledFixtureExplicitNewRecord
    enum Origin:Equatable { case migrated, explicitlyCreated }
    enum Intent { case fixedPage(expected:Int,target:Int) }
    struct Projection:Equatable {
        let origin:Origin
        let sourceIdentity:Data
        let revision:UInt64
        let record:ReadingRecord
    }
    fileprivate struct NewChain:Equatable {
        let origin:F.Image
        let current:F.Image
        let pending:F.Image?
        let ack:F.Image?
        let raw:Data
        let revision:UInt64
    }
    fileprivate enum Proof:Equatable {
        case migrated(C.AuthoritySnapshot,A.Snapshot)
        case explicit(NewChain)
    }
    struct Snapshot:Equatable {
        let projection:Projection
        fileprivate let proof:Proof
        fileprivate let owner:UUID
    }
    enum Outcome:Equatable {
        case acknowledged(Snapshot), unchanged(Snapshot), rejected, hold, uncertain
    }
    private let owner=UUID()
    private let store:UserDefaults
    private let domain:String
    private let key:String
    private let path:String
    private let source:E.Source
    private let old:L
    private let chain:C
    // Access only exact original initial-wire parsing; no creation calls.
    private let decoder:N
    private let newOrigin:F
    private let newCurrent:F
    private let pending:F
    private let ack:F
    private let replace: IsolatedRecordFile
    private var origin:Origin?
    private var held=false
    private static let legacyNames=["legacy.backup","legacy.fixture","migration.envelope"]
    private static let newNames=["creation.origin","creation.record"]
    private static let newSettled=["creation.1.ack","creation.1.pending","creation.origin","creation.record"]
    private static let currentMagic=Data("DUO-JOINED-EXPLICIT-REVISION-2".utf8)
    private static let pendingMagic=Data("DUO-JOINED-EXPLICIT-PENDING-1".utf8)
    private static let ackMagic=Data("DUO-JOINED-EXPLICIT-ACK-1".utf8)
    init(store:UserDefaults,fixtureDomain:String,path:String,key:String)throws {
        self.store=store;domain=fixtureDomain;self.path=path;self.key=key
        source=try E.Source.canonical(key)
        old=try L(store:store,fixtureDomain:fixtureDomain,path:path,key:key)
        chain=try C(path:path,key:key)
        decoder=try N(store:store,fixtureDomain:fixtureDomain,path:path,key:key)
        newOrigin=try F(path:path,member:.creationOrigin);newCurrent=try F(path:path,member:.creationRecord)
        pending=try F(path:path,member:.creationPending);ack=try F(path:path,member:.creationAck)
        replace=try IsolatedRecordFile(path:path,member:.created)
    }
    private func names()throws->[String] { try FileManager.default.contentsOfDirectory(atPath:path).sorted() }
    private func absence()->Bool {
        if case .failure(.absent)=A.capture(key:key,store:store,fixtureDomain:domain) { return true }
        return false
    }
    private func capture()->A.Snapshot? {
        if case .success(let s)=A.capture(key:key,store:store,fixtureDomain:domain) { return s }
        return nil
    }
    private func checked(_ raw:Data)throws->ReadingRecord {
        guard let value=try? StrictReadingRecordJSON.readingRecord(from:raw),
              (0..<source.pageCount).contains(value.page) else { throw E.Failure.record }
        return value
    }
    private func migrationSnapshot()->Snapshot? {
        guard let legacy=capture(),let c=chain.authoritySnapshot(),old.inspect()==c.state,
              case .admitted(let revision,let wire)=c.state,
              let h=try? E.parse(wire),h.revision==revision,h.sourceHash==source.identity,
              h.key==Data(key.utf8),revision<=2,let r=try? checked(h.current),
              capture()==legacy,chain.authoritySnapshot()==c
        else { return nil }
        return Snapshot(projection:Projection(origin:.migrated,sourceIdentity:source.identity,revision:revision,record:r),
            proof:.migrated(c,legacy),owner:owner)
    }
    private static func frame(_ b:Data)->Data {
        var n=UInt64(b.count).bigEndian
        return withUnsafeBytes(of:&n){Data($0)}+b
    }
    private func revisionWire(origin:Data,raw:Data)throws->Data {
        let out=Self.currentMagic+(try E.digest(origin))+Self.frame(raw)
        guard out.count<=(1<<18) else { throw E.Failure.bounds };return out
    }
    private func revisionRaw(origin:Data,wire:Data)throws->Data {
        let prefix=Self.currentMagic+(try E.digest(origin))
        guard wire.count<=(1<<18),wire.starts(with:prefix) else { throw E.Failure.format }
        let rest=wire.dropFirst(prefix.count)
        guard rest.count>=8 else { throw E.Failure.bounds }
        let size=rest.prefix(8).reduce(UInt64(0)){($0<<8)|UInt64($1)}
        guard size>0,size<=1<<18,rest.count==8+Int(size) else { throw E.Failure.bounds }
        return Data(rest.dropFirst(8))
    }
    private func pendingWire(origin:Data,before:Data,after:Data)throws->Data {
        let out=Self.pendingMagic+(try E.digest(origin))+(try E.digest(before))+after
        guard out.count<=(1<<18) else { throw E.Failure.bounds };return out
    }
    private func ackWire(pending:Data,after:Data)throws->Data {
        Self.ackMagic+(try E.digest(pending))+(try E.digest(after))
    }
    // Fresh post-ACK admission reconstructs the origin's *exact* initial raw
    // via the actual creator parser. The first command is re-proposed using D,
    // not just a structurally valid arbitrary afterimage or guessed revision.
    private func explicitChain()throws->NewChain {
        guard absence() else { throw E.Failure.baseline }
        let found=try names()
        guard found==Self.newNames || found==Self.newSettled else { throw E.Failure.format }
        let o=try newOrigin.readCurrent(),c=try newCurrent.readCurrent(),initial=try decoder.originRaw(o.raw)
        let first=try decoder.currentWire(originBytes:o.raw,raw:initial)
        var p:F.Image?,a:F.Image?,raw=initial,revision:UInt64=1
        if found==Self.newSettled {
            let pp=try pending.readCurrent(),aa=try ack.readCurrent(),next=try revisionRaw(origin:o.raw,wire:c.raw)
            let oldRecord=try checked(initial),newRecord=try checked(next)
            guard case .proposed(let actual)=D.propose(currentRaw:initial,key:key,
                intent:.fixedPage(expected:oldRecord.page,target:newRecord.page)),actual==next,
                pp.raw == (try pendingWire(origin:o.raw,before:first,after:c.raw)),
                aa.raw == (try ackWire(pending:pp.raw,after:c.raw)),
                try pending.readCurrent()==pp,try ack.readCurrent()==aa
            else { throw E.Failure.format }
            p=pp;a=aa;raw=next;revision=2
        } else { guard c.raw==first else { throw E.Failure.format } }
        guard absence(),try names()==found,try newOrigin.readCurrent()==o,try newCurrent.readCurrent()==c
        else { throw E.Failure.format }
        return NewChain(origin:o,current:c,pending:p,ack:a,raw:raw,revision:revision)
    }
    private func explicitSnapshot(_ n:NewChain)throws->Snapshot {
        Snapshot(projection:Projection(origin:.explicitlyCreated,sourceIdentity:source.identity,revision:n.revision,record:try checked(n.raw)),
                 proof:.explicit(n),owner:owner)
    }
    func inspect()->Snapshot? {
        guard !held,let found=try? names() else { held=true;return nil }
        let actual:Snapshot?
        // Disjoint complete member sets only. No mixed origin, empty path,
        // orphan or implicit new/migrated source inference.
        if found==Self.newNames || found==Self.newSettled {
            actual=(try? explicitChain()).flatMap{try? explicitSnapshot($0)}
        } else if found==Self.legacyNames.sorted() ||
                  found==(Self.legacyNames+["command.1.pending","command.1.ack"]).sorted() {
            actual=migrationSnapshot()
        } else { actual=nil }
        guard let actual,origin.map({$0==actual.projection.origin}) ?? true else { held=true;return nil }
        origin=actual.projection.origin;return actual
    }
    private func nonwrite(_ result:Outcome,expected:Snapshot)->Outcome {
        guard inspect()==expected else { held=true;return .hold }
        return result
    }
    func commit(expected:Snapshot,intent:Intent)->Outcome {
        guard expected.owner==owner else { return .hold }
        guard inspect()==expected else { held=true;return .hold }
        // Bounded first changed command only. A second would require joined
        // retention, not reinterpretation of the initial creator format.
        let typed:D.Intent
        switch intent { case .fixedPage(let before,let target): typed = .fixedPage(expected:before,target:target) }
        guard expected.projection.revision==1 else { return .hold }
        switch expected.proof {
        case .migrated(let c,let baseline):
            guard capture()==baseline,chain.authoritySnapshot()==c else { held=true;return .hold }
            let result=chain.commitBound(typed,expected:c)
            switch result.outcome {
            case .acknowledged:
                guard let receipt=result.acknowledged,capture()==baseline,
                      let next=inspect(),case .migrated(let proof,let again)=next.proof,
                      proof==receipt,again==baseline,next.projection.revision==2 else { held=true;return .uncertain }
                return .acknowledged(next)
            case .unchanged: return nonwrite(.unchanged(expected),expected:expected)
            case .rejected,.unsupported: return nonwrite(.rejected,expected:expected)
            case .hold: held=true;return .hold
            case .uncertain: held=true;return .uncertain
            }
        case .explicit(let n):
            return commitNew(n,expected:expected,typed:typed)
        }
    }
    private func commitNew(_ n:NewChain,expected:Snapshot,typed:D.Intent)->Outcome {
        let afterRaw:Data
        switch D.propose(currentRaw:n.raw,key:key,intent:typed) {
        case .unchanged: return nonwrite(.unchanged(expected),expected:expected)
        case .rejected,.unsupported: return nonwrite(.rejected,expected:expected)
        case .proposed(let value): afterRaw=value
        }
        do {
            guard n.revision==1,n.pending==nil,n.ack==nil,afterRaw != n.raw else { return .hold }
            _=try checked(afterRaw)
            let before=try replace.readCurrent()
            guard before.raw==n.current.raw,try explicitChain()==n,
                  case .absent=try pending.presence(),case .absent=try ack.presence() else { held=true;return .hold }
            let after=try revisionWire(origin:n.origin.raw,raw:afterRaw)
            let pBytes=try pendingWire(origin:n.origin.raw,before:before.raw,after:after)
            let aBytes=try ackWire(pending:pBytes,after:after)
            var completed=false
            defer { if !completed { held=true } }
            do {
                let p=try pending.publishNoReplace(pBytes)
                let intermediate=(Self.newNames+["creation.1.pending"]).sorted()
                guard p.raw==pBytes,absence(),try pending.readCurrent()==p,try names()==intermediate,
                      try newOrigin.readCurrent()==n.origin,try newCurrent.readCurrent()==n.current,
                      try replace.readCurrent()==before else { return .uncertain }
                let published=try replace.publish(expected:before,replacement:after)
                let live=try newCurrent.readCurrent()
                guard published.raw==after,live.raw==after,live != n.current,absence(),
                      try replace.readCurrent()==published,try newOrigin.readCurrent()==n.origin,
                      try pending.readCurrent()==p,try names()==intermediate else { return .uncertain }
                let a=try ack.publishNoReplace(aBytes)
                guard a.raw==aBytes,try ack.readCurrent()==a,try replace.readCurrent()==published,
                      absence(),try newCurrent.readCurrent()==live else { return .uncertain }
                let settled=try explicitChain()
                guard settled.origin==n.origin,settled.current==live,settled.pending==p,settled.ack==a,
                      settled.raw==afterRaw,settled.revision==2,
                      let result=try? explicitSnapshot(settled),inspect()==result
                else { return .uncertain }
                completed=true;return .acknowledged(result)
            } catch { return .uncertain }
        } catch { held=true;return .hold }
    }
}
