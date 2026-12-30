import Foundation

@main struct BundledOriginalBookmarkGateFixture {
    typealias G=BundledFixtureRootProcessGate
    typealias C=BundledFixtureTwoCommandChain
    typealias D=BundledRootCommandDispatcher
    typealias A=BundledLibrarySourceAdmission
    typealias E=BundledFixtureEnvelope
    typealias F=IsolatedNoReplaceFile
    static func fail(_ code:String) -> Never {
        FileHandle.standardOutput.write(Data(("E02_ORIGINAL_BOOKMARK_GATE_FAILURE code="+code+"\n").utf8))
        preconditionFailure("bounded original bookmark root gate")
    }
    @MainActor static func main() throws {
        guard CommandLine.arguments.count==2 else { fail("args") }
        let path=CommandLine.arguments[1],key="reader.sample.mist",pages=LibraryText.harbor.pages
        let body=ContinuousText(pages),w=UUID(),scene=UUID()
        let edition=A.Edition(key:key,editionID:UUID(),title:"雾港来信",author:"林晚舟",text:.harbor,
                              isOwned:false,isPreparedImport:false)
        let pin=body.mark(at:body.starts[1]+3,edition:key)!
        let encoder=JSONEncoder();encoder.outputFormatting=[.prettyPrinted,.sortedKeys]
        let pinText=String(decoding:try encoder.encode(pin),as:UTF8.self)
        let raw=Data((#"  {"page":0,"bookmarks":[2,0],"visited":[0],"savedPassages":[ "# + pinText +
         #" ],"annotations":{"0":{"text":"原笔记","important":true,"quote":"信封上是她自己的字。","capturedRevision":"旧"}}}  "#).utf8)
        let store=try C(path:path,key:key),gate=G()
        try store.seed(raw)
        let initial=store.inspect()
        guard case .opened(let fixed,_)=gate.open(key:key,window:w,scene:scene,route:.fixedReader,edition:edition,store:store),
              let fixedRenderer=gate.designateRenderer(fixed,interactive:true),
              gate.issueOriginalBookmarkJump(fixed,renderer:fixedRenderer,targetPage:2)==nil,
              gate.issue(fixed,renderer:fixedRenderer,intent:.originalBookmarkJump(expectedOffset:0,targetPage:2))==nil,
              store.inspect()==initial,
              let entry=gate.issueExplicitEntry(fixed,renderer:fixedRenderer,initialPoints:24),
              case .acknowledged(let entered)=gate.submit(entry),entered.revision==2,
              entered.record.continuous==true,entered.record.page==0,
              case .opened(let flow,let active)=gate.transition(fixed,to:.continuousReader),active==entered,
              let renderer=gate.designateRenderer(flow,interactive:true),
              gate.issueOriginalBookmarkJump(fixed,renderer:fixedRenderer,targetPage:2)==nil
        else { fail("entry") }
        let enteredPair=try JSONDecoder().decode(PassageLocation.self,from:entered.record.flowPosition!)
        guard enteredPair.sameStoredPin(body.mark(at:body.starts[0],edition:key)!) else { fail("initialPair") }
        let before=store.inspect()
        guard case .admitted(let revision,let envelope)=before, revision==2 else { fail("before") }
        let actualRaw=try E.parse(envelope).current
        let names:[F.Member]=[.legacy,.backup,.envelope,.pending1,.ack1]
        let files=try names.map { try F(path:path,member:$0) }
        let oldImages=try files.map { try $0.readCurrent() }
        let pending=try F(path:path,member:.pending2),ack=try F(path:path,member:.ack2)
        guard gate.issueOriginalBookmarkJump(flow,renderer:renderer,targetPage:1)==nil,
              gate.issueOriginalBookmarkJump(flow,renderer:renderer,targetPage:-1)==nil,
              gate.issue(flow,renderer:renderer,intent:.originalBookmarkJump(expectedOffset:enteredPair.offset,targetPage:2))==nil,
              let noop=gate.issueOriginalBookmarkJump(flow,renderer:renderer,targetPage:0),
              gate.submit(noop) == .unchanged(entered),gate.submit(noop) == .rejected,
              let unsupported=gate.issue(flow,renderer:renderer,intent:.unsupported(.fixedBookmark)),
              gate.submit(unsupported) == .unsupported,
              store.inspect()==before,try files.map({try $0.readCurrent()})==oldImages,
              case .absent=try pending.presence(),case .absent=try ack.presence()
        else { fail("noWrite") }
        // Delayed stored-bookmark callback cannot consume a new renderer's
        // generation even if the exact same source offset is still visible.
        guard let delayed=gate.issueOriginalBookmarkJump(flow,renderer:renderer,targetPage:2),
              gate.designateRenderer(flow,interactive:false)==nil,
              gate.issueOriginalBookmarkJump(flow,renderer:renderer,targetPage:2)==nil,
              gate.submit(delayed) == .rejected,
              let fresh=gate.designateRenderer(flow,interactive:true),
              gate.issueOriginalBookmarkJump(flow,renderer:renderer,targetPage:2)==nil,
              let accepted=gate.issueOriginalBookmarkJump(flow,renderer:fresh,targetPage:2),
              case .acknowledged(let jumped)=gate.submit(accepted),jumped.revision==3,
              jumped.record.page==2,jumped.record.continuous==true,jumped.record.flowPoints==24,
              gate.submit(accepted) == .rejected,
              gate.issueOriginalBookmarkJump(flow,renderer:fresh,targetPage:0)==nil,
              gate.close(flow) == .closed(jumped)
        else { fail("jump") }
        let target=body.starts[2],mark=try JSONDecoder().decode(PassageLocation.self,from:jumped.record.flowPosition!)
        guard mark.sameStoredPin(body.mark(at:target,edition:key)!),mark.offset==target,
              jumped.record.bookmarks==[0,2],jumped.record.seen==[0],
              jumped.record.notes[0]?.text=="原笔记",jumped.record.notes[0]?.quote=="信封上是她自己的字。",
              jumped.record.notes[0]?.capturedRevision=="旧",jumped.record.passageBookmarks.count==1,
              jumped.record.passageBookmarks[0].sameStoredPin(pin),
              try files[0].readCurrent()==oldImages[0],try files[1].readCurrent()==oldImages[1],
              try files[3].readCurrent()==oldImages[3],try files[4].readCurrent()==oldImages[4]
        else { fail("semantics") }
        // Fresh instance, same process: the previously verified chain must
        // admit the exact persisted pair, not return a stale optimistic UI.
        let reopened=try C(path:path,key:key)
        guard case .admitted(let finalRev,let finalEnvelope)=reopened.inspect(), finalRev==3 else { fail("coldInstance") }
        let finalRaw=try E.parse(finalEnvelope).current
        let oldToken=String(decoding:try JSONEncoder().encode(entered.record.flowPosition!),as:UTF8.self)
        let newToken=String(decoding:try JSONEncoder().encode(jumped.record.flowPosition!),as:UTF8.self)
        let beforeText=String(decoding:actualRaw,as:UTF8.self),afterText=String(decoding:finalRaw,as:UTF8.self)
        guard beforeText.components(separatedBy:oldToken).count==2,
              beforeText.components(separatedBy:"\"page\":0").count==2,
              afterText==beforeText.replacingOccurrences(of:"\"page\":0",with:"\"page\":2").replacingOccurrences(of:oldToken,with:newToken),
              afterText.range(of:pinText,options:.literal) != nil,
              case .present=try pending.presence(),case .present=try ack.presence()
        else { fail("lexical") }
        print("E02_ORIGINAL_BOOKMARK_ROOT_GATE_ACTUAL_BACKEND_ONLY_OK")
    }
}
