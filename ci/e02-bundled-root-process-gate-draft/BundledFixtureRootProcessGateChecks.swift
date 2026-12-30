import Foundation

@main struct BundledFixtureRootProcessGateChecks {
    typealias G=BundledFixtureRootProcessGate
    typealias C=BundledFixtureTwoCommandChain
    static func fail(_ code:String) -> Never {
        FileHandle.standardOutput.write(Data(("E02_ROOT_GATE_FAILURE code="+code+"\n").utf8))
        preconditionFailure("bounded root gate")
    }
    @MainActor static func main() throws {
        let args=CommandLine.arguments
        guard args.count==3,args[1] != args[2] else { fail("args") }
        let key="reader.sample.mist", other="reader.sample.river"
        let raw=Data(#" { "page":0,"bookmarks":[2,0],"continuous":false,"flowPoints":24,"annotations":{"0":{"text":"保留","important":true,"quote":"信封上是她自己的字。"}} } "#.utf8)
        let otherRaw=Data(#" {"page":0,"bookmarks":[],"continuous":false,"flowPoints":24} "#.utf8)
        let mist=try C(path:args[1],key:key), river=try C(path:args[2],key:other)
        try mist.seed(raw); try river.seed(otherRaw)
        let original=mist.inspect(), otherOriginal=river.inspect()
        let gate=G(fixtureWithholdOnSecondKey:key)
        let w1=UUID(), s1=UUID(), w2=UUID(), s2=UUID(), w3=UUID(), s3=UUID()
        guard case .opened(let owner,let p0)=gate.open(key:key,window:w1,scene:s1,route:.fixedReader,store:mist),
              p0.revision==1,p0.record.page==0,
              case .conflict=gate.open(key:key,window:w2,scene:s2,route:.libraryAtlas,store:mist),
              case .opened(let riverOwner,let riverProjection)=gate.open(key:other,window:w2,scene:s2,route:.fixedReader,store:river),
              riverProjection.revision==1, riverProjection.record.page==0,
              case .rejected=gate.open(key:"reader.sample.other",window:w3,scene:s3,route:.fixedReader,store:mist)
        else { fail("exclusive") }

        // A hidden/preview designation invalidates the previous interactive
        // renderer, then a later spread renderer invalidates another delayed
        // landing before its callback can issue or consume anything.
        guard let first=gate.designateRenderer(owner,interactive:true),
              let hiddenDelayed=gate.issue(owner,renderer:first,intent:.fixedPage(expected:0,target:1)),
              gate.designateRenderer(owner,interactive:false)==nil,
              gate.issue(owner,renderer:first,intent:.fixedPage(expected:0,target:1))==nil,
              gate.submit(hiddenDelayed) == .rejected,
              let spread=gate.designateRenderer(owner,interactive:true),
              let spreadDelayed=gate.issue(owner,renderer:spread,intent:.fixedPage(expected:0,target:1)),
              let active=gate.designateRenderer(owner,interactive:true),
              gate.issue(owner,renderer:spread,intent:.fixedPage(expected:0,target:1))==nil,
              gate.submit(spreadDelayed) == .rejected,
              let superseded=gate.issue(owner,renderer:active,intent:.fixedPage(expected:0,target:3)),
              let accepted=gate.issue(owner,renderer:active,intent:.fixedPage(expected:0,target:1)),
              gate.submit(superseded) == .rejected,
              mist.inspect()==original else { fail("staleRenderer") }
        guard case .acknowledged(let moved)=gate.submit(accepted),
              moved.revision==2,moved.record.page==1,
              moved.record.notes[0]?.text=="保留",
              gate.submit(accepted) == .rejected,
              gate.lastAcknowledged(owner)==moved else { fail("ack") }
        let settled=mist.inspect()
        guard case .admitted(let rev,_)=settled,rev==2,river.inspect()==otherOriginal else { fail("storeAfterAck") }

        // Actual route generation changes; old Reader lease and old renderer
        // cannot mint or submit under Atlas or a replacement Reader.
        guard let old=gate.issue(owner,renderer:active,intent:.fixedPage(expected:1,target:2)),
              case .opened(let library,let libraryProjection)=gate.transition(owner,to:.libraryAtlas),
              libraryProjection==moved,
              let libraryRenderer=gate.designateRenderer(library,interactive:true),
              gate.issue(library,renderer:libraryRenderer,intent:.fixedPage(expected:1,target:2))==nil,
              gate.issue(owner,renderer:active,intent:.fixedPage(expected:1,target:2))==nil,
              gate.submit(old) == .rejected,
              case .opened(let resumed,let resumedProjection)=gate.transition(library,to:.fixedReader),
              resumedProjection==moved,
              gate.designateRenderer(library,interactive:true)==nil,
              let resumedRenderer=gate.designateRenderer(resumed,interactive:true),
              let noop=gate.issue(resumed,renderer:resumedRenderer,intent:.fixedPage(expected:1,target:1)),
              gate.submit(noop) == .unchanged(moved),
              mist.inspect()==settled else { fail("routeNoop") }
        guard let lateClose=gate.issue(resumed,renderer:resumedRenderer,intent:.fixedPage(expected:1,target:2)),
              gate.close(resumed) == .closed(moved),
              gate.submit(lateClose) == .rejected,
              gate.designateRenderer(resumed,interactive:true)==nil,
              mist.inspect()==settled else { fail("close") }

        // Same-key new owner after verified close; old callbacks not revived.
        // Second genuine command uses controlled omitted ACK in actual backend.
        guard case .opened(let replacement,let reopen)=gate.open(key:key,window:w2,scene:s2,route:.fixedReader,store:mist),
              reopen==moved,
              gate.issue(resumed,renderer:resumedRenderer,intent:.fixedPage(expected:1,target:2))==nil,
              let newRenderer=gate.designateRenderer(replacement,interactive:true),
              let uncertain=gate.issue(replacement,renderer:newRenderer,intent:.fixedVisit(expected:1,spread:true,explicitFirstVisit:true)),
              gate.submit(uncertain) == .uncertain,
              mist.inspect() == .hold,
              gate.lastAcknowledged(replacement)==moved,
              gate.issue(replacement,renderer:newRenderer,intent:.fixedPage(expected:1,target:2))==nil,
              gate.submit(uncertain) == .rejected,
              gate.close(replacement) == .hold,
              case .hold=gate.open(key:key,window:w3,scene:s3,route:.fixedReader,store:mist)
        else { fail("uncertainClose") }

        // Separate book and scene are not collateral blocked. Inactivity
        // discards a pending callback and retires only that actual gate slot.
        guard let riverRenderer=gate.designateRenderer(riverOwner,interactive:true),
              let riverNoop=gate.issue(riverOwner,renderer:riverRenderer,intent:.fixedPage(expected:0,target:0)),
              gate.submit(riverNoop) == .unchanged(riverProjection),
              let inactiveDelayed=gate.issue(riverOwner,renderer:riverRenderer,intent:.fixedPage(expected:0,target:1))
        else { fail("otherBook") }
        gate.sceneInactive(window:w2,scene:s2)
        guard gate.submit(inactiveDelayed) == .rejected,
              gate.designateRenderer(riverOwner,interactive:true)==nil,
              river.inspect()==otherOriginal,
              case .opened(let reopenedRiver,let sameRiver)=gate.open(key:other,window:w3,scene:s3,route:.fixedReader,store:river),
              sameRiver==riverProjection,gate.close(reopenedRiver) == .closed(sameRiver),
              river.inspect()==otherOriginal,
              gate.lastAcknowledged(replacement)==moved,mist.inspect() == .hold
        else { fail("scene") }
        print("E02_FIXTURE_ROOT_PROCESS_GATE_ACTUAL_BACKEND_ONLY_OK")
    }
}
