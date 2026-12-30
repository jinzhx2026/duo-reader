import Foundation

@main struct BundledExplicitReentryRootFixture {
    typealias D=BundledRootCommandDispatcher
    typealias S=StrictReadingRecordJSON
    typealias G=BundledFixtureRootProcessGate
    typealias C=BundledFixtureTwoCommandChain
    typealias F=IsolatedNoReplaceFile
    typealias E=BundledFixtureEnvelope
    typealias A=BundledLibrarySourceAdmission
    static func fail(_ c:String) -> Never {
        FileHandle.standardOutput.write(Data(("E02_EXPLICIT_REENTRY_FAILURE code="+c+"\n").utf8))
        preconditionFailure("bounded explicit reentry")
    }
    @MainActor static func main() throws {
        guard CommandLine.arguments.count==2 else { fail("args") }
        let path=CommandLine.arguments[1],key="reader.sample.mist",text=LibraryText.harbor,pages=text.pages
        guard pages.count>2 else { fail("source") }
        let body=ContinuousText(pages),offset=body.starts[0],target=body.starts[1]
        var record=ReadingRecord(page:0)
        record.continuous=true;record.flowPoints=22
        guard body.resume(at:offset,edition:key,into:&record),
              let pin=body.mark(at:body.starts[2],edition:key) else { fail("source") }
        record.addPassage(pin);record.toggleBookmark()
        record.visit(ReadingWindow(count:pages.count,spread:true,anchor:0))
        record.annotate(0,ReadingAnnotation(text:"retained exact note",important:true,quote:pages[0],subject:nil))
        let active=try JSONEncoder().encode(record)
        // Full real typed source sequence: actual exit → actual fixed turn →
        // distinct owner-action proposal. This is not three committed receipts.
        guard case .proposed(let exited)=D.propose(currentRaw:active,key:key,intent:.exitFlow(expectedOffset:offset,absentMode:true)),
              case .proposed(let turned)=D.propose(currentRaw:exited,key:key,intent:.fixedPage(expected:0,target:1)),
              case .proposed(let samePage)=D.propose(currentRaw:exited,key:key,intent:.explicitEntry(openingRaw:exited,expectedPage:0,initialPoints:nil)),
              try S.readingRecord(from:samePage).flowPosition==record.flowPosition
        else { fail("sequence") }
        let cross=D.Intent.explicitReentry(openingRaw:turned,expectedPage:1,historicalOffset:offset,initialPoints:nil)
        guard D.propose(currentRaw:turned,key:key,intent:.explicitEntry(openingRaw:turned,expectedPage:1,initialPoints:nil)) == .rejected,
              D.propose(currentRaw:exited,key:key,intent:.explicitReentry(openingRaw:exited,expectedPage:0,historicalOffset:offset,initialPoints:nil)) == .rejected,
              D.propose(currentRaw:turned,key:key,intent:.explicitReentry(openingRaw:turned,expectedPage:1,historicalOffset:offset+1,initialPoints:nil)) == .rejected,
              D.propose(currentRaw:turned,key:key,intent:.explicitReentry(openingRaw:exited,expectedPage:1,historicalOffset:offset,initialPoints:nil)) == .rejected,
              D.propose(currentRaw:turned,key:"reader.sample.river",intent:cross) == .rejected,
              case .proposed(let pure)=D.propose(currentRaw:turned,key:key,intent:cross)
        else { fail("negative") }
        var bad=try S.readingRecord(from:turned)
        bad.flowPosition=Data("{}".utf8)
        let malformed=try JSONEncoder().encode(bad)
        bad.flowPosition=nil
        let noHistory=try JSONEncoder().encode(bad)
        guard D.propose(currentRaw:malformed,key:key,intent:.explicitReentry(openingRaw:malformed,expectedPage:1,historicalOffset:offset,initialPoints:nil)) == .rejected,
              D.propose(currentRaw:noHistory,key:key,intent:.explicitReentry(openingRaw:noHistory,expectedPage:1,historicalOffset:offset,initialPoints:nil)) == .rejected
        else { fail("negative") }
        let sourceResult=try S.readingRecord(from:pure)
        guard sourceResult.page==1,sourceResult.continuous==true,sourceResult.flowPoints==22,
              let sourceMarkData=sourceResult.flowPosition,
              let sourceMark=try? JSONDecoder().decode(PassageLocation.self,from:sourceMarkData),
              let exact=body.mark(at:target,edition:key),sourceMark.sameStoredPin(exact),
              sourceResult.notes==record.notes,sourceResult.bookmarks==record.bookmarks,
              sourceResult.seen==record.seen,sourceResult.passageBookmarks==record.passageBookmarks
        else { fail("source") }

        // Real existing bounded file backend starts from actual exit proposal
        // bytes, then commits deliberate fixed turn and explicit reentry.
        let chain=try C(path:path,key:key)
        try chain.seed(exited)
        let gate=G(),edition=A.Edition(key:key,editionID:UUID(),title:"雾港来信",author:"林晚舟",
            text:text,isOwned:false,isPreparedImport:false)
        guard case .opened(let owner,_)=gate.open(key:key,window:UUID(),scene:UUID(),route:.fixedReader,edition:edition,store:chain),
              let renderer=gate.designateRenderer(owner,interactive:true),
              let turn=gate.issue(owner,renderer:renderer,intent:.fixedPage(expected:0,target:1)),
              case .acknowledged(let fixed)=gate.submit(turn),fixed.revision==2,fixed.record.page==1,
              case .admitted(let r2,let wire2)=chain.inspect(),r2==2,
              try E.parse(wire2).current==turned
        else { fail("turn") }
        let p1=try F(path:path,member:.pending1),a1=try F(path:path,member:.ack1),
            p2=try F(path:path,member:.pending2),a2=try F(path:path,member:.ack2)
        let oldP=try p1.readCurrent(),oldA=try a1.readCurrent()
        guard gate.issueExplicitReentry(owner,renderer:renderer,initialPoints:nil)==nil,
              let fresh=gate.designateRenderer(owner,interactive:true),
              gate.issue(owner,renderer:fresh,intent:cross)==nil,
              let wrong=gate.issueExplicitEntry(owner,renderer:fresh,initialPoints:nil),
              gate.submit(wrong) == .rejected,
              let delayed=gate.issueExplicitReentry(owner,renderer:fresh,initialPoints:nil)
        else { fail("stale") }
        _ = gate.designateRenderer(owner,interactive:false)
        guard gate.submit(delayed) == .rejected,
              case .absent = try p2.presence(),case .absent = try a2.presence(),
              chain.inspect() == .admitted(revision:2,envelope:wire2),
              let live=gate.designateRenderer(owner,interactive:true),
              let action=gate.issueExplicitReentry(owner,renderer:live,initialPoints:nil),
              case .acknowledged(let acknowledged)=gate.submit(action),acknowledged.revision==3,
              gate.submit(action) == .rejected
        else { fail("ack") }
        guard case .admitted(let r3,let wire3)=chain.inspect(),r3==3,
              let markData=acknowledged.record.flowPosition,
              let mark=try? JSONDecoder().decode(PassageLocation.self,from:markData),
              mark.sameStoredPin(exact),acknowledged.record.page==1,acknowledged.record.continuous==true,
              acknowledged.record.flowPoints==22,acknowledged.record.notes==record.notes,
              acknowledged.record.bookmarks==record.bookmarks,acknowledged.record.seen==record.seen,
              acknowledged.record.passageBookmarks==record.passageBookmarks,
              try p1.readCurrent()==oldP,try a1.readCurrent()==oldA,
              case .present = try p2.presence(),case .present = try a2.presence()
        else { fail("preserve") }
        let oldRaw=String(decoding:turned,as:UTF8.self),final=String(decoding:try E.parse(wire3).current,as:UTF8.self)
        let beforeToken=String(decoding:try JSONEncoder().encode(record.flowPosition!),as:UTF8.self)
        let afterToken=String(decoding:try JSONEncoder().encode(markData),as:UTF8.self)
        let replacing=oldRaw.replacingOccurrences(of:beforeToken,with:afterToken)
        guard oldRaw.components(separatedBy:beforeToken).count==2,replacing.last=="}",
              final==String(replacing.dropLast())+",\"continuous\":true}"
        else { fail("lexical") }
        print("E02_EXPLICIT_HISTORICAL_REENTRY_ROOT_ACTUAL_BACKEND_ONLY_OK")
    }
}
