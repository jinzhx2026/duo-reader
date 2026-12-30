import Foundation

@main struct BundledOriginalDestinationGateFixture {
    typealias G=BundledFixtureRootProcessGate
    typealias C=BundledFixtureTwoCommandChain
    typealias D=BundledRootCommandDispatcher
    typealias A=BundledLibrarySourceAdmission
    typealias E=BundledFixtureEnvelope
    typealias F=IsolatedNoReplaceFile
    typealias H=BundledExplicitOriginalDestination
    static func fail(_ code:String)->Never {
        FileHandle.standardOutput.write(Data(("E02_ORIGINAL_DESTINATION_ROOT_GATE_FAILURE code="+code+"\n").utf8))
        preconditionFailure("bounded original destination root gate")
    }
    @MainActor static func main() throws {
        guard CommandLine.arguments.count==3,CommandLine.arguments[1] != CommandLine.arguments[2] else { fail("args") }
        let key="reader.sample.mist",pages=LibraryText.harbor.pages,body=ContinuousText(pages)
        let edition=A.Edition(key:key,editionID:UUID(),title:"雾港来信",author:"林晚舟",text:.harbor,
                             isOwned:false,isPreparedImport:false)
        let start=body.starts[0],tocOffset=body.starts[1]
        let quote="那枚邮戳里有一只展翅的小鸟"
        let local=(pages[1] as NSString).range(of:quote,options:.literal).location
        guard local != NSNotFound,local>0 else { fail("fixture") }
        let citeOffset=tocOffset+local
        let toc=H.Route.contents(targetPage:1),cite=H.Route.citation(addressKey:key,targetPage:1,quote:quote)
        let sibling = #"{"text":"旁注","important":true,"quote":"信封上是她自己的字。","capturedRevision":"旧"}"#
        let mark=body.mark(at:start,edition:key)!
        let markRaw=try JSONEncoder().encode(mark).base64EncodedString()
        let seed=Data((#"  {"continuous":true,"page":0,"flowPoints":24,"bookmarks":[2,0],"visited":[0],"annotations":{"0":"# +
                        sibling + #"},"flowPosition":""# + markRaw + #""}  "#).utf8)
        func raw(_ state:C.State)throws->Data {
            guard case .admitted(_,let envelope)=state else { fail("raw") }
            return try E.parse(envelope).current
        }
        func check(_ projection:G.Projection,_ wanted:Int,_ revision:UInt64) throws {
            let record=projection.record
            let mark=try JSONDecoder().decode(PassageLocation.self,from:record.flowPosition!)
            guard projection.revision==revision,record.page==1,record.continuous==true,
                  record.flowPoints==24,record.bookmarks==[0,2],record.seen==[0],
                  record.notes[0]?.capturedRevision=="旧",record.notes[0]?.quote=="信封上是她自己的字。",
                  mark.sameStoredPin(body.mark(at:wanted,edition:key)!) else { fail("projection") }
        }
        let path=CommandLine.arguments[1],store=try C(path:path,key:key),gate=G()
        try store.seed(seed)
        let initial=store.inspect()
        guard case .opened(let owner,let first)=gate.open(key:key,window:UUID(),scene:UUID(),route:.continuousReader,edition:edition,store:store),
              let renderer=gate.designateRenderer(owner,interactive:true),first.revision==1
        else { fail("open") }
        let fabricated=D.Intent.explicitOriginalDestination(openingRaw:seed,expectedPage:0,expectedOffset:start,acceptedTargetOffset:tocOffset,route:toc)
        guard gate.issue(owner,renderer:renderer,intent:fabricated)==nil,
              let wrongKind=gate.designateOriginalDestination(owner,renderer:renderer,kind:.contents),
              gate.issueOriginalDestination(wrongKind,route:cite,acceptedTargetOffset:citeOffset)==nil,
              gate.issueOriginalDestination(wrongKind,route:toc,acceptedTargetOffset:tocOffset)==nil
        else { fail("genericOrKind") }
        guard let old=gate.designateOriginalDestination(owner,renderer:renderer,kind:.contents),
              let newest=gate.designateOriginalDestination(owner,renderer:renderer,kind:.contents)
        else { fail("presentation") }
        gate.cancelOriginalDestination(old)
        guard gate.issueOriginalDestination(old,route:toc,acceptedTargetOffset:tocOffset)==nil,
              let cancelled=gate.issueOriginalDestination(newest,route:toc,acceptedTargetOffset:tocOffset),
              gate.designateOriginalDestination(owner,renderer:renderer,kind:.contents)==nil
        else { fail("oneUse") }
        gate.cancelOriginalDestination(newest)
        guard gate.submit(cancelled) == .rejected,store.inspect()==initial,
              case .absent=try F(path:path,member:.pending1).presence(),
              case .absent=try F(path:path,member:.ack1).presence()
        else { fail("cancelNoWrite") }
        guard let p=gate.designateOriginalDestination(owner,renderer:renderer,kind:.contents),
              let t=gate.issueOriginalDestination(p,route:toc,acceptedTargetOffset:tocOffset),
              case .acknowledged(let moved)=gate.submit(t),gate.submit(t) == .rejected,
              gate.designateOriginalDestination(owner,renderer:renderer,kind:.citation)==nil
        else { fail("tocAck") }
        try check(moved,tocOffset,2)
        let afterMove=store.inspect(),retained=try [F.Member.legacy,.backup,.pending1,.ack1].map{try F(path:path,member:$0)}
        let retainedImages=try retained.map{try $0.readCurrent()}
        guard let newRenderer=gate.designateRenderer(owner,interactive:true),
              let wrong=gate.designateOriginalDestination(owner,renderer:newRenderer,kind:.citation),
              gate.issueOriginalDestination(wrong,route:cite,acceptedTargetOffset:tocOffset)==nil,
              let lamp=gate.designateOriginalDestination(owner,renderer:newRenderer,kind:.citation),
              gate.issueOriginalDestination(lamp,route:.untypedLampCallback,acceptedTargetOffset:citeOffset)==nil,
              let noOp=gate.designateOriginalDestination(owner,renderer:newRenderer,kind:.contents),
              let noOpTicket=gate.issueOriginalDestination(noOp,route:toc,acceptedTargetOffset:tocOffset),
              gate.submit(noOpTicket) == .unchanged(moved),store.inspect()==afterMove,
              case .absent=try F(path:path,member:.pending2).presence(),
              case .absent=try F(path:path,member:.ack2).presence()
        else { fail("sameOrWrong") }
        guard let p2=gate.designateOriginalDestination(owner,renderer:newRenderer,kind:.citation) else { fail("citePresentation") }
        gate.cancelOriginalDestination(noOp)
        guard let t2=gate.issueOriginalDestination(p2,route:cite,acceptedTargetOffset:citeOffset),
              case .acknowledged(let final)=gate.submit(t2),
              gate.designateOriginalDestination(owner,renderer:newRenderer,kind:.citation)==nil,
              gate.close(owner) == .closed(final)
        else { fail("citeAck") }
        try check(final,citeOffset,3)
        let fresh=try C(path:path,key:key)
        guard case .admitted(let rev,_)=fresh.inspect(),rev==3,
              try retained.map({try $0.readCurrent()})==retainedImages,
              case .present=try F(path:path,member:.pending2).presence(),
              case .present=try F(path:path,member:.ack2).presence()
        else { fail("settled") }
        let finalRaw=String(decoding:try raw(fresh.inspect()),as:UTF8.self)
        guard finalRaw.contains(sibling),finalRaw.contains(#""bookmarks":[2,0]"#),
              finalRaw.hasPrefix("  {"),finalRaw.hasSuffix("}  ") else { fail("siblings") }
        // Closed old root cannot revive its token into a fresh owner. A new
        // exact current action is issued but never submitted before scene loss;
        // two-command ceiling is not bypassed and no third backend call occurs.
        let freshState=fresh.inspect(),freshWindow=UUID(),freshScene=UUID()
        guard case .opened(let freshOwner,let reopened)=gate.open(key:key,window:freshWindow,scene:freshScene,
               route:.continuousReader,edition:edition,store:fresh),reopened==final,
              let freshRenderer=gate.designateRenderer(freshOwner,interactive:true),
              let freshPresentation=gate.designateOriginalDestination(freshOwner,renderer:freshRenderer,kind:.citation)
        else { fail("freshOwner") }
        gate.cancelOriginalDestination(p2)
        guard gate.issueOriginalDestination(p2,route:cite,acceptedTargetOffset:citeOffset)==nil,
              gate.close(owner) == .rejected,
              let neverSubmit=gate.issueOriginalDestination(freshPresentation,route:cite,acceptedTargetOffset:citeOffset)
        else { fail("oldOwner") }
        gate.sceneInactive(window:freshWindow,scene:freshScene)
        guard gate.submit(neverSubmit) == .rejected,gate.close(freshOwner) == .rejected,
              fresh.inspect()==freshState else { fail("sceneLoss") }
        // Distinct second fixture: same-page citation is real replacement but
        // without ACK must HOLD the root at the prior confirmed TOC projection.
        let holdPath=CommandLine.arguments[2],hs=try C(path:holdPath,key:key),hg=G(fixtureWithholdOnSecondKey:key)
        try hs.seed(seed)
        guard case .opened(let ho,_)=hg.open(key:key,window:UUID(),scene:UUID(),route:.continuousReader,edition:edition,store:hs),
              let hr=hg.designateRenderer(ho,interactive:true),
              let hp=hg.designateOriginalDestination(ho,renderer:hr,kind:.contents),
              let ht=hg.issueOriginalDestination(hp,route:toc,acceptedTargetOffset:tocOffset),
              case .acknowledged(let hm)=hg.submit(ht),
              let hr2=hg.designateRenderer(ho,interactive:true),
              let hp2=hg.designateOriginalDestination(ho,renderer:hr2,kind:.citation),
              let ht2=hg.issueOriginalDestination(hp2,route:cite,acceptedTargetOffset:citeOffset)
        else { fail("holdFirst") }
        try check(hm,tocOffset,2)
        let heldFiles=try [F.Member.legacy,.backup,.pending1,.ack1].map{try F(path:holdPath,member:$0)}
        let heldImages=try heldFiles.map{try $0.readCurrent()}
        guard hg.submit(ht2) == .uncertain,hg.lastAcknowledged(ho)==hm,
              hg.close(ho) == .hold,hg.designateOriginalDestination(ho,renderer:hr2,kind:.citation)==nil,
              hs.inspect() == .hold,(try C(path:holdPath,key:key)).inspect() == .hold,
              case .present=try F(path:holdPath,member:.pending2).presence(),
              case .absent=try F(path:holdPath,member:.ack2).presence(),
              try heldFiles.map({try $0.readCurrent()})==heldImages
        else { fail("holdSecond") }
        print("E02_EXPLICIT_ORIGINAL_DESTINATION_ROOT_GATE_ACTUAL_BACKEND_ONLY_OK")
    }
}
