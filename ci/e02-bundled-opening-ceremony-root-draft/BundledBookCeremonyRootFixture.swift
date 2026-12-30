import Foundation

@main struct BundledBookCeremonyRootFixture {
    typealias G=BundledFixtureRootProcessGate
    typealias C=BundledFixtureTwoCommandChain
    typealias E=BundledFixtureEnvelope
    typealias F=IsolatedNoReplaceFile
    typealias A=BundledLibrarySourceAdmission
    static func fail(_ code:String) -> Never {
        FileHandle.standardOutput.write(Data(("E02_BOOK_CEREMONY_FAILURE code="+code+"\n").utf8))
        preconditionFailure("bounded book opening ceremony")
    }
    @MainActor static func main() throws {
        guard CommandLine.arguments.count==3,CommandLine.arguments[1] != CommandLine.arguments[2]
        else { fail("args") }
        let key="reader.sample.mist",text=LibraryText.harbor,pages=text.pages
        guard pages.count>2 else { fail("source") }
        let edition=A.Edition(key:key,editionID:UUID(),title:"雾港来信",author:"林晚舟",text:text,isOwned:false,isPreparedImport:false)
        var initial=ReadingRecord(page:1);initial.toggleBookmark()
        initial.visit(ReadingWindow(count:pages.count,spread:true,anchor:1))
        initial.annotate(1,ReadingAnnotation(text:"ceremony retained note",important:true,quote:pages[1],subject:nil))
        let raw=try JSONEncoder().encode(initial)
        let chain=try C(path:CommandLine.arguments[1],key:key);try chain.seed(raw)
        let gate=G(),window=UUID(),scene=UUID(),state=chain.inspect()
        let current=try F(path:CommandLine.arguments[1],member:.envelope),original=try current.readCurrent()
        let p1=try F(path:CommandLine.arguments[1],member:.pending1),a1=try F(path:CommandLine.arguments[1],member:.ack1)
        guard case .rejected = gate.openForBookCeremony(key:key,window:window,scene:scene,route:.libraryAtlas,edition:edition,store:chain),
              case .opened(let canceled,let preview)=gate.openForBookCeremony(key:key,window:window,scene:scene,route:.fixedReader,edition:edition,store:chain),
              preview.revision==1,preview.record==initial,
              gate.openingProjection(canceled)==preview,gate.openingProjection(canceled)==preview,
              case .conflict = gate.openForBookCeremony(key:key,window:UUID(),scene:UUID(),route:.fixedReader,edition:edition,store:chain)
        else { fail("preview") }
        // A view may copy the read-only value, but it cannot publish it as a
        // record. No mode/points/destination rewrite during ceremony.
        var local=preview.record;local.page=0;local.continuous=true;local.flowPoints=28
        guard local != preview.record,gate.openingProjection(canceled)==preview,
              preview.record.continuous==nil,preview.record.flowPoints==nil,
              case .closed(let closed)=gate.cancelBookCeremony(canceled),closed==preview,
              gate.openingProjection(canceled)==nil,
              case .rejected = gate.completeBookCeremony(canceled),
              case .rejected = gate.cancelBookCeremony(canceled),
              chain.inspect()==state,try current.readCurrent()==original,
              case .absent = try p1.presence(),case .absent = try a1.presence()
        else { fail("cancel") }
        guard case .opened(let lost,_)=gate.openForBookCeremony(key:key,window:window,scene:scene,route:.fixedReader,edition:edition,store:chain)
        else { fail("scene") }
        gate.sceneInactive(window:window,scene:scene)
        guard gate.openingProjection(lost)==nil,case .rejected = gate.completeBookCeremony(lost),
              case .opened(let ticket,let same)=gate.openForBookCeremony(key:key,window:window,scene:UUID(),route:.fixedReader,edition:edition,store:chain),
              case .rejected = gate.completeBookCeremony(lost),case .rejected = gate.cancelBookCeremony(lost),
              gate.openingProjection(ticket)==same,
              chain.inspect()==state,try current.readCurrent()==original,
              case .absent = try p1.presence(),case .absent = try a1.presence()
        else { fail("scene") }
        guard case .opened(let owner,let reader)=gate.completeBookCeremony(ticket),
              reader==same,reader==preview,gate.openingProjection(ticket)==nil,
              case .rejected = gate.completeBookCeremony(ticket),case .rejected = gate.cancelBookCeremony(ticket),
              let render=gate.designateRenderer(owner,interactive:true),
              chain.inspect()==state,try current.readCurrent()==original,
              let action=gate.issue(owner,renderer:render,intent:.fixedPage(expected:1,target:2)),
              case .acknowledged(let ack)=gate.submit(action),ack.revision==2,ack.record.page==2,
              ack.record.notes==initial.notes,ack.record.bookmarks==initial.bookmarks,ack.record.seen==initial.seen,
              case .closed(let result)=gate.close(owner),result==ack
        else { fail("handoff") }

        // Actual continuous admitted route cannot be silently redirected to
        // fixed preview. Coherent source pair is retained until true handoff;
        // an unexpected actual backend command while pending causes HOLD.
        let body=ContinuousText(pages),offset=body.starts[0],target=body.starts[1]
        var flow=ReadingRecord(page:0);flow.continuous=true;flow.flowPoints=24
        guard body.resume(at:offset,edition:key,into:&flow) else { fail("source") }
        let activeRaw=try JSONEncoder().encode(flow)
        let second=try C(path:CommandLine.arguments[2],key:key);try second.seed(activeRaw)
        let other=G()
        guard case .rejected = other.openForBookCeremony(key:key,window:UUID(),scene:UUID(),route:.fixedReader,edition:edition,store:second),
              case .opened(let pending,let shown)=other.openForBookCeremony(key:key,window:UUID(),scene:UUID(),route:.continuousReader,edition:edition,store:second),
              shown.record==flow,other.openingProjection(pending)==shown,
              second.commit(.continuousMove(expectedOffset:offset,targetOffset:target)) == .acknowledged,
              other.openingProjection(pending)==nil,case .hold = other.completeBookCeremony(pending),
              case .hold = other.cancelBookCeremony(pending),
              case .hold = other.openForBookCeremony(key:key,window:UUID(),scene:UUID(),route:.continuousReader,edition:edition,store:second),
              case .admitted(let revision,let wire)=second.inspect(),revision==2,
              try E.admit(wire,legacy:activeRaw,backup:activeRaw,key:key).record.page==1
        else { fail("changed") }
        let p2=try F(path:CommandLine.arguments[2],member:.pending2),
            a2=try F(path:CommandLine.arguments[2],member:.ack2)
        guard case .absent = try p2.presence(),case .absent = try a2.presence()
        else { fail("changed") }
        print("E02_BOOK_CEREMONY_ROOT_READ_ONLY_HANDOFF_ACTUAL_BACKEND_ONLY_OK")
    }
}
