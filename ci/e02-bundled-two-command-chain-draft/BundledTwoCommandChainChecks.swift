import Foundation
import Glibc

@main struct BundledTwoCommandChainChecks {
    typealias C = BundledFixtureTwoCommandChain
    typealias E = BundledFixtureEnvelope
    typealias F = IsolatedNoReplaceFile
    typealias D = BundledRootCommandDispatcher
    static func fail(_ code:String) -> Never {
        FileHandle.standardOutput.write(Data(("E02_TWO_CHAIN_FAILURE code="+code+"\n").utf8))
        preconditionFailure("bounded two command chain")
    }
    static func stamp(_ path:String,_ names:[String]) -> String {
        names.map { name in
            var s=stat()
            guard lstat(path+"/"+name,&s)==0, s.st_uid==geteuid(),
                  (s.st_mode & mode_t(S_IFMT))==mode_t(S_IFREG),
                  (s.st_mode & mode_t(0o7777))==mode_t(0o600), s.st_nlink==1 else { fail("identity") }
            return "\(UInt64(s.st_dev)):\(UInt64(s.st_ino))"
        }.joined(separator:",")
    }
    @MainActor static func main() throws {
        let args=CommandLine.arguments
        guard args.count==4 || args.count==6 else { fail("args") }
        let role=args[1], mode=args[2], path=args[3], key="reader.sample.mist"
        guard ["visit","note","withheld"].contains(mode) else { fail("mode") }
        let pid=ProcessInfo.processInfo.processIdentifier
        let chain=try C(path:path,key:key)
        let files=try [F.Member.legacy,.backup,.envelope,.pending1,.ack1,.pending2,.ack2].map { try F(path:path,member:$0) }
        let names=["legacy.fixture","legacy.backup","migration.envelope","command.1.pending","command.1.ack","command.2.pending","command.2.ack"]
        let prefix = #" { "bookmarks":[2,0], "annotations":{"0":{"text":"旧文字","important":true,"quote":"信封上是她自己的字。","capturedRevision":"旧"}},"pa\u0067e" : "#
        let suffix = #" , "flowPosition":"AQI=", "flowPoints":24, "continuous":false "#
        let raw=Data((prefix+"0"+suffix+"} ").utf8)
        let first=Data((prefix+"1"+suffix+"} ").utf8)
        let visited=Data((prefix+"1"+suffix+#","visited":[0,1]"#+"} ").utf8)
        let edited=Data(String(decoding:first,as:UTF8.self)
            .replacingOccurrences(of:#""text":"旧文字""#,with:#""text":"新文字""#)
            .replacingOccurrences(of:#""important":true"#,with:#""important":false"#).utf8)
        let last=mode=="note" ? edited : visited
        let source=try E.Source.canonical(key), baseHash=try E.digest(raw)
        func envelope(_ revision:UInt64,_ body:Data) -> Data {
            E.wire(.init(version:1,revision:revision,key:Data(key.utf8),sourceHash:source.identity,baselineHash:baseHash,current:body))
        }
        let e0=envelope(1,raw), e1=envelope(2,first), e2=envelope(3,last)
        // Independent known fixture wire expectations, not invoking chain internals.
        let pMagic=Data("DUO-FIXTURE-CHAIN-P1\0".utf8), aMagic=Data("DUO-FIXTURE-CHAIN-A1\0".utf8)
        let p1=pMagic+Data([1])+(try E.digest(e0))+Data(repeating:0,count:32)+e1
        let a1=aMagic+Data([1])+(try E.digest(p1))+(try E.digest(e1))
        let p2=pMagic+Data([2])+(try E.digest(e1))+(try E.digest(a1))+e2
        let a2=aMagic+Data([2])+(try E.digest(p2))+(try E.digest(e2))
        func images(_ count:Int) throws -> [F.Image] { try files.prefix(count).map { try $0.readCurrent() } }
        func checkRaw(_ current:[F.Image],_ expected:[Data]) {
            guard current.map(\.raw)==expected else { fail("raw") }
        }
        func checkMissing(_ index:Int) throws {
            guard case .absent=try files[index].presence() else { fail("unexpectedReceipt") }
        }
        func paired(_ count:Int) {
            guard args.count==6, let earlier=Int32(args[4]), earlier>0, earlier != pid,
                  args[5]==stamp(path,Array(names.prefix(count))) else { fail("pairedIdentity") }
        }
        if role=="first" {
            guard args.count==4 else { fail("firstArgs") }
            try chain.seed(raw)
            let initial=try images(3)
            checkRaw(initial,[raw,raw,e0])
            guard chain.inspect() == .admitted(revision:1,envelope:e0),
                  chain.commit(.fixedPage(expected:0,target:0)) == .unchanged,
                  chain.commit(.fixedPage(expected:1,target:2)) == .rejected,
                  try images(3)==initial else { fail("firstNoop") }
            try checkMissing(3); try checkMissing(4); try checkMissing(5); try checkMissing(6)
            let priorStamp=stamp(path,Array(names.prefix(3)))
            guard chain.commit(.fixedPage(expected:0,target:1)) == .acknowledged,
                  chain.inspect() == .admitted(revision:2,envelope:e1) else { fail("firstCommit") }
            let after=try images(5)
            checkRaw(after,[raw,raw,e1,p1,a1])
            guard after[0]==initial[0],after[1]==initial[1],
                  stamp(path,Array(names.prefix(3))) != priorStamp else { fail("firstIdentity") }
            try checkMissing(5); try checkMissing(6)
            print("E02_TWO_CHAIN_FIRST_OK mode=\(mode) pid=\(pid) identity=\(stamp(path,Array(names.prefix(5))))")
        } else if role=="second" {
            paired(5)
            let prior=try images(5), priorEnvelopeStamp=stamp(path,["migration.envelope"])
            checkRaw(prior,[raw,raw,e1,p1,a1])
            guard chain.inspect() == .admitted(revision:2,envelope:e1),
                  chain.commit(.fixedPage(expected:1,target:1)) == .unchanged,
                  chain.commit(.fixedPage(expected:0,target:2)) == .rejected,
                  chain.commit(.unsupported(.readerNoteOwner)) == .unsupported,
                  try images(5)==prior else { fail("secondNoop") }
            try checkMissing(5); try checkMissing(6)
            let next:D.Intent
            if mode=="note" {
                let edition=D.A.Edition(key:key,editionID:UUID(),title:"雾港来信",author:"林晚舟",text:.harbor,isOwned:false,isPreparedImport:false)
                let record=try StrictReadingRecordJSON.readingRecord(from:first)
                let views=[D.A.Mounted(key:key,title:edition.title,text:edition.text,record:record,isImported:false)]
                let owner=UUID(), reservation=D.R(libraryOwnerID:owner)
                let presentation=reservation.designatePresentation()!, note=record.notes[0]!
                guard case .success(let admitted)=D.A.admit(editions:[edition],mounted:views,requestedKey:key,
                    requestedTarget:0,displayedNote:note,currentData:first,libraryOwnerID:owner,presentation:presentation),
                    case .success(let opening)=reservation.begin(presentation,context:admitted.context,openingData:first)
                else { fail("actualNoteOpening") }
                next = .libraryExistingNote(.init(reservation:reservation,ticket:opening.ticket,presentation:presentation,
                    ownerID:owner,editions:[edition],mounted:views,target:0,displayed:note,action:.save(text:"新文字",important:false)))
            } else {
                next = .fixedVisit(expected:1,spread:true,explicitFirstVisit:true)
            }
            let withheld=mode=="withheld"
            guard chain.commit(next,omitAckForFixture:withheld) == (withheld ? .uncertain : .acknowledged),
                  chain.inspect() == (withheld ? .hold : .admitted(revision:3,envelope:e2))
            else { fail("secondCommit") }
            let count=withheld ? 6 : 7
            let after=try images(count)
            checkRaw(after,[raw,raw,e2,p1,a1,p2]+(withheld ? [] : [a2]))
            guard after[0]==prior[0],after[1]==prior[1],after[3]==prior[3],after[4]==prior[4],
                  after[2] != prior[2], stamp(path,["migration.envelope"]) != priorEnvelopeStamp else { fail("immutableHistory") }
            if withheld { try checkMissing(6) }
            guard chain.commit(.fixedPage(expected:1,target:2)) == .hold, try images(count)==after
            else { fail("repeat") }
            print("E02_TWO_CHAIN_SECOND_OK mode=\(mode) pid=\(pid) identity=\(stamp(path,Array(names.prefix(count))))")
        } else {
            guard role=="reader" else { fail("role") }
            let withheld=mode=="withheld", count=withheld ? 6 : 7
            paired(count)
            let actual=try images(count)
            checkRaw(actual,[raw,raw,e2,p1,a1,p2]+(withheld ? [] : [a2]))
            let admitted=try E.admit(actual[2].raw,legacy:actual[0].raw,backup:actual[1].raw,key:key)
            guard admitted.header.revision==3, admitted.header.current==last, admitted.record.page==1,
                  admitted.record.bookmarks==[0,2], admitted.record.notes[0]?.quote=="信封上是她自己的字。",
                  admitted.record.notes[0]?.capturedRevision=="旧" else { fail("readerSemantics") }
            if mode=="note" {
                guard admitted.record.notes[0]?.text=="新文字",admitted.record.notes[0]?.important==false,admitted.record.seen.isEmpty else { fail("note") }
            } else {
                guard admitted.record.notes[0]?.text=="旧文字",admitted.record.notes[0]?.important==true,admitted.record.seen==[0,1] else { fail("visit") }
            }
            guard chain.inspect() == (withheld ? .hold : .admitted(revision:3,envelope:e2)),
                  try images(count)==actual,args[5]==stamp(path,Array(names.prefix(count))) else { fail("readerNoWrite") }
            if withheld { try checkMissing(6) }
            print("E02_TWO_CHAIN_READER_OK mode=\(mode) pid=\(pid) state=\(withheld ? "HOLD" : "SETTLED")")
        }
    }
}
