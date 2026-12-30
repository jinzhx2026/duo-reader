import Foundation

@main struct BundledFixtureExplicitNewRecordChecks {
    typealias N=BundledFixtureExplicitNewRecord
    typealias A=BundledLegacyPersistentDomainAdmission
    typealias F=IsolatedNoReplaceFile
    typealias S=StrictReadingRecordJSON
    static func fail(_ c:String) -> Never {
        FileHandle.standardOutput.write(Data(("E02_EXPLICIT_NEW_RECORD_FAILURE code="+c+"\n").utf8))
        preconditionFailure("bounded explicit new record")
    }
    @MainActor static func main() throws {
        guard CommandLine.arguments.count==6 else { fail("args") }
        let paths=Array(CommandLine.arguments.dropFirst()),key="reader.sample.mist",domain=A.fixtureDomain(UUID())
        guard Set(paths).count==5,let store=UserDefaults(suiteName:domain),
              store.persistentDomain(forName:domain)==nil || store.persistentDomain(forName:domain)?.isEmpty==true
        else { fail("suite") }
        defer { store.removePersistentDomain(forName:domain) }
        let fallback=try JSONEncoder().encode(ReadingRecord(page:2))
        store.register(defaults:[key:fallback,"desk.flowDefault":true,"desk.flowPoints":24])
        guard store.data(forKey:key)==fallback,store.persistentDomain(forName:domain)?[key]==nil
        else { fail("registration") }
        let root=try N(store:store,fixtureDomain:domain,path:paths[0],key:key)
        guard root.inspect() == .needsExplicitCreation,
              try FileManager.default.contentsOfDirectory(atPath:paths[0]).isEmpty,
              !root.finish(),
              let recover=root.designatePick(window:UUID(),scene:UUID()),
              root.authorize(recover,choice:.recoveryInstead)==nil,
              root.authorize(recover,choice:.explicitNewProgress)==nil
        else { fail("noAuto") }
        let win=UUID(),scene=UUID()
        guard let canceled=root.designatePick(window:win,scene:scene),
              let canceledToken=root.authorize(canceled,choice:.explicitNewProgress)
        else { fail("cancel") }
        root.sceneInactive(window:win,scene:scene)
        guard !root.prepare(canceledToken),try FileManager.default.contentsOfDirectory(atPath:paths[0]).isEmpty,
              let old=root.designatePick(window:UUID(),scene:UUID()),
              let active=root.designatePick(window:UUID(),scene:UUID()),
              root.authorize(old,choice:.explicitNewProgress)==nil,
              let token=root.authorize(active,choice:.explicitNewProgress),
              root.authorize(active,choice:.explicitNewProgress)==nil
        else { fail("oneUse") }
        let origin=try F(path:paths[0],member:.creationOrigin),current=try F(path:paths[0],member:.creationRecord)
        guard root.prepare(token),!root.prepare(token),
              case .present = try origin.presence(),case .absent = try current.presence()
        else { fail("prepare") }
        let initialOrigin=try origin.readCurrent()
        // A second process/instance cannot resume another prepared origin.
        let orphanView=try N(store:store,fixtureDomain:domain,path:paths[0],key:key)
        guard orphanView.inspect() == .hold,orphanView.designatePick(window:UUID(),scene:UUID())==nil,
              !orphanView.finish(),root.finish(),!root.finish(),
              case .created(let raw) = root.inspect(),
              try S.readingRecord(from:raw)==ReadingRecord(page:0),
              try origin.readCurrent()==initialOrigin,
              store.data(forKey:key)==fallback,store.persistentDomain(forName:domain)?[key]==nil
        else { fail("commit") }
        let initialCurrent=try current.readCurrent()
        let reopened=try N(store:store,fixtureDomain:domain,path:paths[0],key:key)
        guard reopened.inspect() == .created(raw),reopened.designatePick(window:UUID(),scene:UUID())==nil,
              try current.readCurrent()==initialCurrent
        else { fail("reopen") }
        // Real old stock record appears: not migration, no overwrite.
        ReadingRecord(page:1).save(key:key,store:store)
        let blocked=try N(store:store,fixtureDomain:domain,path:paths[1],key:key)
        guard blocked.inspect() == .hold,blocked.designatePick(window:UUID(),scene:UUID())==nil,
              reopened.inspect() == .hold,try current.readCurrent()==initialCurrent,
              try FileManager.default.contentsOfDirectory(atPath:paths[1]).isEmpty
        else { fail("legacy") }
        store.set("wrong type",forKey:key)
        let wrong=try N(store:store,fixtureDomain:domain,path:paths[1],key:key)
        guard wrong.inspect() == .hold,wrong.designatePick(window:UUID(),scene:UUID())==nil,
              try FileManager.default.contentsOfDirectory(atPath:paths[1]).isEmpty
        else { fail("legacy") }
        store.set(Data("{\"page\":0,\"page\":1,\"bookmarks\":[]}".utf8),forKey:key)
        let corrupt=try N(store:store,fixtureDomain:domain,path:paths[1],key:key)
        guard corrupt.inspect() == .hold,corrupt.designatePick(window:UUID(),scene:UUID())==nil,
              try FileManager.default.contentsOfDirectory(atPath:paths[1]).isEmpty
        else { fail("legacy") }
        store.removeObject(forKey:key)
        guard reopened.inspect() == .hold,blocked.inspect() == .hold,wrong.inspect() == .hold,corrupt.inspect() == .hold,
              try current.readCurrent()==initialCurrent else { fail("legacy") }
        let race=try N(store:store,fixtureDomain:domain,path:paths[2],key:key)
        guard let pick=race.designatePick(window:UUID(),scene:UUID()),
              let grant=race.authorize(pick,choice:.explicitNewProgress),race.prepare(grant)
        else { fail("race") }
        let raceOrigin=try F(path:paths[2],member:.creationOrigin),raceCurrent=try F(path:paths[2],member:.creationRecord)
        let oldOrigin=try raceOrigin.readCurrent()
        ReadingRecord(page:2).save(key:key,store:store)
        guard !race.finish(),!race.finish(),case .absent = try raceCurrent.presence(),
              try raceOrigin.readCurrent()==oldOrigin
        else { fail("race") }
        store.removeObject(forKey:key)
        let freshRace=try N(store:store,fixtureDomain:domain,path:paths[2],key:key)
        guard freshRace.inspect() == .hold,freshRace.designatePick(window:UUID(),scene:UUID())==nil,
              !freshRace.finish(),try raceOrigin.readCurrent()==oldOrigin
        else { fail("orphan") }
        // Unknown existing file is not an empty book, and is not deleted.
        let unknown=URL(fileURLWithPath:paths[3]).appendingPathComponent("unknown.fixture")
        try Data("existing".utf8).write(to:unknown,options:.withoutOverwriting)
        let held=try N(store:store,fixtureDomain:domain,path:paths[3],key:key)
        guard held.inspect() == .hold,held.designatePick(window:UUID(),scene:UUID())==nil,
              try Data(contentsOf:unknown)==Data("existing".utf8),
              try FileManager.default.contentsOfDirectory(atPath:paths[3])==["unknown.fixture"]
        else { fail("unknown") }
        // Same-instance cancel after actual origin publication must not
        // silently complete on new scene or in a fresh authority.
        let canceledRoot=try N(store:store,fixtureDomain:domain,path:paths[4],key:key)
        let cw=UUID(),cs=UUID()
        guard let cp=canceledRoot.designatePick(window:cw,scene:cs),
              let ca=canceledRoot.authorize(cp,choice:.explicitNewProgress),
              canceledRoot.prepare(ca) else { fail("cancelOrphan") }
        let co=try F(path:paths[4],member:.creationOrigin),cc=try F(path:paths[4],member:.creationRecord)
        let preserved=try co.readCurrent()
        canceledRoot.sceneInactive(window:cw,scene:cs)
        let newCanceled=try N(store:store,fixtureDomain:domain,path:paths[4],key:key)
        guard !canceledRoot.finish(),newCanceled.inspect() == .hold,
              newCanceled.designatePick(window:UUID(),scene:UUID())==nil,
              try co.readCurrent()==preserved,case .absent = try cc.presence()
        else { fail("cancelOrphan") }
        print("E02_EXPLICIT_NEW_RECORD_ISOLATED_CREATION_ONLY_OK")
    }
}
