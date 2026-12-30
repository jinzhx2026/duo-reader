import Foundation

// Dormant mounted PAIR value/lifetime gate. No actual root subscription,
// authority issuer, file/storage, imported graph, SwiftUI or protection.
// The real root must produce each observation from an atomic current
// dual-source proof and independently revalidate after every async return.
protocol MountedBundledPairProof:AnyObject {}

@MainActor final class MountedBundledPairGate {
    enum Retirement { case sourceChanged, held, protectedUnavailable, archived, sceneInactive }
    enum Admission:Equatable { case awaitingCheck, retired, ignoredForeign, ignoredStale }
    enum Completion:Equatable { case presented, held, stale }
    struct Observation {
        let rootID:UUID
        let sceneID:UUID
        let generation:UInt64
        let protectedDisplayAllowed:Bool
        let pairProof:(any MountedBundledPairProof)?
        let firstKey:BundledReadKey
        let first:BundledRootReadState
        // Exact retained backend proof identity from actual owner, not a
        // digest computed or certified by this display helper.
        let firstRecordProof:Data
        let secondKey:BundledReadKey
        let second:BundledRootReadState
        let secondRecordProof:Data
    }
    struct Display {
        let generation:UInt64
        let first:BundledAtlasReadCandidate
        let second:BundledAtlasReadCandidate
        let pairProof:any MountedBundledPairProof
    }
    // Scheduling marker only; not a root-issued capability, and deliberately
    // holds no source, annotation, record or real proof object.
    final class Request {
        fileprivate let generation:UInt64
        fileprivate init(generation:UInt64) { self.generation=generation }
    }
    private struct Candidate {
        let display:Display
        let firstProof:Data
        let secondProof:Data
    }
    private let rootID:UUID
    private let sceneID:UUID
    private var highWater:UInt64=0
    private var pending:Candidate?
    private var inFlight:Request?
    private weak var lastPairProof:(any MountedBundledPairProof)?
    private(set) var display:Display?

    init(rootID:UUID,sceneID:UUID) {
        self.rootID=rootID;self.sceneID=sceneID
    }

    // Receive synchronously from actual root. Every new observation retires
    // old display/pending references before any new proof may be considered.
    // Equal-generation reuse is held, not treated as a fresh mount.
    func offer(_ observation:Observation)->Admission {
        guard belongs(observation.rootID,observation.sceneID) else { return .ignoredForeign }
        guard observation.generation>=highWater,observation.generation>0 else { return .ignoredStale }
        if observation.generation==highWater {
            clear();return .retired
        }
        highWater=observation.generation
        clear()
        guard let selected=candidate(observation),
              lastPairProof !== selected.display.pairProof else { return .retired }
        lastPairProof=selected.display.pairProof
        pending=selected
        return .awaitingCheck
    }

    // Actual owner must deliver source/HOLD/protection/archive/scene event
    // synchronously, clear its own graph/trail/draft/sheets/caches and cancel
    // tasks. This method only drops this gate's copies.
    func retire(rootID:UUID,sceneID:UUID,generation:UInt64,reason:Retirement)->Admission {
        guard belongs(rootID,sceneID) else { return .ignoredForeign }
        guard generation>=highWater,generation>0 else { return .ignoredStale }
        highWater=generation
        clear()
        return .retired
    }

    func beginCheck()->Request? {
        guard let pending,pending.display.generation==highWater,inFlight==nil else { return nil }
        let request=Request(generation:highWater)
        inFlight=request
        return request
    }

    // Caller must return a fresh atomic root validation of BOTH members.
    // Old requests cannot affect a newer pending/display state; nil/current
    // mismatch for the exact active request is HOLD (never partial results).
    func complete(_ request:Request, revalidated observation:Observation?)->Completion {
        guard request.generation==highWater,inFlight === request,
              let expected=pending else { return .stale }
        guard let observation,belongs(observation.rootID,observation.sceneID),
              observation.generation==highWater,
              let actual=candidate(observation),same(expected,actual)
        else { clear();return .held }
        display=actual.display
        pending=nil;inFlight=nil
        return .presented
    }

    private func clear() { display=nil;pending=nil;inFlight=nil }
    private func belongs(_ root:UUID,_ scene:UUID)->Bool { root==rootID && scene==sceneID }
    private func candidate(_ observation:Observation)->Candidate? {
        guard observation.protectedDisplayAllowed,
              let proof=observation.pairProof,
              observation.firstRecordProof.count==32,observation.secondRecordProof.count==32,
              let pair=BundledRootReadState.atlasPair(first:observation.first,firstKey:observation.firstKey,
                   second:observation.second,secondKey:observation.secondKey,protectedDisplayAllowed:true)
        else { return nil }
        return Candidate(display:Display(generation:observation.generation,first:pair.0,second:pair.1,pairProof:proof),
                         firstProof:observation.firstRecordProof,secondProof:observation.secondRecordProof)
    }
    private func same(_ a:Candidate,_ b:Candidate)->Bool {
        a.display.generation==b.display.generation &&
        a.display.pairProof === b.display.pairProof &&
        a.firstProof==b.firstProof && a.secondProof==b.secondProof &&
        member(a.display.first,b.display.first) && member(a.display.second,b.display.second)
    }
    private func member(_ a:BundledAtlasReadCandidate,_ b:BundledAtlasReadCandidate)->Bool {
        // Exact capability instance + authoritative proof identity are
        // decisive; stock typed equality is only corroboration, not raw
        // byte/source authority. No equality-based mount refresh.
        a.capability === b.capability &&
        a.display.key==b.display.key && a.display.sourceIdentity==b.display.sourceIdentity &&
        a.display.origin==b.display.origin && a.display.revision==b.display.revision &&
        a.display.record==b.display.record
    }
}
