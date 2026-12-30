import Foundation

@main struct BundledFixtureStockLegacyHandoffChecks {
    typealias H=BundledFixtureStockLegacyHandoff
    typealias A=BundledLegacyPersistentDomainAdmission
    typealias E=BundledFixtureEnvelope
    typealias F=IsolatedNoReplaceFile
    static func fail(_ c:String) -> Never {
        FileHandle.standardOutput.write(Data(("E02_STOCK_FILE_HANDOFF_FAILURE code="+c+"\n").utf8))
        preconditionFailure("bounded stock file handoff")
    }
    @MainActor static func main() throws {
        guard CommandLine.arguments.count==4 else { fail("args") }
        let paths=Array(CommandLine.arguments.dropFirst()),key="reader.sample.mist"
        guard Set(paths).count==3 else { fail("args") }
        let domain=A.fixtureDomain(UUID())
        guard let store=UserDefaults(suiteName:domain),
              store.persistentDomain(forName:domain)==nil || store.persistentDomain(forName:domain)?.isEmpty==true
        else { fail("suite") }
        defer { store.removePersistentDomain(forName:domain) }
        let pages=LibraryText.harbor.pages,count=pages.count
        guard count>2 else { fail("source") }
        var original=ReadingRecord(page:1)
        original.toggleBookmark()
        original.visit(ReadingWindow(count:count,spread:true,anchor:1))
        original.annotate(1,ReadingAnnotation(text:"synthetic fixed note",important:true,quote:pages[1],subject:nil))
        original.save(key:key,store:store)
        guard case .success(let stock) = A.capture(key:key,store:store,fixtureDomain:domain)
        else { fail("capture") }
        let initial=stock.raw
        let live=try H(store:store,fixtureDomain:domain,path:paths[0],key:key)
        guard live.prepare(),live.finish(),
              case .admitted(let r1,let e1) = live.inspect(),r1==1,
              try E.admit(e1,legacy:initial,backup:initial,key:key).header.current==initial
        else { fail("publish") }
        let fresh=try H(store:store,fixtureDomain:domain,path:paths[0],key:key)
        let l=try F(path:paths[0],member:.legacy),b=try F(path:paths[0],member:.backup)
        let oldL=try l.readCurrent(),oldB=try b.readCurrent()
        guard fresh.commitFixedPage(expected:1,target:2) == .acknowledged,
              case .admitted(let r2,let e2) = fresh.inspect(),r2==2
        else { fail("commit") }
        let updated=try E.admit(e2,legacy:initial,backup:initial,key:key)
        guard updated.record.page==2,updated.record.notes==original.notes,
              updated.record.bookmarks==original.bookmarks,updated.record.seen==original.seen,
              try l.readCurrent()==oldL,try b.readCurrent()==oldB,
              case .success(let unchanged) = A.capture(key:key,store:store,fixtureDomain:domain),
              unchanged==stock else { fail("preserve") }
        // A real legacy change between acknowledged file history and follow-up.
        // Old backup remains exact; do not alter any file or accept stale data.
        var changed=original;changed.page=0;changed.save(key:key,store:store)
        let current=try F(path:paths[0],member:.envelope),before=try current.readCurrent()
        guard fresh.inspect() == .hold,fresh.commitFixedPage(expected:2,target:0) == .hold,
              try current.readCurrent()==before,try l.readCurrent()==oldL,try b.readCurrent()==oldB
        else { fail("diverged") }
        store.set(initial,forKey:key)
        // Real baseline changes AFTER successful immutable backup, before
        // envelope publication; no resume in a fresh wrapper or old instance.
        let orphan=try H(store:store,fixtureDomain:domain,path:paths[1],key:key)
        guard orphan.prepare() else { fail("orphan") }
        let ol=try F(path:paths[1],member:.legacy),ob=try F(path:paths[1],member:.backup),
            oe=try F(path:paths[1],member:.envelope)
        let oldOL=try ol.readCurrent(),oldOB=try ob.readCurrent()
        changed.save(key:key,store:store)
        guard !orphan.finish(),!orphan.finish(),
              case .absent = try oe.presence(),try ol.readCurrent()==oldOL,try ob.readCurrent()==oldOB
        else { fail("orphan") }
        store.set(initial,forKey:key)
        let newOrphan=try H(store:store,fixtureDomain:domain,path:paths[1],key:key)
        guard !newOrphan.prepare(),!newOrphan.finish(),newOrphan.inspect() == .hold,
              case .absent = try oe.presence(),try ol.readCurrent()==oldOL,try ob.readCurrent()==oldOB
        else { fail("orphan") }
        let denied=try H(store:store,fixtureDomain:domain,path:paths[2],key:key)
        // Registered-only actual merged legacy is insufficient.
        store.register(defaults:[key:initial]);store.removeObject(forKey:key)
        guard store.data(forKey:key)==initial,!denied.prepare(),
              try FileManager.default.contentsOfDirectory(atPath:paths[2]).isEmpty
        else { fail("missing") }
        store.set(Data("{\"page\":0,\"page\":1,\"bookmarks\":[]}".utf8),forKey:key)
        guard !denied.prepare(),try FileManager.default.contentsOfDirectory(atPath:paths[2]).isEmpty
        else { fail("invalid") }
        var stale=original
        stale.annotate(1,ReadingAnnotation(text:"stale",important:true,quote:"not a source quotation 123",subject:nil))
        stale.save(key:key,store:store)
        guard !denied.prepare(),try FileManager.default.contentsOfDirectory(atPath:paths[2]).isEmpty
        else { fail("quote") }
        var flow=original;flow.continuous=true;flow.save(key:key,store:store)
        guard !denied.prepare(),try FileManager.default.contentsOfDirectory(atPath:paths[2]).isEmpty
        else { fail("flow") }
        print("E02_STOCK_FOUNDATION_TO_FILE_FIXED_HANDOFF_ONLY_OK")
    }
}
