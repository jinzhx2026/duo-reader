import Foundation

@main struct BundledFixtureJoinedOriginChecks {
    typealias J=BundledFixtureJoinedOriginStore
    typealias N=BundledFixtureExplicitNewRecord
    typealias L=BundledFixtureStockLegacyHandoff
    typealias A=BundledLegacyPersistentDomainAdmission
    typealias F=IsolatedNoReplaceFile
    static func fail(_ c:String)->Never {
        FileHandle.standardOutput.write(Data(("E02_JOINED_ORIGIN_FAILURE code="+c+"\n").utf8))
        preconditionFailure("bounded joined origin fixture")
    }
    @MainActor static func create(_ n:N)->Bool {
        guard let pick=n.designatePick(window:UUID(),scene:UUID()),
              let grant=n.authorize(pick,choice:.explicitNewProgress),n.prepare(grant),n.finish() else { return false }
        return true
    }
    @MainActor static func main() throws {
        guard CommandLine.arguments.count==7 else { fail("args") }
        let paths=Array(CommandLine.arguments.dropFirst()),key="reader.sample.mist",pages=LibraryText.harbor.pages
        guard Set(paths).count==6,pages.count>2 else { fail("args") }
        let oldDomain=A.fixtureDomain(UUID()),newDomain=A.fixtureDomain(UUID())
        guard let oldStore=UserDefaults(suiteName:oldDomain),let newStore=UserDefaults(suiteName:newDomain),
              oldStore.persistentDomain(forName:oldDomain)?.isEmpty != false,
              newStore.persistentDomain(forName:newDomain)?.isEmpty != false else { fail("suite") }
        defer { oldStore.removePersistentDomain(forName:oldDomain);newStore.removePersistentDomain(forName:newDomain) }
        var record=ReadingRecord(page:1);record.toggleBookmark()
        record.visit(ReadingWindow(count:pages.count,spread:true,anchor:1))
        record.annotate(1,ReadingAnnotation(text:"retained origin join",important:true,quote:pages[1],subject:nil))
        record.save(key:key,store:oldStore)
        guard case .success(let baseline)=A.capture(key:key,store:oldStore,fixtureDomain:oldDomain) else { fail("legacy") }
        let handoff=try L(store:oldStore,fixtureDomain:oldDomain,path:paths[0],key:key)
        guard handoff.prepare(),handoff.finish() else { fail("legacy") }
        let l=try F(path:paths[0],member:.legacy),b=try F(path:paths[0],member:.backup),
            ce=try F(path:paths[0],member:.envelope),lp=try F(path:paths[0],member:.pending1),la=try F(path:paths[0],member:.ack1)
        let legacy=try l.readCurrent(),backup=try b.readCurrent(),legacyCurrent=try ce.readCurrent()
        let jOld=try J(store:oldStore,fixtureDomain:oldDomain,path:paths[0],key:key)
        guard let oldProof=jOld.inspect(),oldProof.projection.origin == .migrated,
              oldProof.projection.revision==1,oldProof.projection.record==record,
              jOld.commit(expected:oldProof,intent:.fixedPage(expected:1,target:1)) == .unchanged(oldProof),
              jOld.commit(expected:oldProof,intent:.fixedPage(expected:0,target:2)) == .rejected,
              case .absent=try lp.presence(),case .absent=try la.presence(),try ce.readCurrent()==legacyCurrent,
              case .acknowledged(let oldAck)=jOld.commit(expected:oldProof,intent:.fixedPage(expected:1,target:2)),
              oldAck.projection.origin == .migrated,oldAck.projection.revision==2,oldAck.projection.record.page==2,
              oldAck.projection.record.notes==record.notes,oldAck.projection.record.seen==record.seen,
              oldAck.projection.record.bookmarks==record.bookmarks,
              try l.readCurrent()==legacy,try b.readCurrent()==backup,
              case .success(let untouched)=A.capture(key:key,store:oldStore,fixtureDomain:oldDomain),untouched==baseline
        else { fail("legacyCommit") }
        let oldFinal=try ce.readCurrent(),oldP=try lp.readCurrent(),oldA=try la.readCurrent()
        let oldReopen=try J(store:oldStore,fixtureDomain:oldDomain,path:paths[0],key:key)
        guard let oldCold=oldReopen.inspect(),oldCold.projection==oldAck.projection,
              oldReopen.commit(expected:oldAck,intent:.fixedPage(expected:2,target:0)) == .hold,
              oldReopen.commit(expected:oldCold,intent:.fixedPage(expected:2,target:0)) == .hold,
              jOld.commit(expected:oldProof,intent:.fixedPage(expected:1,target:0)) == .hold,
              try ce.readCurrent()==oldFinal,try lp.readCurrent()==oldP,try la.readCurrent()==oldA
        else { fail("legacyReopen") }

        // Registered fallback is not legacy authority or new book consent.
        let fallback=try JSONEncoder().encode(ReadingRecord(page:2))
        newStore.register(defaults:[key:fallback])
        let creator=try N(store:newStore,fixtureDomain:newDomain,path:paths[1],key:key)
        guard create(creator),case .created(let initial)=creator.inspect() else { fail("new") }
        let o=try F(path:paths[1],member:.creationOrigin),c=try F(path:paths[1],member:.creationRecord),
            p=try F(path:paths[1],member:.creationPending),a=try F(path:paths[1],member:.creationAck)
        let initialOrigin=try o.readCurrent(),initialCurrent=try c.readCurrent()
        let jNew=try J(store:newStore,fixtureDomain:newDomain,path:paths[1],key:key)
        guard let proof=jNew.inspect(),proof.projection.origin == .explicitlyCreated,
              proof.projection.sourceIdentity==oldProof.projection.sourceIdentity,proof.projection.revision==1,
              proof.projection.record==ReadingRecord(page:0),
              jNew.commit(expected:oldProof,intent:.fixedPage(expected:0,target:2)) == .hold,
              jNew.commit(expected:proof,intent:.fixedPage(expected:0,target:0)) == .unchanged(proof),
              jNew.commit(expected:proof,intent:.fixedPage(expected:1,target:2)) == .rejected,
              case .absent=try p.presence(),case .absent=try a.presence(),try c.readCurrent()==initialCurrent,
              case .acknowledged(let receipt)=jNew.commit(expected:proof,intent:.fixedPage(expected:0,target:2)),
              receipt.projection.origin == .explicitlyCreated,receipt.projection.revision==2,
              receipt.projection.record==ReadingRecord(page:2),
              try o.readCurrent()==initialOrigin,
              newStore.persistentDomain(forName:newDomain)?[key]==nil,newStore.data(forKey:key)==fallback,
              try FileManager.default.contentsOfDirectory(atPath:paths[1]).sorted()==["creation.1.ack","creation.1.pending","creation.origin","creation.record"]
        else { fail("newCommit") }
        let newFinal=try c.readCurrent(),newP=try p.readCurrent(),newA=try a.readCurrent()
        let newReopen=try J(store:newStore,fixtureDomain:newDomain,path:paths[1],key:key)
        guard let reopened=newReopen.inspect(),reopened.projection==receipt.projection,
              newReopen.commit(expected:reopened,intent:.fixedPage(expected:2,target:1)) == .hold,
              jNew.commit(expected:proof,intent:.fixedPage(expected:0,target:1)) == .hold,
              try c.readCurrent()==newFinal,try p.readCurrent()==newP,try a.readCurrent()==newA,
              try o.readCurrent()==initialOrigin else { fail("newReopen") }
        // Actual incompatible origins and absent/partial creation are all HOLD.
        let mixed=try N(store:newStore,fixtureDomain:newDomain,path:paths[2],key:key)
        guard create(mixed) else { fail("mixed") }
        let mixedLegacy=try F(path:paths[2],member:.legacy),mixedBefore=try mixedLegacy.publishNoReplace(baseline.raw)
        let mixedStore=try J(store:newStore,fixtureDomain:newDomain,path:paths[2],key:key)
        guard mixedStore.inspect()==nil,try mixedLegacy.readCurrent()==mixedBefore,
              try FileManager.default.contentsOfDirectory(atPath:paths[2]).sorted()==["creation.origin","creation.record","legacy.fixture"]
        else { fail("mixed") }
        let orphan=try N(store:newStore,fixtureDomain:newDomain,path:paths[3],key:key)
        guard let pick=orphan.designatePick(window:UUID(),scene:UUID()),
              let grant=orphan.authorize(pick,choice:.explicitNewProgress),orphan.prepare(grant)
        else { fail("orphan") }
        let orphanO=try F(path:paths[3],member:.creationOrigin),orphanC=try F(path:paths[3],member:.creationRecord),orphanImage=try orphanO.readCurrent()
        let orphanStore=try J(store:newStore,fixtureDomain:newDomain,path:paths[3],key:key)
        guard orphanStore.inspect()==nil,try orphanO.readCurrent()==orphanImage,case .absent=try orphanC.presence()
        else { fail("orphan") }
        let badO=try F(path:paths[4],member:.creationOrigin),badC=try F(path:paths[4],member:.creationRecord)
        let badOrigin=try badO.publishNoReplace(Data("invalid synthetic origin".utf8)),badCurrent=try badC.publishNoReplace(initialCurrent.raw)
        let bad=try J(store:newStore,fixtureDomain:newDomain,path:paths[4],key:key)
        guard bad.inspect()==nil,try badO.readCurrent()==badOrigin,try badC.readCurrent()==badCurrent else { fail("bad") }
        let empty=try J(store:newStore,fixtureDomain:newDomain,path:paths[5],key:key)
        guard empty.inspect()==nil,try FileManager.default.contentsOfDirectory(atPath:paths[5]).isEmpty
        else { fail("empty") }
        // Real persistent domain change invalidates previously admitted origin
        // without altering any actual receipt or initial raw bytes.
        ReadingRecord(page:0).save(key:key,store:oldStore)
        ReadingRecord(page:1).save(key:key,store:newStore)
        guard oldReopen.inspect()==nil,newReopen.inspect()==nil,
              try ce.readCurrent()==oldFinal,try lp.readCurrent()==oldP,try la.readCurrent()==oldA,
              try l.readCurrent()==legacy,try b.readCurrent()==backup,
              try c.readCurrent()==newFinal,try p.readCurrent()==newP,try a.readCurrent()==newA,try o.readCurrent()==initialOrigin,
              try StrictReadingRecordJSON.readingRecord(from:initial)==ReadingRecord(page:0)
        else { fail("diverged") }
        print("E02_JOINED_ORIGINS_ACTUAL_TYPED_FIRST_ACK_ONLY_OK")
    }
}
