import Foundation

@main struct MountedBundledPairGateChecks {
    private final class ReadMarker:BundledReadPresentationCapability {}
    private final class PairMarker:MountedBundledPairProof {}
    static func fail(_ code:String)->Never {
        FileHandle.standardOutput.write(Data(("E02_MOUNTED_PAIR_GATE_FAILURE code="+code+"\n").utf8))
        preconditionFailure("bounded mounted pair value fixture")
    }
    @MainActor static func main() {
        typealias G=MountedBundledPairGate
        typealias S=BundledRootReadState
        typealias K=BundledReadKey
        let owner=UUID(),scene=UUID(),other=UUID()
        let gate=G(rootID:owner,sceneID:scene)
        let a=ReadMarker(),b=ReadMarker(),a2=ReadMarker(),b2=ReadMarker()
        let rawA=Data(repeating:3,count:32),rawB=Data(repeating:4,count:32)
        let rec=ReadingRecord(page:1)
        let mist=BundledLastAcknowledged(key:.mist,sourceIdentity:rawA,origin:.migratedLegacy,revision:2,record:rec)!
        let river=BundledLastAcknowledged(key:.river,sourceIdentity:rawB,origin:.explicitlyCreated,revision:2,record:rec)!
        let first=S.admitted(mist,readPresentation:a),second=S.admitted(river,readPresentation:b)
        let first2=S.admitted(mist,readPresentation:a2),second2=S.admitted(river,readPresentation:b2)
        func offer(_ generation:UInt64,_ proof:PairMarker?,_ x:S?=nil,_ y:S?=nil,
                   firstKey:K = .mist,secondKey:K = .river,protected:Bool=true,
                   root:UUID?=nil,sceneID:UUID?=nil,firstProof:Data?=nil,secondProof:Data?=nil)->G.Observation {
            G.Observation(rootID:root ?? owner,sceneID:sceneID ?? scene,generation:generation,
                          protectedDisplayAllowed:protected,pairProof:proof,firstKey:firstKey,first:x ?? first,
                          firstRecordProof:firstProof ?? rawA,secondKey:secondKey,second:y ?? second,secondRecordProof:secondProof ?? rawB)
        }
        let p1=PairMarker(),p2=PairMarker(),p3=PairMarker(),p4=PairMarker()
        let o1=offer(1,p1)
        guard gate.offer(o1) == .awaitingCheck,gate.display==nil,let r1=gate.beginCheck(),gate.beginCheck()==nil,
              gate.complete(r1,revalidated:o1) == .presented,gate.display?.generation==1,
              gate.display?.first.capability === a,gate.display?.second.capability === b,
              gate.display?.pairProof === p1,gate.complete(r1,revalidated:o1) == .stale
        else { fail("initial") }
        // Record bytes are typed equal, but fresh proof/capability generation
        // retires old graph before second pair check and preserves new mount.
        let o2=offer(2,p2,first2,second2)
        guard gate.offer(o2) == .awaitingCheck,gate.display==nil,let r2=gate.beginCheck(),
              gate.complete(r1,revalidated:o1) == .stale,gate.display==nil,
              gate.complete(r2,revalidated:offer(2,p2,first2,second)) == .held,gate.display==nil,
              gate.beginCheck()==nil else { fail("rollover") }
        let o3=offer(3,p3,first2,second2)
        guard gate.offer(o3) == .awaitingCheck,let r3=gate.beginCheck(),
              gate.retire(rootID:owner,sceneID:scene,generation:4,reason:.protectedUnavailable) == .retired,
              gate.display==nil,gate.beginCheck()==nil,gate.complete(r3,revalidated:o3) == .stale,
              gate.offer(offer(4,p4)) == .retired,
              gate.offer(offer(5,p3)) == .retired,gate.display==nil
        else { fail("lock") }
        let fresh=offer(6,p4,first2,second2)
        guard gate.offer(fresh) == .awaitingCheck,let r4=gate.beginCheck(),
              gate.complete(r4,revalidated:fresh) == .presented,gate.display?.generation==6,
              gate.offer(offer(100,PairMarker(),root:other)) == .ignoredForeign,
              gate.offer(offer(100,PairMarker(),sceneID:other)) == .ignoredForeign,
              gate.offer(o1) == .ignoredStale,gate.display?.generation==6,
              gate.retire(rootID:other,sceneID:scene,generation:100,reason:.held) == .ignoredForeign,
              gate.display?.generation==6,
              gate.retire(rootID:owner,sceneID:scene,generation:7,reason:.archived) == .retired,
              gate.display==nil,gate.complete(r4,revalidated:fresh) == .stale
        else { fail("reopen") }
        guard gate.offer(offer(8,PairMarker(),first,.held(.river,lastAcknowledged:river))) == .retired,
              gate.offer(offer(9,PairMarker(),protected:false)) == .retired,
              gate.offer(offer(10,PairMarker(),first,first,secondKey:.mist)) == .retired,
              gate.offer(offer(11,PairMarker(),first,.admitted(river,readPresentation:a))) == .retired,
              gate.offer(offer(12,nil)) == .retired,
              gate.offer(offer(13,PairMarker(),firstProof:Data())) == .retired,
              gate.display==nil,gate.beginCheck()==nil
        else { fail("admission") }
        let alternate=BundledLastAcknowledged(key:.river,sourceIdentity:Data(repeating:9,count:32),origin:.explicitlyCreated,revision:2,record:rec)!
        let otherOrigin=BundledLastAcknowledged(key:.river,sourceIdentity:rawB,origin:.migratedLegacy,revision:2,record:rec)!
        let otherRevision=BundledLastAcknowledged(key:.river,sourceIdentity:rawB,origin:.explicitlyCreated,revision:3,record:rec)!
        let otherRecord=BundledLastAcknowledged(key:.river,sourceIdentity:rawB,origin:.explicitlyCreated,revision:2,record:ReadingRecord(page:2))!
        var generation:UInt64=13
        for changed in [alternate,otherOrigin,otherRevision,otherRecord] {
            generation+=1
            let proof=PairMarker(),opening=offer(generation,proof)
            guard gate.offer(opening) == .awaitingCheck,let r=gate.beginCheck(),
                  gate.complete(r,revalidated:offer(generation,proof,first,.admitted(changed,readPresentation:b))) == .held,
                  gate.display==nil else { fail("identity") }
        }
        generation+=1
        let pChange=PairMarker()
        guard gate.offer(offer(generation,pChange)) == .awaitingCheck,let rr=gate.beginCheck(),
              gate.complete(rr,revalidated:offer(generation,pChange,secondProof:Data(repeating:8,count:32))) == .held
        else { fail("proof") }
        generation+=1
        let pChange2=PairMarker()
        guard gate.offer(offer(generation,pChange2)) == .awaitingCheck,let rr2=gate.beginCheck(),
              gate.complete(rr2,revalidated:offer(generation,PairMarker())) == .held
        else { fail("proof") }
        generation+=1
        let pNil=PairMarker()
        guard gate.offer(offer(generation,pNil)) == .awaitingCheck,let rn=gate.beginCheck(),
              gate.complete(rn,revalidated:nil) == .held,gate.display==nil else { fail("proof") }
        let reasons:[G.Retirement]=[.sourceChanged,.sceneInactive,.held]
        for reason in reasons {
            generation+=1
            let proof=PairMarker(),opening=offer(generation,proof)
            guard gate.offer(opening) == .awaitingCheck,let r=gate.beginCheck(),gate.complete(r,revalidated:opening) == .presented,
                  gate.retire(rootID:owner,sceneID:scene,generation:generation,reason:reason) == .retired,
                  gate.display==nil,gate.beginCheck()==nil,gate.complete(r,revalidated:opening) == .stale
            else { fail("retire") }
        }
        generation+=1
        let pVisible=PairMarker(),oVisible=offer(generation,pVisible)
        guard gate.offer(oVisible) == .awaitingCheck,let rv=gate.beginCheck(),
              gate.complete(rv,revalidated:oVisible) == .presented,
              gate.offer(offer(generation+1,PairMarker(),first,.held(.river,lastAcknowledged:river))) == .retired,
              gate.display==nil,gate.complete(rv,revalidated:oVisible) == .stale else { fail("revoked") }
        generation+=2
        let pMask=PairMarker()
        guard gate.offer(offer(generation,pMask)) == .awaitingCheck,let rm=gate.beginCheck(),
              gate.complete(rm,revalidated:offer(generation,pMask,protected:false)) == .held,
              gate.display==nil else { fail("revoked") }
        generation+=1
        let pEqual=PairMarker(),oEqual=offer(generation,pEqual)
        guard gate.offer(oEqual) == .awaitingCheck,let re=gate.beginCheck(),
              gate.complete(re,revalidated:oEqual) == .presented,
              gate.offer(oEqual) == .retired,gate.display==nil,gate.complete(re,revalidated:oEqual) == .stale
        else { fail("revoked") }
        print("E02_MOUNTED_BUNDLED_PAIR_LIFETIME_GATE_OK")
    }
}
