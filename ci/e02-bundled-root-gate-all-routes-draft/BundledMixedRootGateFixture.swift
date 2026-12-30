import Foundation

@main struct BundledMixedRootGateFixture {
    typealias G=BundledFixtureRootProcessGate
    typealias C=BundledFixtureTwoCommandChain
    typealias D=BundledRootCommandDispatcher
    typealias A=BundledLibrarySourceAdmission
    typealias RN=BundledReaderNoteReservation
    static func fail(_ code:String) -> Never {
        FileHandle.standardOutput.write(Data(("E02_MIXED_ROOT_GATE_FAILURE code="+code+"\n").utf8))
        preconditionFailure("bounded mixed root gate")
    }
    @MainActor static func main() throws {
        let args=CommandLine.arguments
        guard args.count==4,Set(args.dropFirst()).count==3 else { fail("args") }
        let mist="reader.sample.mist",river="reader.sample.river",night="reader.sample.night"
        let gate=G(fixtureWithholdOnSecondKey:night)
        let w=UUID(),s=UUID()
        let m=A.Edition(key:mist,editionID:UUID(),title:"雾港来信",author:"林晚舟",text:.harbor,isOwned:false,isPreparedImport:false)
        let r=A.Edition(key:river,editionID:UUID(),title:"长河落日",author:"沈砚秋",text:.river,isOwned:false,isPreparedImport:false)
        let n=A.Edition(key:night,editionID:UUID(),title:"夜行手记",author:"苏蔓青",text:.night,isOwned:false,isPreparedImport:false)
        let ms=try C(path:args[1],key:mist), rs=try C(path:args[2],key:river), ns=try C(path:args[3],key:night)
        let quote="收信的地址却是一座早已停用的灯塔。"
        let block=m.text.pages[0].components(separatedBy:"\n\n")[2]
        let raw=Data(#"  {"page":0,"bookmarks":[1],"visited":[0],"annotations":{"0":{"text":"旧","important":false,"quote":"收信的地址却是一座早已停用的灯塔。","subject":"灯塔"},"1":{"text":"兄弟","important":true,"quote":"雾港的最后一班渡船刚走，栈桥上只剩下替人看行李的老陈。"}}}  "#.utf8)
        try ms.seed(raw)
        let initial=ms.inspect()
        guard case .opened(let reader,let p0)=gate.open(key:mist,window:w,scene:s,route:.fixedReader,edition:m,store:ms),
              p0.revision==1,case .conflict=gate.open(key:mist,window:UUID(),scene:UUID(),route:.libraryAtlas,edition:m,store:ms),
              let rr=gate.designateRenderer(reader,interactive:true),
              let stale=gate.openReaderEditor(reader,renderer:rr,blockIndex:1,offered:block),
              stale.quote==quote,
              let delayed=gate.issueReaderNote(stale,action:.save(text:"不能写",important:true)),
              gate.designateRenderer(reader,interactive:false)==nil,
              gate.issueReaderNote(stale,action:.delete)==nil,gate.submit(delayed) == .rejected,
              let fresh=gate.designateRenderer(reader,interactive:true),
              gate.openReaderEditor(reader,renderer:fresh,blockIndex:0,offered:block)==nil,
              ms.inspect()==initial else { fail("readerStale") }

        // An independently valid pure Reader ticket cannot be smuggled into
        // the generic root issue path; only the gate-owned reservation.
        let foreignOwner=UUID(),foreignSession=UUID(),foreign=RN(owner:foreignOwner,session:foreignSession)
        let foreignRoute=RN.Route(owner:foreignOwner,session:foreignSession,edition:m.editionID,key:mist,
            pages:m.text.pages,subjects:m.text.subjects,page:0,compact:false,rendererGeneration:UUID())
        let fr=try foreign.registerRenderer(foreignRoute).get()
        let fa=try foreign.designateAction(fr,blockIndex:1,offered:block).get()
        let fo=try foreign.begin(fa,openingData:raw).get()
        guard gate.issue(reader,renderer:fresh,intent:.fixedReaderNote(.init(reservation:foreign,ticket:fo.ticket,
                    currentRoute:foreignRoute,editions:[m],action:.delete(retainedQuote:quote))))==nil else { fail("genericTicket") }
        foreign.cancel(fo.ticket)
        guard let editor=gate.openReaderEditor(reader,renderer:fresh,blockIndex:1,offered:block),
              editor.quote==quote,editor.initial?.text=="旧",
              let edit=gate.issueReaderNote(editor,action:.save(text:"阅读确认",important:true)),
              case .acknowledged(let p1)=gate.submit(edit),p1.revision==2,p1.record.notes[0]?.text=="阅读确认",
              p1.record.notes[0]?.quote==quote,gate.submit(edit) == .rejected,
              gate.issueReaderNote(editor,action:.delete)==nil else { fail("readerAck") }
        guard case .opened(let library,let same)=gate.transition(reader,to:.libraryAtlas),same==p1,
              gate.openReaderEditor(reader,renderer:fresh,blockIndex:1,offered:block)==nil,
              let lr=gate.designateRenderer(library,interactive:true),
              let lib=gate.openLibraryExisting(library,renderer:lr,target:1,displayed:p1.record.notes[1]!),
              let li=gate.issueLibraryNote(lib,action:.save(text:"馆藏确认",important:true)),
              case .acknowledged(let p2)=gate.submit(li),p2.revision==3,
              p2.record.notes[0]?.text=="阅读确认",p2.record.notes[1]?.text=="馆藏确认",
              p2.record.notes[1]?.quote==p1.record.notes[1]?.quote,
              gate.submit(li) == .rejected,gate.close(library) == .closed(p2)
        else { fail("libraryAck") }

        // Explicit entry and saved pin jump derive actual raw expectation from
        // the gate. No generic intent carrying an outside raw is admitted.
        let body=ContinuousText(r.text.pages),offset=body.starts[1]+3
        let pin=body.mark(at:offset,edition:river)!
        let pinText=String(decoding:try JSONEncoder().encode(pin),as:UTF8.self)
        let rrRaw=Data((#" { "page":0,"bookmarks":[0,2],"visited":[0],"savedPassages":["# + pinText + "] } ").utf8)
        try rs.seed(rrRaw)
        guard case .opened(let fixed,_)=gate.open(key:river,window:UUID(),scene:UUID(),route:.fixedReader,edition:r,store:rs),
              let fixedRenderer=gate.designateRenderer(fixed,interactive:true),
              gate.issue(fixed,renderer:fixedRenderer,intent:.explicitEntry(openingRaw:rrRaw,expectedPage:0,initialPoints:22))==nil,
              let entry=gate.issueExplicitEntry(fixed,renderer:fixedRenderer,initialPoints:22),
              case .acknowledged(let active)=gate.submit(entry),active.revision==2,active.record.continuous==true,active.record.flowPoints==22,
              gate.issueExplicitEntry(fixed,renderer:fixedRenderer,initialPoints:24)==nil,
              case .opened(let flow,let projected)=gate.transition(fixed,to:.continuousReader),projected==active,
              let flowRenderer=gate.designateRenderer(flow,interactive:true),
              gate.issue(flow,renderer:flowRenderer,intent:.savedPinJump(openingRaw:rrRaw,expectedPage:0,expectedMode:true,
                    selected:pin,targetPage:1,targetOffset:offset))==nil,
              let wrong=gate.issueSavedPinJump(flow,renderer:flowRenderer,selected:pin,targetPage:0,targetOffset:offset),
              gate.submit(wrong) == .rejected,
              let jump=gate.issueSavedPinJump(flow,renderer:flowRenderer,selected:pin,targetPage:1,targetOffset:offset),
              case .acknowledged(let jumped)=gate.submit(jump),jumped.revision==3,jumped.record.page==1,
              jumped.record.continuous==true,jumped.record.flowPoints==22,
              jumped.record.passageBookmarks.first?.sameStoredPin(pin)==true,
              gate.close(flow) == .closed(jumped)
        else { fail("entryJump") }

        // A real second Reader note creation reaches file readback but omits
        // ACK. The gate keeps its last acknowledged projection (no new note).
        let nraw=Data(#" { "page":0,"bookmarks":[],"continuous":false } "#.utf8)
        try ns.seed(nraw)
        guard case .opened(let no,_)=gate.open(key:night,window:UUID(),scene:UUID(),route:.fixedReader,edition:n,store:ns),
              let nr=gate.designateRenderer(no,interactive:true),
              let move=gate.issue(no,renderer:nr,intent:.fixedPage(expected:0,target:1)),
              case .acknowledged(let before)=gate.submit(move),before.revision==2,before.record.page==1,
              before.record.notes[1]==nil,gate.openReaderEditor(no,renderer:nr,blockIndex:1,offered:block)==nil,
              let afterRenderer=gate.designateRenderer(no,interactive:true),
              let offered=n.text.pages[1].components(separatedBy:"\n\n").last,
              let note=gate.openReaderEditor(no,renderer:afterRenderer,blockIndex:1,offered:offered),
              let save=gate.issueReaderNote(note,action:.save(text:"未确认笔记",important:true)),
              gate.submit(save) == .uncertain,ns.inspect() == .hold,
              gate.lastAcknowledged(no)==before,gate.close(no) == .hold,
              gate.issueReaderNote(note,action:.delete)==nil,
              case .hold=gate.open(key:night,window:UUID(),scene:UUID(),route:.fixedReader,edition:n,store:ns)
        else { fail("heldNote") }
        let actual=try IsolatedNoReplaceFile(path:args[3],member:.envelope).readCurrent().raw
        let h=try BundledFixtureEnvelope.parse(actual)
        let rec=try StrictReadingRecordJSON.readingRecord(from:h.current)
        guard h.revision==3,rec.notes[1]?.text=="未确认笔记",
              rec.notes[1]?.quote==offered,case .absent=try IsolatedNoReplaceFile(path:args[3],member:.ack2).presence()
        else { fail("heldExact") }
        print("E02_MIXED_ROOT_GATE_ACTUAL_BACKEND_ONLY_OK")
    }
}
