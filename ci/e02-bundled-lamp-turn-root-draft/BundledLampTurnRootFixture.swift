import Foundation

@main struct BundledLampTurnRootFixture {
    typealias G=BundledFixtureRootProcessGate
    typealias D=BundledRootCommandDispatcher
    typealias C=BundledFixtureTwoCommandChain
    typealias S=StrictReadingRecordJSON
    typealias A=BundledLibrarySourceAdmission
    typealias E=BundledFixtureEnvelope
    typealias F=IsolatedNoReplaceFile
    typealias Audio=AudioSessionOwnershipModel
    static func fail(_ code:String) -> Never {
        FileHandle.standardOutput.write(Data(("E02_LAMP_TURN_ROOT_FAILURE code="+code+"\n").utf8))
        preconditionFailure("bounded lamp turn root")
    }
    @MainActor static func main() throws {
        guard CommandLine.arguments.count==2 else { fail("args") }
        let path=CommandLine.arguments[1],key="reader.sample.mist",text=LibraryText.harbor,pages=text.pages
        guard pages.count>2,let next=LampText.neighbor(in:pages,from:0,step:1),
              let previous=LampText.neighbor(in:pages,from:next.0,step:-1),previous.0==0
        else { fail("source") }
        let body=ContinuousText(pages),offset=body.starts[0],target=next.0
        var record=ReadingRecord(page:0);record.continuous=true;record.flowPoints=22
        guard body.resume(at:offset,edition:key,into:&record),
              let pin=body.mark(at:body.starts[2],edition:key) else { fail("source") }
        record.addPassage(pin);record.toggleBookmark()
        record.visit(ReadingWindow(count:pages.count,spread:false,anchor:0))
        record.annotate(0,ReadingAnnotation(text:"retained exact note",important:true,quote:pages[0],subject:nil))
        let raw=try JSONEncoder().encode(record),source=LampText(pages[0])
        let pure=D.Intent.lampTurn(openingRaw:raw,expectedPage:0,expectedOffset:offset,step:1,targetPage:target,
            sourceText:source,targetText:next.1)
        guard case .proposed=D.propose(currentRaw:raw,key:key,intent:pure),
              D.propose(currentRaw:raw,key:key,intent:.lampTurn(openingRaw:raw,expectedPage:0,expectedOffset:offset+1,
                  step:1,targetPage:target,sourceText:source,targetText:next.1)) == .rejected,
              D.propose(currentRaw:raw,key:key,intent:.lampTurn(openingRaw:raw,expectedPage:0,expectedOffset:offset,
                  step:0,targetPage:0,sourceText:source,targetText:source)) == .rejected,
              D.propose(currentRaw:raw,key:key,intent:.lampTurn(openingRaw:raw,expectedPage:0,expectedOffset:offset,
                  step:1,targetPage:target,sourceText:LampText("foreign"),targetText:next.1)) == .rejected,
              D.propose(currentRaw:raw,key:key,intent:.lampTurn(openingRaw:raw,expectedPage:0,expectedOffset:offset,
                  step:1,targetPage:target,sourceText:source,targetText:LampText("foreign"))) == .rejected,
              case .proposed(let fixed)=D.propose(currentRaw:raw,key:key,intent:.exitFlow(expectedOffset:offset,absentMode:true)),
              case .proposed(let fixedTurn)=D.propose(currentRaw:fixed,key:key,intent:.lampTurn(openingRaw:fixed,expectedPage:0,
                  expectedOffset:nil,step:1,targetPage:target,sourceText:source,targetText:next.1)),
              try S.readingRecord(from:fixedTurn).page==target,
              try S.readingRecord(from:fixedTurn).flowPosition==record.flowPosition
        else { fail("typed") }
        let store=try C(path:path,key:key);try store.seed(raw)
        let gate=G(),edition=A.Edition(key:key,editionID:UUID(),title:"雾港来信",author:"林晚舟",text:text,
            isOwned:false,isPreparedImport:false)
        guard case .opened(let owner,_)=gate.open(key:key,window:UUID(),scene:UUID(),route:.continuousReader,edition:edition,store:store),
              let render=gate.designateRenderer(owner,interactive:true),
              let first=gate.designateLamp(owner,renderer:render),
              gate.issue(owner,renderer:render,intent:pure)==nil,
              gate.issue(owner,renderer:render,intent:.continuousMove(expectedOffset:offset,targetOffset:body.starts[target]))==nil,
              let oldLease=gate.beginLampPlayback(first),
              gate.acknowledgeLampActivation(first,lease:oldLease,accepted:true),
              let oldRequest=gate.nominateLampRequest(first,lease:oldLease,kind:.speech)
        else { fail("open") }
        _ = gate.designateRenderer(owner,interactive:false)
        guard gate.acceptNaturalLampCompletion(first,request:oldRequest)==nil,
              gate.issueManualLampTurn(first,step:1)==nil,
              let secondRender=gate.designateRenderer(owner,interactive:true),
              gate.designateLamp(owner,renderer:secondRender)==nil,
              gate.acknowledgeLampRelease(lease:oldLease,confirmed:true),
              let second=gate.designateLamp(owner,renderer:secondRender),
              let lease=gate.beginLampPlayback(second),gate.acknowledgeLampActivation(second,lease:lease,accepted:true),
              !gate.acknowledgeLampRelease(lease:oldLease,confirmed:true),
              gate.acceptNaturalLampCompletion(second,request:oldRequest)==nil
        else { fail("old") }
        let foreign=Audio()
        guard let foreignLease=foreign.explicitPlay(voice:UUID()),foreign.activationResult(foreignLease,accepted:true),
              let foreignRequest=foreign.nominate(foreignLease,kind:.speech),
              gate.acceptNaturalLampCompletion(second,request:foreignRequest)==nil,
              let pause=gate.nominateLampRequest(second,lease:lease,kind:.sentencePause),
              gate.acceptNaturalLampCompletion(second,request:pause)==nil,
              gate.acceptLampIntermediate(second,request:pause),
              let actual=gate.nominateLampRequest(second,lease:lease,kind:.speech),
              gate.issueManualLampTurn(second,step:1)==nil,
              let completion=gate.acceptNaturalLampCompletion(second,request:actual),
              gate.issueNaturalLampTurn(completion)==nil, // not released yet
              gate.acknowledgeLampRelease(lease:lease,confirmed:true)
        else { fail("terminal") }
        let p1=try F(path:path,member:.pending1),a1=try F(path:path,member:.ack1),
            p2=try F(path:path,member:.pending2),a2=try F(path:path,member:.ack2)
        guard case .absent = try p1.presence(),case .absent = try a1.presence(),
              let turn=gate.issueNaturalLampTurn(completion),gate.issueNaturalLampTurn(completion)==nil,
              case .acknowledged(let firstAck)=gate.submit(turn),firstAck.revision==2,
              firstAck.record.page==target,firstAck.record.continuous==true,
              let firstMarkData=firstAck.record.flowPosition,
              let firstMark=try? JSONDecoder().decode(PassageLocation.self,from:firstMarkData),
              let expected=body.mark(at:body.starts[target],edition:key),firstMark.sameStoredPin(expected),
              gate.issueManualLampTurn(second,step:-1)==nil,gate.issueNaturalLampTurn(completion)==nil
        else { fail("naturalAck") }
        let oldP=try p1.readCurrent(),oldA=try a1.readCurrent()
        guard case .admitted(let r2,let wire2)=store.inspect(),r2==2,
              let thirdRender=gate.designateRenderer(owner,interactive:true),
              let third=gate.designateLamp(owner,renderer:thirdRender),
              gate.issueManualLampTurn(third,step:0)==nil,gate.issueManualLampTurn(third,step:2)==nil,
              let delayed=gate.issueManualLampTurn(third,step:-1)
        else { fail("manual") }
        gate.cancelLamp(third)
        guard gate.submit(delayed) == .rejected,gate.issueManualLampTurn(third,step:-1)==nil,
              case .absent = try p2.presence(),case .absent = try a2.presence(),
              store.inspect() == .admitted(revision:2,envelope:wire2),
              let render4=gate.designateRenderer(owner,interactive:true),
              let session4=gate.designateLamp(owner,renderer:render4),
              let back=gate.issueManualLampTurn(session4,step:-1),
              case .acknowledged(let final)=gate.submit(back),final.revision==3,
              final.record.page==0,final.record.continuous==true,final.record.flowPoints==22,
              final.record.notes==record.notes,final.record.bookmarks==record.bookmarks,
              final.record.seen==record.seen,final.record.passageBookmarks==record.passageBookmarks,
              let data=final.record.flowPosition,let last=try? JSONDecoder().decode(PassageLocation.self,from:data),
              let expectedBack=body.mark(at:offset,edition:key),last.sameStoredPin(expectedBack),
              try p1.readCurrent()==oldP,try a1.readCurrent()==oldA,
              case .present = try p2.presence(),case .present = try a2.presence()
        else { fail("manualAck") }
        // Both actual changes must touch only original page and nested flow
        // mark token. No fabricated acoustic or visible rendering assertion.
        guard case .admitted(let r3,let wire3)=store.inspect(),r3==3 else { fail("lexical") }
        let changed=String(decoding:try E.parse(wire2).current,as:UTF8.self),
            finalText=String(decoding:try E.parse(wire3).current,as:UTF8.self),
            old=String(decoding:raw,as:UTF8.self)
        let token0=String(decoding:try JSONEncoder().encode(record.flowPosition!),as:UTF8.self),
            token1=String(decoding:try JSONEncoder().encode(firstMarkData),as:UTF8.self),
            token2=String(decoding:try JSONEncoder().encode(data),as:UTF8.self)
        guard old.components(separatedBy:token0).count==2,old.components(separatedBy:"\"page\":0").count==2,
              changed==old.replacingOccurrences(of:token0,with:token1).replacingOccurrences(of:"\"page\":0",with:"\"page\":"+String(target)),
              changed.components(separatedBy:token1).count==2,
              finalText==changed.replacingOccurrences(of:token1,with:token2).replacingOccurrences(of:"\"page\":"+String(target),with:"\"page\":0")
        else { fail("lexical") }
        // Unknown cessation is not permission to resume or re-acquire; no
        // additional backend command is attempted beyond the two receipts.
        guard let fifthRender=gate.designateRenderer(owner,interactive:true),
              let fifth=gate.designateLamp(owner,renderer:fifthRender),
              let holdLease=gate.beginLampPlayback(fifth),
              gate.acknowledgeLampActivation(fifth,lease:holdLease,accepted:true),
              let canceled=gate.nominateLampRequest(fifth,lease:holdLease,kind:.studio),
              gate.beginLampStop(fifth,lease:holdLease),
              gate.acceptNaturalLampCompletion(fifth,request:canceled)==nil,
              !gate.acknowledgeLampRelease(lease:holdLease,confirmed:false),
              !gate.acknowledgeLampRelease(lease:holdLease,confirmed:true),
              gate.issueManualLampTurn(fifth,step:1)==nil
        else { fail("releaseHold") }
        gate.cancelLamp(fifth)
        guard let heldRenderer=gate.designateRenderer(owner,interactive:true),
              gate.designateLamp(owner,renderer:heldRenderer)==nil,
              store.inspect() == .admitted(revision:3,envelope:wire3),
              try p1.readCurrent()==oldP,try a1.readCurrent()==oldA
        else { fail("releaseHold") }
        print("E02_LAMP_TURN_ROOT_ACTUAL_BACKEND_ABSTRACT_AUDIO_ONLY_OK")
    }
}
