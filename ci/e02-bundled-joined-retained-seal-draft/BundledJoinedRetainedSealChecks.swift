import Foundation

@main struct BundledJoinedRetainedSealChecks {
    typealias G=BundledFixtureRootProcessGate
    typealias J=BundledFixtureJoinedOriginStore
    typealias L=BundledFixtureStockLegacyHandoff
    typealias N=BundledFixtureExplicitNewRecord
    typealias A=BundledLegacyPersistentDomainAdmission
    typealias E=BundledLibrarySourceAdmission
    typealias F=IsolatedNoReplaceFile
    static func fail(_ c:String)->Never {
        FileHandle.standardOutput.write(Data(("E02_JOINED_RETENTION_FAILURE code="+c+"\n").utf8))
        preconditionFailure("bounded joined retained seal")
    }
    static func mark(_ i:Int,_ stage:String) {
        guard (1...2).contains(i),["TWO_ACK","SEAL_RESULT","COMPLETE"].contains(stage) else { fail("args") }
        FileHandle.standardOutput.write(Data(("E02_JOINED_RETENTION_PROGRESS case="+String(i)+" stage="+stage+"\n").utf8))
    }
    @MainActor static func create(_ n:N)->Bool {
        guard let pick=n.designatePick(window:UUID(),scene:UUID()),
              let grant=n.authorize(pick,choice:.explicitNewProgress),n.prepare(grant),n.finish() else { return false }
        return true
    }
    @MainActor static func main() throws {
        guard CommandLine.arguments.count==4,["success","cut"].contains(CommandLine.arguments[1]),
              CommandLine.arguments[2] != CommandLine.arguments[3] else { fail("args") }
        let cut=CommandLine.arguments[1]=="cut",domain=A.fixtureDomain(UUID())
        guard let store=UserDefaults(suiteName:domain),store.persistentDomain(forName:domain)?.isEmpty != false else { fail("suite") }
        defer { store.removePersistentDomain(forName:domain) }
        let specs:[(String,String,String,LibraryText,Bool)]=[
            ("reader.sample.mist","雾港来信","林晚舟",.harbor,true),
            ("reader.sample.river","长河落日","沈砚秋",.river,false)]
        let gate=G()
        for (i,spec) in specs.enumerated() {
            let (key,title,author,text,migrated)=spec,path=CommandLine.arguments[i+2]
            guard text.pages.count>2 else { fail("source") }
            let edition=E.Edition(key:key,editionID:UUID(),title:title,author:author,text:text,isOwned:false,isPreparedImport:false)
            var initial=ReadingRecord(page:migrated ? 1:0);var baseline:A.Snapshot?
            if migrated {
                initial.toggleBookmark();initial.visit(ReadingWindow(count:text.pages.count,spread:true,anchor:1))
                initial.annotate(1,ReadingAnnotation(text:"retained checkpoint note",important:true,quote:text.pages[1],subject:nil))
                initial.save(key:key,store:store)
                guard case .success(let capture)=A.capture(key:key,store:store,fixtureDomain:domain) else { fail("legacy") }
                baseline=capture
                let l=try L(store:store,fixtureDomain:domain,path:path,key:key)
                guard l.prepare(),l.finish() else { fail("legacy") }
            } else { guard create(try N(store:store,fixtureDomain:domain,path:path,key:key)) else { fail("new") } }
            let j=try J(store:store,fixtureDomain:domain,path:path,key:key,fixtureWithholdSeal:cut)
            let current=try F(path:path,member:migrated ? .envelope:.creationRecord)
            let origin=try F(path:path,member:migrated ? .backup:.creationOrigin)
            let legacy=try F(path:path,member:.legacy)
            let immutable=try origin.readCurrent(),legacyImage:F.Image? = migrated ? try legacy.readCurrent() : nil
            let names:[F.Member]=migrated ? [.pending1,.ack1,.pending2,.ack2,.pending3,.ack3,.pending4,.ack4] :
                [.creationPending,.creationAck,.creationPending2,.creationAck2,.creationPending3,.creationAck3,.creationPending4,.creationAck4]
            let receipts=try names.map{try F(path:path,member:$0)}
            let sp=try F(path:path,member:.retainedPending),sa=try F(path:path,member:.retainedAck)
            guard case .opened(let t,let projection)=gate.openJoinedBookCeremony(key:key,window:UUID(),scene:UUID(),edition:edition,store:j),
                  projection.revision==1,!projection.historySealed,projection.record==initial,
                  case .opened(let owner,_)=gate.completeBookCeremony(t),
                  let r1=gate.designateRenderer(owner,interactive:true),
                  let a1=gate.issueJoinedFixedPage(owner,renderer:r1,target:2),
                  case .acknowledged(let one)=gate.submit(a1),one.revision==2,!one.historySealed,
                  let r2=gate.designateRenderer(owner,interactive:true),
                  let a2=gate.issueJoinedFixedPage(owner,renderer:r2,target:1),
                  case .acknowledged(let two)=gate.submit(a2),two.revision==3,!two.historySealed,
                  let sealRenderer=gate.designateRenderer(owner,interactive:true),
                  gate.issueJoinedFixedPage(owner,renderer:sealRenderer,target:0)==nil,
                  case .absent=try sp.presence(),case .absent=try sa.presence()
            else { fail("two") }
            mark(i+1,"TWO_ACK")
            let base=try current.readCurrent(),old=try receipts.prefix(4).map{try $0.readCurrent()}
            let sealed=gate.sealJoinedHistory(owner,renderer:sealRenderer)
            mark(i+1,"SEAL_RESULT")
            let pp=try sp.readCurrent()
            guard try origin.readCurrent()==immutable,try current.readCurrent()==base,
                  try receipts.prefix(4).map({try $0.readCurrent()})==old
            else { fail("sealBytes") }
            if cut {
                guard sealed == .uncertain,gate.lastAcknowledged(owner)==two,case .absent=try sa.presence(),
                      case .hold=gate.close(owner)
                else { fail("cut") }
                let fresh=try J(store:store,fixtureDomain:domain,path:path,key:key),other=G()
                guard fresh.inspect()==nil,case .hold=other.openJoinedBookCeremony(key:key,window:UUID(),scene:UUID(),edition:edition,store:fresh),
                      try sp.readCurrent()==pp,case .absent=try sa.presence(),
                      try receipts.prefix(4).map({try $0.readCurrent()})==old,try current.readCurrent()==base,
                      try origin.readCurrent()==immutable else { fail("cutReopen") }
                for tail in receipts.dropFirst(4) { guard case .absent=try tail.presence() else { fail("tail") } }
            } else {
                let sealAck=try sa.readCurrent()
                guard case .acknowledged(let checkpoint)=sealed,checkpoint.historySealed,checkpoint.revision==3,
                      checkpoint.record==two.record,checkpoint.origin==two.origin,checkpoint.sourceIdentity==two.sourceIdentity,
                      gate.issueJoinedFixedPage(owner,renderer:sealRenderer,target:0)==nil,
                      let r3=gate.designateRenderer(owner,interactive:true),
                      let third=gate.issueJoinedFixedPage(owner,renderer:r3,target:0),
                      case .acknowledged(let three)=gate.submit(third),three.revision==4,three.historySealed,
                      let r4=gate.designateRenderer(owner,interactive:true),
                      let fourth=gate.issueJoinedFixedPage(owner,renderer:r4,target:2),
                      case .acknowledged(let four)=gate.submit(fourth),four.revision==5,four.historySealed,four.record.page==2,
                      four.record.notes==initial.notes,four.record.seen==initial.seen,four.record.bookmarks==initial.bookmarks,
                      four.origin==projection.origin,four.sourceIdentity==projection.sourceIdentity,
                      case .rejected=gate.submit(fourth),case .closed(let closed)=gate.close(owner),closed==four
                else { fail("four") }
                let final=try current.readCurrent(),all=try receipts.map{try $0.readCurrent()}
                guard Array(all.prefix(4))==old,try sp.readCurrent()==pp,try sa.readCurrent()==sealAck
                else { fail("preserve") }
                let fresh=try J(store:store,fixtureDomain:domain,path:path,key:key),other=G()
                guard case .opened(let reopened,let p)=other.openJoinedBookCeremony(key:key,window:UUID(),scene:UUID(),edition:edition,store:fresh),
                      p==four,case .opened(let o,_)=other.completeBookCeremony(reopened),
                      let r=other.designateRenderer(o,interactive:true),other.issueJoinedFixedPage(o,renderer:r,target:0)==nil,
                      case .rejected=other.sealJoinedHistory(o,renderer:r),case .closed=other.close(o),
                      try current.readCurrent()==final,try receipts.map({try $0.readCurrent()})==all,try sp.readCurrent()==pp,try sa.readCurrent()==sealAck
                else { fail("reopen") }
            }
            if migrated {
                guard try legacy.readCurrent()==legacyImage,case .success(let b)=A.capture(key:key,store:store,fixtureDomain:domain),b==baseline
                else { fail("origin") }
            } else { guard case .absent=try legacy.presence(),case .failure(.absent)=A.capture(key:key,store:store,fixtureDomain:domain) else { fail("origin") } }
            guard try origin.readCurrent()==immutable else { fail("origin") }
            mark(i+1,"COMPLETE")
        }
        print(cut ? "E02_JOINED_RETAINED_SEAL_INTERRUPTED_HOLD_OK" : "E02_JOINED_RETAINED_SEAL_BOTH_ORIGINS_FOUR_ACK_OK")
    }
}
