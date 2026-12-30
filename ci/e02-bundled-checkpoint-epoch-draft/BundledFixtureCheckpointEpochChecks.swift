import Foundation

@main struct BundledFixtureCheckpointEpochChecks {
    typealias H=BundledFixtureCheckpointEpoch
    typealias C=BundledFixtureTwoCommandChain
    typealias F=IsolatedNoReplaceFile
    typealias E=BundledFixtureEnvelope
    static let key="reader.sample.mist"
    static func fail(_ c:String) -> Never {
        FileHandle.standardOutput.write(Data(("E02_CHECKPOINT_EPOCH_FAILURE code="+c+"\n").utf8))
        preconditionFailure("bounded checkpoint epoch")
    }
    @MainActor static func seed(_ path:String) throws {
        let pages=LibraryText.harbor.pages,count=pages.count
        guard count>2 else { fail("source") }
        var r=ReadingRecord(page:0);r.toggleBookmark()
        r.visit(ReadingWindow(count:count,spread:false,anchor:0))
        r.annotate(0,ReadingAnnotation(text:"checkpoint retained note",important:true,quote:pages[0],subject:nil))
        let raw=try JSONEncoder().encode(r),chain=try C(path:path,key:key)
        try chain.seed(raw)
        guard chain.commit(.fixedPage(expected:0,target:1)) == .acknowledged,
              chain.commit(.fixedVisit(expected:1,spread:false,explicitFirstVisit:false)) == .acknowledged,
              case .admitted(let revision,_)=chain.inspect(),revision==3
        else { fail("seed") }
    }
    static func files(_ path:String) throws -> [String:F.Image] {
        let names=try FileManager.default.contentsOfDirectory(atPath:path).sorted()
        let members:[F.Member]=[.legacy,.backup,.envelope,.pending1,.ack1,.pending2,.ack2,
            .checkpointPending,.checkpointAck,.checkpointClean,.pending3,.ack3,.pending4,.ack4]
        guard Set(names).isSubset(of:Set(members.map { $0.rawValue })) else { fail("names") }
        var out:[String:F.Image]=[:]
        for member in members where names.contains(member.rawValue) {
            out[member.rawValue]=try F(path:path,member:member).readCurrent()
        }
        return out
    }
    @MainActor static func check(_ path:String,_ revision:UInt64,_ page:Int,_ seen:Set<Int>) throws {
        let epoch=try H(path:path,key:key),l=try F(path:path,member:.legacy).readCurrent(),
            b=try F(path:path,member:.backup).readCurrent()
        guard l.raw==b.raw,case .admitted(let rev,let envelope)=epoch.inspect(),rev==revision
        else { fail("admit") }
        let admitted=try E.admit(envelope,legacy:l.raw,backup:b.raw,key:key)
        guard admitted.header.revision==revision,admitted.record.page==page,admitted.record.seen==seen,
              admitted.record.bookmarks==[0],admitted.record.notes[0]?.text=="checkpoint retained note"
        else { fail("data") }
    }
    @MainActor static func main() throws {
        guard CommandLine.arguments.count==3 else { fail("args") }
        let mode=CommandLine.arguments[1],path=CommandLine.arguments[2]
        switch mode {
        case "compact":
            try seed(path)
            let before=try files(path),epoch=try H(path:path,key:key)
            guard epoch.compact() else { fail("compact") }
            let now=try files(path)
            guard Set(now.keys)==Set(["legacy.fixture","legacy.backup","migration.envelope",
                    "checkpoint.pending","checkpoint.ack","checkpoint.clean"]),
                  now["legacy.fixture"]==before["legacy.fixture"],now["legacy.backup"]==before["legacy.backup"],
                  now["migration.envelope"]==before["migration.envelope"] else { fail("prune") }
            try check(path,3,1,[0,1])
        case "advance":
            try check(path,3,1,[0,1])
            let epoch=try H(path:path,key:key),before=try files(path)
            guard epoch.commit(.fixedPage(expected:1,target:2)) == .acknowledged,
                  epoch.commit(.fixedVisit(expected:2,spread:false,explicitFirstVisit:false)) == .acknowledged
            else { fail("advance") }
            let after=try files(path)
            for q in ["legacy.fixture","legacy.backup","checkpoint.pending","checkpoint.ack","checkpoint.clean"] {
                guard after[q]==before[q] else { fail("immutable") }
            }
            guard Set(after.keys)==Set(before.keys).union(["command.3.pending","command.3.ack","command.4.pending","command.4.ack"])
            else { fail("names") }
            try check(path,5,2,[0,1,2])
        case "verify":
            try check(path,5,2,[0,1,2])
            let epoch=try H(path:path,key:key),before=try files(path)
            guard epoch.commit(.fixedPage(expected:2,target:1)) == .hold,
                  try files(path)==before,try C(path:path,key:key).inspect() == .hold
            else { fail("bound") }
            try check(path,5,2,[0,1,2])
        case "partial","beforeClean":
            try seed(path)
            let before=try files(path),epoch=try H(path:path,key:key)
            let cut:H.Cut=mode=="partial" ? .afterOnePrune : .beforeClean
            guard !epoch.compact(cut:cut),!epoch.compact(),epoch.inspect() == .hold else { fail("cut") }
            let now=try files(path)
            for n in ["legacy.fixture","legacy.backup","migration.envelope"] {
                guard now[n]==before[n] else { fail("immutable") }
            }
            guard now["checkpoint.pending"] != nil,now["checkpoint.ack"] != nil,now["checkpoint.clean"]==nil,
                  now["command.1.pending"]==nil else { fail("cut") }
            if mode=="partial" {
                for q in ["command.1.ack","command.2.pending","command.2.ack"] {
                    guard now[q]==before[q] else { fail("cut") }
                }
            } else {
                guard now["command.1.ack"]==nil,now["command.2.pending"]==nil,now["command.2.ack"]==nil
                else { fail("cut") }
            }
        case "advanceHold":
            try check(path,3,1,[0,1])
            let epoch=try H(path:path,key:key),before=try files(path)
            guard epoch.commit(.fixedPage(expected:1,target:2),omitAckForFixture:true) == .uncertain,
                  epoch.inspect() == .hold else { fail("withhold") }
            let now=try files(path)
            for n in ["legacy.fixture","legacy.backup","checkpoint.pending","checkpoint.ack","checkpoint.clean"] {
                guard now[n]==before[n] else { fail("immutable") }
            }
            guard now["command.3.pending"] != nil,now["command.3.ack"]==nil,
                  let env=now["migration.envelope"]?.raw,
                  let l=now["legacy.fixture"]?.raw,let b=now["legacy.backup"]?.raw,
                  try E.admit(env,legacy:l,backup:b,key:key).header.revision==4
            else { fail("withhold") }
        case "holdPartial","holdClean","holdThird":
            let epoch=try H(path:path,key:key),before=try files(path)
            guard epoch.inspect() == .hold,epoch.commit(.fixedPage(expected:1,target:2)) == .hold,
                  !epoch.compact(),try files(path)==before else { fail("hold") }
            if mode=="holdPartial" {
                guard before["checkpoint.clean"]==nil,before["command.1.pending"]==nil,
                      before["command.1.ack"] != nil else { fail("hold") }
            } else if mode=="holdClean" {
                guard before["checkpoint.clean"]==nil,
                      before["command.1.pending"]==nil,before["command.1.ack"]==nil,
                      before["command.2.pending"]==nil,before["command.2.ack"]==nil
                else { fail("hold") }
            } else {
                guard before["checkpoint.clean"] != nil,before["command.3.pending"] != nil,
                      before["command.3.ack"]==nil else { fail("hold") }
            }
        default: fail("args")
        }
        print("E02_CHECKPOINT_EPOCH_OK MODE="+mode+" PID="+String(ProcessInfo.processInfo.processIdentifier))
    }
}
