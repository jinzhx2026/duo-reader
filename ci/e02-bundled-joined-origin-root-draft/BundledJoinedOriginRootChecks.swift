import Foundation

@main struct BundledJoinedOriginRootChecks {
    typealias G=BundledFixtureRootProcessGate
    typealias J=BundledFixtureJoinedOriginStore
    typealias L=BundledFixtureStockLegacyHandoff
    typealias N=BundledFixtureExplicitNewRecord
    typealias A=BundledLegacyPersistentDomainAdmission
    typealias C=BundledFixtureTwoCommandChain
    typealias F=IsolatedNoReplaceFile
    static func fail(_ code:String)->Never {
        FileHandle.standardOutput.write(Data(("E02_JOINED_ROOT_FAILURE code="+code+"\n").utf8))
        preconditionFailure("bounded joined origin root")
    }
    @MainActor static func create(_ n:N)->Bool {
        guard let pick=n.designatePick(window:UUID(),scene:UUID()),
              let grant=n.authorize(pick,choice:.explicitNewProgress),n.prepare(grant),n.finish() else { return false }
        return true
    }
    @MainActor static func main() throws {
        guard CommandLine.arguments.count==4 else { fail("args") }
        let paths=Array(CommandLine.arguments.dropFirst())
        guard Set(paths).count==3 else { fail("args") }
        let domain=A.fixtureDomain(UUID())
        guard let store=UserDefaults(suiteName:domain),store.persistentDomain(forName:domain)?.isEmpty != false else { fail("suite") }
        defer { store.removePersistentDomain(forName:domain) }
        let mist="reader.sample.mist",river="reader.sample.river",night="reader.sample.night"
        let mistText=LibraryText.harbor,riverText=LibraryText.river,nightText=LibraryText.night
        guard mistText.pages.count>2,riverText.pages.count>2,nightText.pages.count>2 else { fail("source") }
        let m=A.Edition(key:mist,editionID:UUID(),title:"雾港来信",author:"林晚舟",text:mistText,isOwned:false,isPreparedImport:false)
        let r=A.Edition(key:river,editionID:UUID(),title:"长河落日",author:"沈砚秋",text:riverText,isOwned:false,isPreparedImport:false)
        let n=A.Edition(key:night,editionID:UUID(),title:"夜行手记",author:"苏蔓青",text:nightText,isOwned:false,isPreparedImport:false)
        var initial=ReadingRecord(page:1);initial.toggleBookmark()
        initial.visit(ReadingWindow(count:mistText.pages.count,spread:true,anchor:1))
        initial.annotate(1,ReadingAnnotation(text:"joined root note",important:true,quote:mistText.pages[1],subject:nil))
        initial.save(key:mist,store:store)
        guard case .success(let baseline)=A.capture(key:mist,store:store,fixtureDomain:domain) else { fail("legacy") }
        let migrate=try L(store:store,fixtureDomain:domain,path:paths[0],key:mist)
        guard migrate.prepare(),migrate.finish(),
              create(try N(store:store,fixtureDomain:domain,path:paths[1],key:river)),
              create(try N(store:store,fixtureDomain:domain,path:paths[2],key:night)) else { fail("origins") }
        let old=try J(store:store,fixtureDomain:domain,path:paths[0],key:mist),
            fresh=try J(store:store,fixtureDomain:domain,path:paths[1],key:river),
            diverged=try J(store:store,fixtureDomain:domain,path:paths[2],key:night)
        let gate=G(),win=UUID(),scene=UUID()
        let rawC=try C(path:paths[0],key:mist)
        let oldL=try F(path:paths[0],member:.legacy),oldB=try F(path:paths[0],member:.backup),
            oldCurr=try F(path:paths[0],member:.envelope),oldP=try F(path:paths[0],member:.pending1),oldA=try F(path:paths[0],member:.ack1)
        let baselineL=try oldL.readCurrent(),baselineB=try oldB.readCurrent(),oldStart=try oldCurr.readCurrent()
        let newO=try F(path:paths[1],member:.creationOrigin),newC=try F(path:paths[1],member:.creationRecord),
            newP=try F(path:paths[1],member:.creationPending),newA=try F(path:paths[1],member:.creationAck)
        let newOrigin=try newO.readCurrent(),newStart=try newC.readCurrent()
        guard case .rejected=gate.openJoinedBookCeremony(key:mist,window:win,scene:scene,edition:r,store:old),
              case .opened(let aborted,let preview)=gate.openJoinedBookCeremony(key:mist,window:win,scene:scene,edition:m,store:old),
              preview.origin == .migrated,preview.sourceIdentity==(try BundledFixtureEnvelope.Source.canonical(mist).identity),
              preview.record==initial,preview.revision==1,gate.openingProjection(aborted)==preview,
              case .conflict=gate.open(key:mist,window:UUID(),scene:UUID(),route:.fixedReader,edition:m,store:rawC),
              case .conflict=gate.openJoinedBookCeremony(key:mist,window:UUID(),scene:UUID(),edition:m,store:old),
              case .closed(let canceled)=gate.cancelBookCeremony(aborted),canceled==preview,
              case .rejected=gate.completeBookCeremony(aborted),try oldCurr.readCurrent()==oldStart,
              case .absent=try oldP.presence(),case .absent=try oldA.presence()
        else { fail("preview") }
        // Distinct canonical keys, same root with independent owners.
        guard case .opened(let mt,let mp)=gate.openJoinedBookCeremony(key:mist,window:win,scene:scene,edition:m,store:old),
              case .opened(let rt,let rp)=gate.openJoinedBookCeremony(key:river,window:UUID(),scene:UUID(),edition:r,store:fresh),
              rp.origin == .explicitlyCreated,rp.sourceIdentity != mp.sourceIdentity,rp.record==ReadingRecord(page:0),
              gate.openingProjection(mt)==mp,gate.openingProjection(rt)==rp,
              case .opened(let mo,let mr)=gate.completeBookCeremony(mt),mr==mp,
              case .opened(let ro,let rr)=gate.completeBookCeremony(rt),rr==rp,
              case .rejected=gate.completeBookCeremony(mt),case .rejected=gate.completeBookCeremony(rt),
              try oldCurr.readCurrent()==oldStart,try newC.readCurrent()==newStart
        else { fail("handoff") }
        guard let mRender=gate.designateRenderer(mo,interactive:true),
              let rRender=gate.designateRenderer(ro,interactive:true),
              gate.issue(mo,renderer:mRender,intent:.fixedPage(expected:1,target:2))==nil,
              gate.issueExplicitEntry(mo,renderer:mRender,initialPoints:24)==nil,
              gate.designateLamp(mo,renderer:mRender)==nil,
              gate.openReaderEditor(mo,renderer:mRender,blockIndex:0,offered:mistText.pages[1])==nil,
              case .rejected=gate.transition(mo,to:.continuousReader),
              gate.issueJoinedFixedPage(mo,renderer:rRender,target:2)==nil,
              let noop=gate.issueJoinedFixedPage(mo,renderer:mRender,target:1),
              case .unchanged(let unchanged)=gate.submit(noop),unchanged==mp,case .rejected=gate.submit(noop),
              let invalid=gate.issueJoinedFixedPage(ro,renderer:rRender,target:-1),case .rejected=gate.submit(invalid),
              case .absent=try oldP.presence(),case .absent=try oldA.presence(),
              case .absent=try newP.presence(),case .absent=try newA.presence()
        else { fail("unsupported") }
        guard let delayed=gate.issueJoinedFixedPage(mo,renderer:mRender,target:2),
              gate.designateRenderer(mo,interactive:false)==nil,case .rejected=gate.submit(delayed),
              gate.issueJoinedFixedPage(mo,renderer:mRender,target:2)==nil,
              let current=gate.designateRenderer(mo,interactive:true),
              let turnM=gate.issueJoinedFixedPage(mo,renderer:current,target:2),
              case .acknowledged(let ma)=gate.submit(turnM),ma.revision==2,ma.record.page==2,
              ma.origin==mp.origin,ma.sourceIdentity==mp.sourceIdentity,
              ma.record.notes==initial.notes,ma.record.seen==initial.seen,ma.record.bookmarks==initial.bookmarks,
              case .rejected=gate.submit(turnM),gate.issueJoinedFixedPage(mo,renderer:current,target:1)==nil,
              let turnR=gate.issueJoinedFixedPage(ro,renderer:rRender,target:2),
              case .acknowledged(let ra)=gate.submit(turnR),ra.revision==2,ra.record==ReadingRecord(page:2),
              ra.origin==rp.origin,ra.sourceIdentity==rp.sourceIdentity,
              try oldL.readCurrent()==baselineL,try oldB.readCurrent()==baselineB,try newO.readCurrent()==newOrigin,
              case .success(let still)=A.capture(key:mist,store:store,fixtureDomain:domain),still==baseline,
              store.persistentDomain(forName:domain)?[river]==nil
        else { fail("ack") }
        let oldFinal=try oldCurr.readCurrent(),op=try oldP.readCurrent(),oa=try oldA.readCurrent()
        let newFinal=try newC.readCurrent(),np=try newP.readCurrent(),na=try newA.readCurrent()
        guard case .closed(let closedM)=gate.close(mo),closedM==ma,
              case .closed(let closedR)=gate.close(ro),closedR==ra,
              case .hold=gate.open(key:mist,window:UUID(),scene:UUID(),route:.fixedReader,edition:m,store:rawC)
        else { fail("close") }
        // Same root may reopen only the already bound backend object, never
        // another instance merely because same bytes or source key match.
        let another=try J(store:store,fixtureDomain:domain,path:paths[0],key:mist)
        guard case .hold=gate.openJoinedBookCeremony(key:mist,window:UUID(),scene:UUID(),edition:m,store:another),
              case .opened(let reopened,let readback)=gate.openJoinedBookCeremony(key:mist,window:UUID(),scene:UUID(),edition:m,store:old),
              readback==ma,case .opened(let renewed,_)=gate.completeBookCeremony(reopened),
              let readRenderer=gate.designateRenderer(renewed,interactive:true),
              gate.issueJoinedFixedPage(renewed,renderer:readRenderer,target:0)==nil,
              case .closed=gate.close(renewed),try oldCurr.readCurrent()==oldFinal,try oldP.readCurrent()==op,try oldA.readCurrent()==oa,
              try newC.readCurrent()==newFinal,try newP.readCurrent()==np,try newA.readCurrent()==na
        else { fail("reopen") }
        // Real persistent legacy appears while explicit-new ceremony pending.
        // Do not allow existing preview to become owner, no command receipts.
        let nightO=try F(path:paths[2],member:.creationOrigin),nightC=try F(path:paths[2],member:.creationRecord),
            nightP=try F(path:paths[2],member:.creationPending),nightA=try F(path:paths[2],member:.creationAck)
        let no=try nightO.readCurrent(),nc=try nightC.readCurrent()
        guard case .opened(let nt,_)=gate.openJoinedBookCeremony(key:night,window:UUID(),scene:UUID(),edition:n,store:diverged)
        else { fail("divergence") }
        ReadingRecord(page:1).save(key:night,store:store)
        guard gate.openingProjection(nt)==nil,case .hold=gate.completeBookCeremony(nt),
              case .hold=gate.openJoinedBookCeremony(key:night,window:UUID(),scene:UUID(),edition:n,store:diverged),
              try nightO.readCurrent()==no,try nightC.readCurrent()==nc,
              case .absent=try nightP.presence(),case .absent=try nightA.presence()
        else { fail("divergence") }
        print("E02_JOINED_ORIGIN_ROOT_CEREMONY_TYPED_ACK_ONLY_OK")
    }
}
