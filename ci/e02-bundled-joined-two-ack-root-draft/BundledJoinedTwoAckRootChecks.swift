import Foundation

@main struct BundledJoinedTwoAckRootChecks {
    typealias G=BundledFixtureRootProcessGate
    typealias J=BundledFixtureJoinedOriginStore
    typealias L=BundledFixtureStockLegacyHandoff
    typealias N=BundledFixtureExplicitNewRecord
    typealias A=BundledLegacyPersistentDomainAdmission
    typealias E=BundledLibrarySourceAdmission
    typealias F=IsolatedNoReplaceFile
    static func fail(_ code:String)->Never {
        FileHandle.standardOutput.write(Data(("E02_JOINED_TWO_ACK_FAILURE code="+code+"\n").utf8))
        preconditionFailure("bounded joined two ACK fixture")
    }
    @MainActor static func create(_ n:N)->Bool {
        guard let pick=n.designatePick(window:UUID(),scene:UUID()),
              let grant=n.authorize(pick,choice:.explicitNewProgress),n.prepare(grant),n.finish() else { return false }
        return true
    }
    @MainActor static func main() throws {
        guard CommandLine.arguments.count==5 else { fail("args") }
        let paths=Array(CommandLine.arguments.dropFirst()),domain=A.fixtureDomain(UUID())
        guard Set(paths).count==4,let store=UserDefaults(suiteName:domain),
              store.persistentDomain(forName:domain)?.isEmpty != false else { fail("suite") }
        defer { store.removePersistentDomain(forName:domain) }
        let specs:[(String,String,String,LibraryText,Bool,Bool)]=[
            ("reader.sample.mist","雾港来信","林晚舟",.harbor,true,false),
            ("reader.sample.river","长河落日","沈砚秋",.river,false,false),
            ("reader.sample.night","夜行手记","苏蔓青",.night,true,true),
            ("reader.sample.hills","纸上山河","陈汀洲",.maps,false,true)]
        let gate=G()
        for (i,spec) in specs.enumerated() {
            let (key,title,author,text,migrated,withhold)=spec,path=paths[i]
            guard text.pages.count>2 else { fail("source") }
            let edition=E.Edition(key:key,editionID:UUID(),title:title,author:author,text:text,isOwned:false,isPreparedImport:false)
            var initial=ReadingRecord(page:migrated ? 1 : 0)
            var baseline:A.Snapshot?
            if migrated {
                initial.toggleBookmark();initial.visit(ReadingWindow(count:text.pages.count,spread:true,anchor:1))
                initial.annotate(1,ReadingAnnotation(text:"retained two commands",important:true,quote:text.pages[1],subject:nil))
                initial.save(key:key,store:store)
                guard case .success(let captured)=A.capture(key:key,store:store,fixtureDomain:domain) else { fail("legacy") }
                baseline=captured
                let l=try L(store:store,fixtureDomain:domain,path:path,key:key)
                guard l.prepare(),l.finish() else { fail("legacy") }
            } else {
                guard create(try N(store:store,fixtureDomain:domain,path:path,key:key)) else { fail("new") }
            }
            let current=try F(path:path,member:migrated ? .envelope : .creationRecord)
            let origin=try F(path:path,member:migrated ? .backup : .creationOrigin)
            let legacy=try F(path:path,member:.legacy)
            let initialCurrent=try current.readCurrent(),immutable=try origin.readCurrent()
            let legacyImage:F.Image? = migrated ? try legacy.readCurrent() : nil
            let p1=try F(path:path,member:migrated ? .pending1 : .creationPending)
            let a1=try F(path:path,member:migrated ? .ack1 : .creationAck)
            let p2=try F(path:path,member:migrated ? .pending2 : .creationPending2)
            let a2=try F(path:path,member:migrated ? .ack2 : .creationAck2)
            let j=try J(store:store,fixtureDomain:domain,path:path,key:key,fixtureWithholdSecond:withhold)
            let win=UUID(),scene=UUID()
            guard case .opened(let ticket,let p)=gate.openJoinedBookCeremony(key:key,window:win,scene:scene,edition:edition,store:j),
                  p.revision==1,p.origin==(migrated ? .migrated : .explicitlyCreated),p.record==initial,
                  gate.openingProjection(ticket)==p,case .opened(let owner,let opened)=gate.completeBookCeremony(ticket),opened==p,
                  try current.readCurrent()==initialCurrent,
                  let renderer=gate.designateRenderer(owner,interactive:true),
                  let first=gate.issueJoinedFixedPage(owner,renderer:renderer,target:2),
                  case .acknowledged(let one)=gate.submit(first),one.revision==2,one.record.page==2,
                  one.origin==p.origin,one.sourceIdentity==p.sourceIdentity,case .rejected=gate.submit(first),
                  gate.issueJoinedFixedPage(owner,renderer:renderer,target:0)==nil
            else { fail("first") }
            let afterOne=try current.readCurrent(),pOne=try p1.readCurrent(),aOne=try a1.readCurrent()
            guard let now=gate.designateRenderer(owner,interactive:true),
                  let noop=gate.issueJoinedFixedPage(owner,renderer:now,target:2),
                  case .unchanged(let same)=gate.submit(noop),same==one,
                  let invalid=gate.issueJoinedFixedPage(owner,renderer:now,target:-1),case .rejected=gate.submit(invalid),
                  case .absent=try p2.presence(),case .absent=try a2.presence(),try current.readCurrent()==afterOne,
                  try p1.readCurrent()==pOne,try a1.readCurrent()==aOne,
                  let second=gate.issueJoinedFixedPage(owner,renderer:now,target:1)
            else { fail("beforeSecond") }
            let result=gate.submit(second)
            let afterTwo=try current.readCurrent(),pTwo=try p2.readCurrent()
            guard afterTwo != afterOne,afterTwo.raw != afterOne.raw,try p1.readCurrent()==pOne,try a1.readCurrent()==aOne,
                  try origin.readCurrent()==immutable else { fail("receipt") }
            if migrated {
                guard try legacy.readCurrent()==legacyImage,
                      case .success(let still)=A.capture(key:key,store:store,fixtureDomain:domain),still==baseline
                else { fail("preserve") }
            } else {
                guard case .absent=try legacy.presence(),case .failure(.absent)=A.capture(key:key,store:store,fixtureDomain:domain)
                else { fail("preserve") }
            }
            if withhold {
                guard result == .uncertain,gate.lastAcknowledged(owner)==one,
                      case .absent=try a2.presence(),case .rejected=gate.submit(second),
                      case .hold=gate.close(owner),
                      case .hold=gate.openJoinedBookCeremony(key:key,window:UUID(),scene:UUID(),edition:edition,store:j)
                else { fail("withhold") }
                let fresh=try J(store:store,fixtureDomain:domain,path:path,key:key),root=G()
                guard fresh.inspect()==nil,case .hold=root.openJoinedBookCeremony(key:key,window:UUID(),scene:UUID(),edition:edition,store:fresh),
                      try current.readCurrent()==afterTwo,try p2.readCurrent()==pTwo,case .absent=try a2.presence(),
                      try p1.readCurrent()==pOne,try a1.readCurrent()==aOne,try origin.readCurrent()==immutable
                else { fail("coldHold") }
            } else {
                guard case .acknowledged(let two)=result,two.revision==3,two.record.page==1,
                      two.origin==one.origin,two.sourceIdentity==one.sourceIdentity,
                      two.record.notes==initial.notes,two.record.bookmarks==initial.bookmarks,two.record.seen==initial.seen,
                      case .rejected=gate.submit(second),gate.issueJoinedFixedPage(owner,renderer:now,target:0)==nil,
                      case .closed(let closed)=gate.close(owner),closed==two
                else { fail("second") }
                let aTwo=try a2.readCurrent()
                guard case .opened(let again,let resumed)=gate.openJoinedBookCeremony(key:key,window:UUID(),scene:UUID(),edition:edition,store:j),
                      resumed==two,case .opened(let owner2,_)=gate.completeBookCeremony(again),let render2=gate.designateRenderer(owner2,interactive:true),
                      gate.issueJoinedFixedPage(owner2,renderer:render2,target:0)==nil,
                      case .closed=gate.close(owner2) else { fail("reopen") }
                let wrapper=try J(store:store,fixtureDomain:domain,path:path,key:key),root=G()
                guard case .opened(let cold,let cp)=root.openJoinedBookCeremony(key:key,window:UUID(),scene:UUID(),edition:edition,store:wrapper),
                      cp==two,case .opened(let co,_)=root.completeBookCeremony(cold),case .closed=root.close(co),
                      try current.readCurrent()==afterTwo,try p2.readCurrent()==pTwo,try a2.readCurrent()==aTwo,
                      try p1.readCurrent()==pOne,try a1.readCurrent()==aOne,try origin.readCurrent()==immutable
                else { fail("cold") }
            }
        }
        print("E02_JOINED_BOTH_ORIGINS_TWO_ACK_AND_UNRESOLVED_HOLD_OK")
    }
}
