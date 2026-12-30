import Foundation

/// Dormant isolated explicit first-record creation; never migration.
/// Absence is a state requiring independent UI authorization, NOT evidence
/// that the installation/book has never had data. No production schema/App.
@MainActor final class BundledFixtureExplicitNewRecord {
    typealias A = BundledLegacyPersistentDomainAdmission
    typealias F = IsolatedNoReplaceFile
    typealias E = BundledFixtureEnvelope
    enum State: Equatable { case needsExplicitCreation, created(Data), hold }
    enum Choice { case explicitNewProgress, recoveryInstead }
    final class BookPick {
        fileprivate let window:UUID
        fileprivate let scene:UUID
        fileprivate init(window:UUID,scene:UUID) { self.window=window;self.scene=scene }
    }
    final class Authorization {
        fileprivate let pick:BookPick
        fileprivate init(pick:BookPick) { self.pick=pick }
    }
    private struct Prepared {
        let pick:BookPick
        let origin:F.Image
        let recordWire:Data
        let raw:Data
    }
    private static let originMagic=Data("DUO-EXPLICIT-NEW-ORIGIN-1".utf8)
    private static let currentMagic=Data("DUO-EXPLICIT-NEW-RECORD-1".utf8)
    private let store:UserDefaults
    private let domain:String
    private let key:String
    private let path:String
    private let source:E.Source
    private let origin:F
    private let current:F
    private var pick:BookPick?
    private var authorized:Authorization?
    private var prepared:Prepared?
    private var held=false
    private var seenCreated=false

    init(store:UserDefaults,fixtureDomain:String,path:String,key:String) throws {
        self.store=store;self.domain=fixtureDomain;self.path=path;self.key=key
        source=try E.Source.canonical(key)
        origin=try F(path:path,member:.creationOrigin)
        current=try F(path:path,member:.creationRecord)
    }
    private func names() throws -> [String] { try FileManager.default.contentsOfDirectory(atPath:path).sorted() }
    private func exactAbsence() -> Bool {
        // Invalid domain, key, wrong type, malformed or any legacy value:
        // all fail. Registered fallback alone does not establish provenance.
        if case .failure(.absent) = A.capture(key:key,store:store,fixtureDomain:domain) { return true }
        return false
    }
    private static func frame(_ bytes:Data) -> Data {
        var n=UInt64(bytes.count).bigEndian
        return withUnsafeBytes(of:&n) { Data($0) }+bytes
    }
    private var originPrefix:Data {
        Self.originMagic+Self.frame(Data(key.utf8))+source.identity
    }
    private func defaultRaw() throws -> Data {
        let raw=try JSONEncoder().encode(ReadingRecord(page:0))
        guard try S.readingRecord(from:raw)==ReadingRecord(page:0) else { throw E.Failure.record }
        return raw
    }
    private typealias S=StrictReadingRecordJSON
    private func originRaw(_ bytes:Data) throws -> Data {
        let prefix=originPrefix
        guard bytes.count>=prefix.count+8,bytes.count<=(1<<18),
              bytes.prefix(prefix.count)==prefix else { throw E.Failure.format }
        let rest=bytes.dropFirst(prefix.count)
        let count=rest.prefix(8).reduce(UInt64(0)) { ($0 << 8)|UInt64($1) }
        guard count>0,count<=1<<18,rest.count==8+Int(count) else { throw E.Failure.bounds }
        let raw=Data(rest.dropFirst(8))
        guard try S.readingRecord(from:raw)==ReadingRecord(page:0) else { throw E.Failure.record }
        return raw
    }
    private func currentWire(originBytes:Data,raw:Data) throws -> Data {
        // Explicit-new origin digest, not legacy backup or migration magic.
        Self.currentMagic+(try E.digest(originBytes))+Self.frame(raw)
    }
    func inspect() -> State {
        guard !held else { return .hold }
        guard exactAbsence(),let visible=try? names() else { held=true;return .hold }
        if visible.isEmpty {
            guard !seenCreated,prepared==nil else { held=true;return .hold }
            return .needsExplicitCreation
        }
        if prepared != nil && visible==["creation.origin"] { return .hold }
        guard prepared==nil,visible==["creation.origin","creation.record"],
              let o=try? origin.readCurrent(),let c=try? current.readCurrent(),
              let raw=try? originRaw(o.raw),let expected=try? currentWire(originBytes:o.raw,raw:raw),
              c.raw==expected,exactAbsence(),(try? names())==visible,
              (try? origin.readCurrent())==o,(try? current.readCurrent())==c
        else { held=true;return .hold }
        seenCreated=true
        return .created(raw)
    }
    // Actual App must designate genuine active book-pick/recovery UI. These
    // opaque capabilities model synthetic explicit user-choice evidence only.
    // Ordinary picking/opening/preview alone never writes.
    func designatePick(window:UUID,scene:UUID) -> BookPick? {
        guard prepared==nil else { return nil }
        authorized=nil;pick=nil
        guard inspect() == .needsExplicitCreation else { return nil }
        let new=BookPick(window:window,scene:scene)
        pick=new;return new
    }
    func authorize(_ offered:BookPick,choice:Choice) -> Authorization? {
        guard pick === offered,authorized==nil,prepared==nil else { return nil }
        guard inspect() == .needsExplicitCreation else { pick=nil;return nil }
        switch choice {
        case .recoveryInstead: pick=nil;return nil
        case .explicitNewProgress:
            let token=Authorization(pick:offered);authorized=token
            return token
        }
    }
    func prepare(_ token:Authorization) -> Bool {
        guard authorized === token,pick === token.pick,prepared==nil else { return false }
        authorized=nil
        guard inspect() == .needsExplicitCreation else { pick=nil;return false }
        do {
            let raw=try defaultRaw()
            let bytes=originPrefix+Self.frame(raw)
            let wire=try currentWire(originBytes:bytes,raw:raw)
            guard exactAbsence(),try names().isEmpty,
                  case .absent = try origin.presence(),case .absent = try current.presence()
            else { held=true;return false }
            let actual=try origin.publishNoReplace(bytes)
            guard actual.raw==bytes,try origin.readCurrent()==actual,
                  try originRaw(actual.raw)==raw,try names()==["creation.origin"]
            else { held=true;return false }
            prepared=Prepared(pick:token.pick,origin:actual,recordWire:wire,raw:raw)
            return true
        } catch { held=true;return false }
    }
    // Only this same uninterrupted operation can complete its own origin.
    // New process/instance cannot resume an orphan or auto-create anything.
    func finish() -> Bool {
        guard !held,let p=prepared,pick === p.pick else { return false }
        prepared=nil;pick=nil
        do {
            guard exactAbsence(),try names()==["creation.origin"],
                  try origin.readCurrent()==p.origin,case .absent = try current.presence(),
                  exactAbsence() else { held=true;return false }
            let result=try current.publishNoReplace(p.recordWire)
            guard result.raw==p.recordWire,try current.readCurrent()==result,
                  try origin.readCurrent()==p.origin,inspect() == .created(p.raw)
            else { held=true;return false }
            return true
        } catch { held=true;return false }
    }
    func sceneInactive(window:UUID,scene:UUID) {
        guard let active=pick,active.window==window,active.scene==scene else { return }
        if prepared != nil { held=true } // orphan retained; no rollback
        pick=nil;authorized=nil;prepared=nil
    }
}
