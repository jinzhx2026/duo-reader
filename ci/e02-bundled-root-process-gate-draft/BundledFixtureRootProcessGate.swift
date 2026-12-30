import Foundation

/// Dormant process-local root gate over the actual bounded synthetic chain.
/// A real SwiftUI root must own this reference and map genuine window/scene,
/// route and renderer lifecycle onto it. These IDs are not proof of UIKit
/// ownership; the fixture uses synthetic ones. No App activation.
@MainActor
final class BundledFixtureRootProcessGate {
    typealias D = BundledRootCommandDispatcher
    typealias C = BundledFixtureTwoCommandChain
    enum Route { case fixedReader, continuousReader, libraryAtlas }
    struct Projection: Equatable {
        let revision:UInt64
        let record:ReadingRecord // projection only; never accepted as a write
    }
    final class Owner {
        fileprivate let key:String
        fileprivate let window:UUID
        fileprivate let scene:UUID
        fileprivate let route:Route
        fileprivate let generation=UUID()
        fileprivate init(key:String,window:UUID,scene:UUID,route:Route) {
            self.key=key;self.window=window;self.scene=scene;self.route=route
        }
    }
    final class Renderer {
        fileprivate let owner:Owner
        fileprivate let epoch=UUID()
        fileprivate init(_ owner:Owner) { self.owner=owner }
    }
    final class ActionTicket {
        fileprivate let owner:Owner
        fileprivate let renderer:Renderer
        fileprivate let intent:D.Intent
        fileprivate init(owner:Owner,renderer:Renderer,intent:D.Intent) {
            self.owner=owner;self.renderer=renderer;self.intent=intent
        }
    }
    enum Opening { case opened(Owner,Projection), conflict, rejected, hold }
    enum Submission:Equatable { case acknowledged(Projection), unchanged(Projection), rejected, unsupported, hold, uncertain }
    enum Closing:Equatable { case closed(Projection), rejected, hold }
    private final class Slot {
        var owner:Owner
        let store:C
        var state:C.State // exact admitted envelope, never exposed to caller
        var projection:Projection
        var renderer:Renderer?
        var pending:ActionTicket?
        var held=false
        init(owner:Owner,store:C,state:C.State,projection:Projection) {
            self.owner=owner;self.store=store;self.state=state;self.projection=projection
        }
    }
    private var slots:[String:Slot]=[:]
    private var blockedKeys:Set<String>=[] // at most canonical four keys
    private let withholdOnSecondKey:String? // test-only controlled backend checkpoint
    init(fixtureWithholdOnSecondKey:String?=nil) { withholdOnSecondKey=fixtureWithholdOnSecondKey }

    private func decode(_ state:C.State,key:String) -> Projection? {
        guard case .admitted(let revision,let raw)=state,
              let h=try? BundledFixtureEnvelope.parse(raw), h.revision==revision,
              h.key==Data(key.utf8),
              let r=try? StrictReadingRecordJSON.readingRecord(from:h.current) else { return nil }
        return Projection(revision:revision,record:r)
    }
    private func compatible(_ route:Route,_ projection:Projection) -> Bool {
        switch route {
        case .fixedReader: return projection.record.continuous != true
        case .continuousReader: return projection.record.continuous == true
        case .libraryAtlas: return true
        }
    }
    private func allowed(_ route:Route,_ intent:D.Intent) -> Bool {
        switch (route,intent) {
        case (.fixedReader,.fixedPage),(.fixedReader,.fixedVisit): return true
        case (.continuousReader,.continuousMove),(.continuousReader,.printedVisit),
             (.continuousReader,.flowPoints),(.continuousReader,.exitFlow),
             (.continuousReader,.insertPin),(.continuousReader,.deletePin): return true
        case (.libraryAtlas,.libraryExistingNote),(.libraryAtlas,.libraryNewNote): return true
        case (_,.unsupported): return true
        default: return false
        }
    }
    private func active(_ owner:Owner) -> Slot? {
        guard let slot=slots[owner.key], slot.owner === owner, slot.owner.generation == owner.generation, !slot.held else { return nil }
        return slot
    }
    private func revokeAction(_ action:ActionTicket) {
        switch action.intent {
        case .libraryExistingNote(let e): e.reservation.revoke(e.ticket)
        case .libraryNewNote(let e): e.reservation.revokeNew(e.ticket)
        default: break
        }
    }
    private func revoke(_ slot:Slot) {
        // Dropped command must not leave a second Library bearer usable.
        if let action=slot.pending { revokeAction(action) }
        slot.pending=nil
    }
    private func revokeRenderer(_ slot:Slot) { revoke(slot);slot.renderer=nil }
    private func latch(_ slot:Slot) {
        revokeRenderer(slot);slot.held=true;blockedKeys.insert(slot.owner.key)
    }
    private func unchanged(_ slot:Slot) -> Bool { slot.store.inspect()==slot.state }

    // Root-only synchronous creation from actual admitted store; UI must never
    // be given an authority object that can issue a new owner or renderer.
    func open(key:String,window:UUID,scene:UUID,route:Route,store:C) -> Opening {
        guard (try? BundledFixtureEnvelope.Source.canonical(key)) != nil else { return .rejected }
        guard !blockedKeys.contains(key) else { return .hold }
        guard slots[key]==nil else { return .conflict }
        let state=store.inspect()
        guard let projection=decode(state,key:key) else { blockedKeys.insert(key);return .hold }
        guard compatible(route,projection) else { return .rejected }
        let owner=Owner(key:key,window:window,scene:scene,route:route)
        slots[key]=Slot(owner:owner,store:store,state:state,projection:projection)
        return .opened(owner,projection)
    }
    // A route change retires old owner, renderer, and pending action before
    // creating a replacement generation. Never revive from its old callback.
    func transition(_ owner:Owner,to route:Route) -> Opening {
        guard let slot=active(owner) else { return blockedKeys.contains(owner.key) ? .hold : .rejected }
        guard unchanged(slot) else { latch(slot);return .hold }
        guard compatible(route,slot.projection) else { return .rejected }
        revokeRenderer(slot)
        let next=Owner(key:owner.key,window:owner.window,scene:owner.scene,route:route)
        slot.owner=next
        return .opened(next,slot.projection)
    }

    // Root designates true mounted interactive renderer. Visible state is
    // caller evidence, not proof of the real view tree. Hidden/preview gets no
    // ticket and invalidates the prior renderer's delayed callbacks.
    func designateRenderer(_ owner:Owner,interactive:Bool) -> Renderer? {
        guard let slot=active(owner) else { return nil }
        guard unchanged(slot) else { latch(slot);return nil }
        revokeRenderer(slot)
        guard interactive,compatible(owner.route,slot.projection) else { return nil }
        let renderer=Renderer(owner);slot.renderer=renderer
        return renderer
    }

    // Call at action issuance, not on async completion. Capture actual typed
    // intent and immutable renderer identity now. No caller-supplied intent at
    // submit and no reacquire through stale owner/renderer.
    func issue(_ owner:Owner,renderer:Renderer,intent:D.Intent) -> ActionTicket? {
        guard let slot=active(owner), renderer.owner === owner,
              slot.renderer === renderer, slot.renderer?.epoch == renderer.epoch, compatible(owner.route,slot.projection),
              allowed(owner.route,intent) else { return nil }
        guard unchanged(slot) else { latch(slot);return nil }
        revoke(slot)
        let action=ActionTicket(owner:owner,renderer:renderer,intent:intent)
        slot.pending=action
        return action
    }

    func submit(_ action:ActionTicket) -> Submission {
        guard let slot=active(action.owner), slot.pending === action,
              slot.renderer === action.renderer, slot.renderer?.epoch == action.renderer.epoch, action.renderer.owner === slot.owner
        else { return .rejected }
        // Consume before dispatch so even same-value replay cannot submit.
        slot.pending=nil
        defer { revokeAction(action) } // including backend HOLD before dispatcher consumes its Library ticket
        guard unchanged(slot), compatible(slot.owner.route,slot.projection),
              allowed(slot.owner.route,action.intent) else {
            latch(slot);return .hold
        }
        let before=slot.projection
        let withhold=before.revision==2 && withholdOnSecondKey.map{ Data($0.utf8)==Data(slot.owner.key.utf8) }==true
        let result=slot.store.commit(action.intent,omitAckForFixture:withhold)
        switch result {
        case .acknowledged:
            let actual=slot.store.inspect()
            guard let next=decode(actual,key:slot.owner.key),
                  before.revision<UInt64.max, next.revision==before.revision+1 else { latch(slot);return .uncertain }
            slot.state=actual;slot.projection=next
            if !compatible(slot.owner.route,next) { revokeRenderer(slot) }
            return .acknowledged(next)
        case .unchanged:
            guard unchanged(slot) else { latch(slot);return .hold }
            return .unchanged(before)
        case .rejected:
            guard unchanged(slot) else { latch(slot);return .hold }
            return .rejected
        case .unsupported:
            guard unchanged(slot) else { latch(slot);return .hold }
            return .unsupported
        case .hold: latch(slot);return .hold
        case .uncertain: latch(slot);return .uncertain
        }
    }

    // Last acknowledged projection remains visible for held owner but cannot
    // be treated as a fresh current snapshot or submitted as a record.
    func lastAcknowledged(_ owner:Owner) -> Projection? {
        guard let slot=slots[owner.key], slot.owner === owner else { return nil }
        return slot.projection
    }
    // Close is a readback check and retirement, never a whole-record save.
    func close(_ owner:Owner) -> Closing {
        guard let slot=slots[owner.key], slot.owner === owner else { return .rejected }
        guard !slot.held, unchanged(slot) else { latch(slot);return .hold }
        revokeRenderer(slot);slots.removeValue(forKey:owner.key)
        return .closed(slot.projection)
    }
    // Root-only scene losing eligibility; synchronous gate means no background
    // writer can be in-flight here. Retire even if unsubmitted action exists.
    func sceneInactive(window:UUID,scene:UUID) {
        let affected=slots.values.filter{ $0.owner.window==window && $0.owner.scene==scene }
        for slot in affected {
            if slot.held || !unchanged(slot) { latch(slot) }
            else { revokeRenderer(slot);slots.removeValue(forKey:slot.owner.key) }
        }
    }
}
