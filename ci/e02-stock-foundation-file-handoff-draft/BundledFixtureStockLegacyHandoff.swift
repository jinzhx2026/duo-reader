import Foundation

/// Dormant same-process real Foundation-to-file handoff for a disposable
/// synthetic fixture. Not production migration, durable owner or App store.
/// The source exists only in the random suite; the fixture legacy file is a
/// copied baseline witness, not a second authoritative store.
@MainActor final class BundledFixtureStockLegacyHandoff {
    typealias A=BundledLegacyPersistentDomainAdmission
    typealias F=IsolatedNoReplaceFile
    typealias E=BundledFixtureEnvelope
    typealias C=BundledFixtureTwoCommandChain
    private struct Prepared { let raw:Data; let legacy:F.Image; let backup:F.Image; let envelope:Data }
    private let store:UserDefaults
    private let domain:String
    private let key:String
    private let path:String
    private let source:E.Source
    private let legacy:F
    private let backup:F
    private let envelope:F
    private let chain:C
    private var prepared:Prepared?
    private var held=false
    init(store:UserDefaults,fixtureDomain:String,path:String,key:String) throws {
        self.store=store; domain=fixtureDomain; self.path=path; self.key=key
        source=try E.Source.canonical(key)
        legacy=try F(path:path,member:.legacy)
        backup=try F(path:path,member:.backup)
        envelope=try F(path:path,member:.envelope)
        chain=try C(path:path,key:key)
    }
    private func names() throws -> [String] { try FileManager.default.contentsOfDirectory(atPath:path).sorted() }
    private static func canonicalText(_ key:String) -> LibraryText? {
        switch Data(key.utf8) {
        case Data("reader.sample.mist".utf8): return .harbor
        case Data("reader.sample.river".utf8): return .river
        case Data("reader.sample.night".utf8): return .night
        case Data("reader.sample.hills".utf8): return .maps
        default: return nil
        }
    }
    private static func exact(_ a:String,_ b:String) -> Bool { a.utf8.elementsEqual(b.utf8) }
    // Exact donor body from actual BundledLibrarySourceAdmission, without
    // inventing a displayed owner or mounted note as migration authority.
    private static func uniqueLiteral(_ quote: String, in page: String) -> String? {
        guard !quote.isEmpty else { return nil }
        var found: String?
        for start in page.indices where page[start...].utf8.starts(with: quote.utf8) {
            guard let end = page.utf8.index(start, offsetBy: quote.utf8.count,
                                            limitedBy: page.utf8.endIndex),
                  end == page.endIndex || page.indices.contains(end) else { continue }
            let actual = String(page[start..<end])
            guard exact(actual, quote) else { continue }
            guard found == nil else { return nil }
            found = actual
        }
        return found
    }

    private func admittedRaw() -> Data? {
        guard case .success(let a)=A.capture(key:key,store:store,fixtureDomain:domain),
              let text=Self.canonicalText(key),text.pages.count==source.pageCount,
              a.record.continuous != true,a.record.flowPosition==nil,
              a.record.flowPoints==nil,a.record.passageBookmarks.isEmpty,
              a.record.paragraphCount==nil,a.record.extracts==nil,
              ReadingWindow(count:source.pageCount,spread:true,anchor:a.record.page).anchor==a.record.page,
              ReadingWindow(count:source.pageCount,spread:false,anchor:a.record.page).anchor==a.record.page
        else { return nil }
        // Conservative fixed-only migration, no rewrite of stale source
        // proof, imported provenance or saved continuous state. HOLD only.
        for (page,note) in a.record.notes {
            guard text.pages.indices.contains(page),
                  Self.uniqueLiteral(note.quote,in:text.pages[page]) != nil,
                  note.capturedRevision==nil,note.evidenceTerms==nil else { return nil }
            if let subject=note.subject {
                let matches=text.subjects.filter { $0==subject }
                guard matches.count==1,let exact=matches.first,Self.exact(exact,subject),
                      Self.uniqueLiteral(exact,in:note.quote) != nil else { return nil }
            }
        }
        return a.raw
    }
    // Only this same live instance may finish a prepared operation. No raw
    // bearer or externally constructed authorization; interrupted orphan HOLD.
    func prepare() -> Bool {
        guard !held,prepared==nil,(try? names().isEmpty)==true,
              let raw=admittedRaw() else { return false }
        do {
            let bytes=E.wire(.init(version:1,revision:1,key:Data(key.utf8),
                sourceHash:source.identity,baselineHash:try E.digest(raw),current:raw))
            _ = try E.admit(bytes,legacy:raw,backup:raw,key:key)
            guard admittedRaw()==raw,try names().isEmpty else { return false }
            let l=try legacy.publishNoReplace(raw)
            let b=try backup.publishNoReplace(raw)
            guard l.raw==raw,b.raw==raw,try legacy.readCurrent()==l,try backup.readCurrent()==b,
                  try names()==["legacy.backup","legacy.fixture"] else { held=true;return false }
            prepared=Prepared(raw:raw,legacy:l,backup:b,envelope:bytes)
            return true
        } catch { held=true;return false }
    }
    func finish() -> Bool {
        guard !held,let p=prepared else { return false }
        prepared=nil
        do {
            guard admittedRaw()==p.raw,try legacy.readCurrent()==p.legacy,try backup.readCurrent()==p.backup,
                  try names()==["legacy.backup","legacy.fixture"],
                  case .absent = try envelope.presence(),admittedRaw()==p.raw
            else { held=true;return false }
            let actual=try envelope.publishNoReplace(p.envelope)
            guard actual.raw==p.envelope,try envelope.readCurrent()==actual,
                  admittedRaw()==p.raw,try legacy.readCurrent()==p.legacy,try backup.readCurrent()==p.backup,
                  chain.inspect() == .admitted(revision:1,envelope:p.envelope)
            else { held=true;return false }
            return true
        } catch { held=true;return false }
    }
    // Every open/followup starts at actual persistent source. Raw mismatch
    // (including delete/registration-only) cannot fall back to synthetic file.
    func inspect() -> C.State {
        guard !held,prepared==nil,let now=admittedRaw(),
              let l=try? legacy.readCurrent(),let b=try? backup.readCurrent(),
              l.raw==now,b.raw==now else { held=true;return .hold }
        let state=chain.inspect()
        guard case .admitted = state else { held=true;return .hold }
        guard admittedRaw()==now,(try? legacy.readCurrent())==l,(try? backup.readCurrent())==b
        else { held=true;return .hold }
        return state
    }
    func commitFixedPage(expected:Int,target:Int) -> C.Outcome {
        guard case .admitted = inspect(),let before=admittedRaw() else { return .hold }
        let outcome=chain.commit(.fixedPage(expected:expected,target:target))
        guard admittedRaw()==before else { held=true;return .uncertain }
        switch outcome {
        case .acknowledged,.unchanged:
            guard case .admitted = inspect() else { held=true;return .uncertain }
        case .uncertain: held=true
        default: break
        }
        return outcome
    }
}
