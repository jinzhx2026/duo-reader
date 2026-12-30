import Foundation

@main struct BundledContinuousReaderNoteGateFixture {
    typealias G=BundledFixtureRootProcessGate
    typealias C=BundledFixtureTwoCommandChain
    typealias D=BundledRootCommandDispatcher
    typealias A=BundledLibrarySourceAdmission
    typealias E=BundledFixtureEnvelope
    typealias F=IsolatedNoReplaceFile
    typealias CN=BundledContinuousReaderNoteReservation
    static func fail(_ code:String)->Never {
        FileHandle.standardOutput.write(Data(("E02_CONT_READER_NOTE_GATE_FAILURE code="+code+"\n").utf8))
        preconditionFailure("bounded continuous note root gate")
    }
    @MainActor static func main() throws {
        guard CommandLine.arguments.count==3,CommandLine.arguments[1] != CommandLine.arguments[2] else { fail("args") }
        let key="reader.sample.mist",pages=LibraryText.harbor.pages,body=ContinuousText(pages)
        let edition=A.Edition(key:key,editionID:UUID(),title:"雾港来信",author:"林晚舟",text:.harbor,
                              isOwned:false,isPreparedImport:false)
        let quote=pages[1].components(separatedBy:"\n\n")[1]
        let targetOffset=body.starts[1]+pages[1].range(of:quote)!.lowerBound.utf16Offset(in:pages[1])
        let sibling = #"{"text":"旁注","important":true,"quote":"信封上是她自己的字。","capturedRevision":"旧"}"#
        func seedRaw(_ page:Int,_ offset:Int)->Data {
            let mark=body.mark(at:offset,edition:key)!,encoded=try! JSONEncoder().encode(mark)
            return Data((#"  {"continuous":true,"page":"# + String(page) +
                #","flowPoints":24,"bookmarks":[2,0],"visited":[0],"annotations":{"0":"# +
                sibling + #"},"flowPosition":""# + encoded.base64EncodedString() + #""}  "#).utf8)
        }
        func raw(_ state:C.State)throws->Data {
            guard case .admitted(_,let envelope)=state else { fail("raw") }
            return try E.parse(envelope).current
        }
        let path=CommandLine.arguments[1],store=try C(path:path,key:key),gate=G()
        let seed=seedRaw(0,body.starts[0]);try store.seed(seed)
        let firstState=store.inspect(),w=UUID(),scene=UUID()
        guard case .opened(let flow,let first)=gate.open(key:key,window:w,scene:scene,route:.continuousReader,edition:edition,store:store),
              let renderer=gate.designateRenderer(flow,interactive:true), first.revision==1 else { fail("open") }
        if case .rejected=gate.openContinuousEditor(flow,renderer:renderer,offeredOffset:targetOffset,
            acceptedOffset:targetOffset,page:1,quote:"伪原文") {} else { fail("wrongQuote") }
        guard store.inspect()==firstState else { fail("noWrite") }
        guard case .movedNeedsFreshGesture(let moved)=gate.openContinuousEditor(flow,renderer:renderer,offeredOffset:targetOffset,
            acceptedOffset:targetOffset,page:1,quote:quote),moved.revision==2,moved.record.page==1
        else { fail("crossPageAck") }
        let movedMark=try JSONDecoder().decode(PassageLocation.self,from:moved.record.flowPosition!)
        guard movedMark.sameStoredPin(body.mark(at:targetOffset,edition:key)!),moved.record.notes[1]==nil else { fail("target") }
        if case .rejected=gate.openContinuousEditor(flow,renderer:renderer,offeredOffset:targetOffset,
            acceptedOffset:targetOffset,page:1,quote:quote) {} else { fail("oldRenderer") }
        let afterMove=store.inspect(),acceptedRaw=try raw(afterMove)
        let pathFiles:[F.Member]=[.legacy,.backup,.envelope,.pending1,.ack1]
        let files=try pathFiles.map{try F(path:path,member:$0)},oldImages=try files.map{try $0.readCurrent()}
        let pending=try F(path:path,member:.pending2),ack=try F(path:path,member:.ack2)
        guard let newRenderer=gate.designateRenderer(flow,interactive:true),
              case .opened(let oldEditor,let noMove)=gate.openContinuousEditor(flow,renderer:newRenderer,
                  offeredOffset:targetOffset,acceptedOffset:targetOffset,page:1,quote:quote),
              noMove==moved,oldEditor.quote==quote,oldEditor.initial==nil else { fail("freshGesture") }
        gate.cancelContinuousEditor(oldEditor)
        guard case .opened(let editor,let noMove2)=gate.openContinuousEditor(flow,renderer:newRenderer,
                  offeredOffset:targetOffset,acceptedOffset:targetOffset,page:1,quote:quote),noMove2==moved
        else { fail("secondGesture") }
        gate.cancelContinuousEditor(oldEditor)
        // Independent valid synthetic reservation cannot become a generic root command bearer.
        let externalOwner=UUID(),externalSession=UUID(),external=CN(owner:externalOwner,session:externalSession)
        let externalRoute=CN.Route(owner:externalOwner,session:externalSession,edition:edition.editionID,key:key,
                 pages:pages,subjects:edition.text.subjects,rendererGeneration:UUID())
        let er=try external.registerRenderer(externalRoute).get()
        let ea=try external.designateAction(er,rawAtGesture:acceptedRaw,offeredOffset:targetOffset,
                 offeredAcceptedOffset:targetOffset,offeredPage:1,offeredQuote:quote).get()
        let eo=try external.begin(ea,acceptedRaw:acceptedRaw).get()
        guard gate.issue(flow,renderer:newRenderer,intent:.continuousReaderNote(.init(
                reservation:external,ticket:eo.ticket,currentRoute:externalRoute,editions:[edition],
                action:.save(text:"不应提交",important:true,retainedQuote:quote))))==nil,
              gate.issueContinuousNote(oldEditor,action:.delete)==nil,
              store.inspect()==afterMove,try files.map({try $0.readCurrent()})==oldImages,
              case .absent=try pending.presence(),case .absent=try ack.presence()
        else { fail("genericOrStale") }
        external.cancel(eo.ticket)
        guard let ticket=gate.issueContinuousNote(editor,action:.save(text:"连续原文",important:true)),
              case .acknowledged(let created)=gate.submit(ticket),created.revision==3,
              created.record.notes[1]?.text=="连续原文",created.record.notes[1]?.quote==quote,
              created.record.notes[0]==moved.record.notes[0],created.record.flowPosition==moved.record.flowPosition,
              created.record.page==1,created.record.continuous==true,
              gate.submit(ticket) == .rejected,gate.issueContinuousNote(editor,action:.delete)==nil,
              gate.close(flow) == .closed(created)
        else { fail("createAck") }
        let reopen=try C(path:path,key:key)
        guard case .admitted(let rev,let finalEnvelope)=reopen.inspect(),rev==3 else { fail("reopen") }
        let finalRaw=try E.parse(finalEnvelope).current
        // Independently invoke the already verified lexical note insertion on accepted pair.
        let subject=LibraryText.harbor.subjects.first { word in quote.indices.contains { quote[$0...].utf8.starts(with:word.utf8) } }
        let expected=try StrictReadingRecordJSON.proposeFixedNoteInsertion(in:acceptedRaw,count:pages.count,target:1,
                text:"连续原文",important:true,quote:quote,subject:subject)
        guard finalRaw==expected,try files[0].readCurrent()==oldImages[0],try files[1].readCurrent()==oldImages[1],
              try files[3].readCurrent()==oldImages[3],try files[4].readCurrent()==oldImages[4],
              case .present=try pending.presence(),case .present=try ack.presence()
        else { fail("exactFile") }
        // Independent bounded second path: same-page exact pair is no-op,
        // then two note commands; withheld second ACK must HOLD and keep first acknowledged view.
        let holdPath=CommandLine.arguments[2],holdStore=try C(path:holdPath,key:key),holdGate=G(fixtureWithholdOnSecondKey:key)
        let holdSeed=seedRaw(1,targetOffset);try holdStore.seed(holdSeed)
        guard case .opened(let holdOwner,let h0)=holdGate.open(key:key,window:UUID(),scene:UUID(),route:.continuousReader,edition:edition,store:holdStore),
              let holdRenderer=holdGate.designateRenderer(holdOwner,interactive:true),
              case .opened(let hEditor,let hNoop)=holdGate.openContinuousEditor(holdOwner,renderer:holdRenderer,
                  offeredOffset:targetOffset,acceptedOffset:targetOffset,page:1,quote:quote),hNoop==h0,
              let h1Ticket=holdGate.issueContinuousNote(hEditor,action:.save(text:"确认",important:true)),
              case .acknowledged(let h1)=holdGate.submit(h1Ticket),h1.revision==2
        else { fail("holdFirstAck") }
        let retainedFiles=try [F.Member.legacy,.backup,.pending1,.ack1].map{try F(path:holdPath,member:$0)}
        let retainedImages=try retainedFiles.map{try $0.readCurrent()}
        guard case .opened(let hEdit,let hSame)=holdGate.openContinuousEditor(holdOwner,renderer:holdRenderer,
                  offeredOffset:targetOffset,acceptedOffset:targetOffset,page:1,quote:quote),hSame==h1,
              hEdit.initial?.text=="确认",
              let h2Ticket=holdGate.issueContinuousNote(hEdit,action:.save(text:"未确认",important:false)),
              holdGate.submit(h2Ticket) == .uncertain,holdGate.lastAcknowledged(holdOwner)==h1,
              holdGate.close(holdOwner) == .hold,holdGate.issueContinuousNote(hEdit,action:.delete)==nil,
              holdStore.inspect() == .hold
        else { fail("uncertain") }
        guard (try C(path:holdPath,key:key)).inspect() == .hold,
              case .present=try F(path:holdPath,member:.pending2).presence(),
              case .absent=try F(path:holdPath,member:.ack2).presence(),
              try retainedFiles.map({try $0.readCurrent()})==retainedImages,
              h1.record.notes[1]?.text=="确认",h1.record.flowPosition==h0.record.flowPosition
        else { fail("holdReadback") }
        print("E02_CONTINUOUS_READER_NOTE_ROOT_GATE_ACTUAL_BACKEND_ONLY_OK")
    }
}
