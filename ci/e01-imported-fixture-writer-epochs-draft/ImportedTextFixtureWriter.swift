import Foundation
import CoreFoundation

// Isolated test-only authority. Never use the production defaults domain.
// Same-process settlement only; no actual CollectionStore owner or durability.
@MainActor final class ImportedTextFixtureWriter {
    typealias P=ImportedTextPositionIntent
    typealias N=ImportedTextNoteIntent
    enum Outcome:Equatable { case rejected, noChange, readbackACK, hold }
    struct Action { fileprivate let issuer:UUID; fileprivate let id:UUID }
    private enum Prepared {
        case position(P.Pending)
        case note(N.Pending,target:Int)
    }
    private let issuer=UUID(),owner=UUID()
    private var membership=UUID(),positionEpoch:UInt64=1,noteEpoch=[Int:UInt64]()
    private var actions=[UUID:Prepared]()
    private var busy=false,held=false,live=true
    private let domain:String,defaults:UserDefaults,key:String,digest:Data,revision:String,count:Int
    private let paragraphs:[Int:String]
    private let sidecar:String
    private(set) var primarySets=0,sidecarSets=0
    private struct Pair:Equatable { let raw:Data; let side:Int }
    init?(suite:String,key:String,digest:Data,revision:String,count:Int,paragraphs:[Int:String]) {
        let prefix="duo.e01.fixture."
        guard suite.hasPrefix(prefix),UUID(uuidString:String(suite.dropFirst(prefix.count))) != nil,
              let defaults=UserDefaults(suiteName:suite) else { return nil }
        self.domain=suite;self.defaults=defaults;self.key=key;self.digest=digest
        self.revision=revision;self.count=count;self.paragraphs=paragraphs
        self.sidecar=key+".paragraph"
        guard pair() != nil else { return nil }
    }
    private func pair()->Pair? {
        guard let d=defaults.persistentDomain(forName:domain),let raw=d[key] as? Data,
              let number=d[sidecar] as? NSNumber,
              CFGetTypeID(number) != CFBooleanGetTypeID(),
              ["s","i","l","q","S","I","L","Q"].contains(String(cString:number.objCType)),
              let side=Int(number.stringValue),(0..<count).contains(side),
              let rec=try? StrictReadingRecordJSON.readingRecord(from:raw),
              rec.paragraphCount==count,rec.page==side else { return nil }
        return Pair(raw:raw,side:side)
    }
    private func pCurrent()->P.Current {
        P.Current(ownerID:owner,membershipEpoch:membership,positionEpoch:positionEpoch,key:key,
                  sourceIdentity:digest,sourceRevision:revision,paragraphCount:count,
                  kind:.textParagraphs,live:live)
    }
    private func nCurrent(_ target:Int)->N.Current? {
        guard let paragraph=paragraphs[target] else { return nil }
        return N.Current(ownerID:owner,membershipEpoch:membership,editorGeneration:noteEpoch[target] ?? 1,
                  key:key,sourceIdentity:digest,sourceRevision:revision,paragraphCount:count,target:target,
                  sourceParagraph:paragraph,kind:.textParagraphs,live:live)
    }
    private func withFence<T>(_ blocked:T,_ body:()->T)->T {
        guard !busy else { return blocked }
        busy=true;defer{busy=false}
        return body()
    }
    private func hold()->Outcome {
        held=true;actions.removeAll();return .hold
    }
    private func issue(_ prepared:Prepared)->Action {
        let id=UUID();actions[id]=prepared;return Action(issuer:issuer,id:id)
    }
    func issuePosition(_ target:Int)->Action? {
        withFence(nil as Action?) {
            guard live,!held else { return nil }
            guard let current=pair() else { _=hold();return nil }
            guard case .success(let p)=P.prepare(pCurrent(),admittedData:current.raw,target:target) else { return nil }
            return issue(.position(p))
        }
    }
    func issueNote(_ target:Int)->Action? {
        withFence(nil as Action?) {
            guard live,!held else { return nil }
            guard let pair=pair() else { _=hold();return nil }
            guard let current=nCurrent(target),
                  case .success(let p)=N.prepare(current,admittedData:pair.raw) else { return nil }
            return issue(.note(p,target:target))
        }
    }
    // One synchronous entry, one exact action consumed, latest paired source
    // loaded only inside this private fence. No generic raw replacement API.
    func settlePosition(_ action:Action)->Outcome {
        settle(action,command:nil)
    }
    func settleNote(_ action:Action,command:N.Command)->Outcome {
        settle(action,command:command)
    }
    private func settle(_ action:Action,command:N.Command?)->Outcome {
        withFence(.rejected) {
            guard live,!held,action.issuer==issuer,
                  let saved=actions.removeValue(forKey:action.id) else { return .rejected }
            guard let before=pair() else { return hold() }
            let after:Data,nextSide:Int,targetNote:Int?
            switch (saved,command) {
            case (.position(let pending),nil):
                switch P.propose(pending,live:pCurrent(),latestData:before.raw) {
                case .failure: return .rejected
                case .success(.noChange(let raw)): guard raw==before.raw,pair()==before else { return hold() };return .noChange
                case .success(.changed(let raw,let replacement,let page)):
                    guard raw==before.raw,positionEpoch<UInt64.max else { return hold() }
                    after=replacement;nextSide=page;targetNote=nil
                }
            case (.note(let pending,let target),.some(let cmd)):
                guard let current=nCurrent(target) else { return .rejected }
                switch N.propose(pending,live:current,latestData:before.raw,command:cmd) {
                case .failure:return .rejected
                case .success(.noChange(let raw)):guard raw==before.raw,pair()==before else { return hold() };return .noChange
                case .success(.changed(let raw,let replacement,let resultTarget)):
                    guard raw==before.raw,target==resultTarget,(noteEpoch[target] ?? 1)<UInt64.max else { return hold() }
                    after=replacement;nextSide=before.side;targetNote=target
                }
            default:return .rejected
            }
            guard pair()==before else { return hold() }
            defaults.set(after,forKey:key);primarySets+=1
            // Primary/sidecar temporarily may disagree, so inspect exact
            // persistent domain independently before the optional side write.
            guard let middle=defaults.persistentDomain(forName:domain),middle[key] as? Data==after,
                  let observed=middle[sidecar] as? NSNumber,
                  CFGetTypeID(observed) != CFBooleanGetTypeID(),
                  ["s","i","l","q","S","I","L","Q"].contains(String(cString:observed.objCType)),
                  Int(observed.stringValue)==before.side else { return hold() }
            if nextSide != before.side {
                guard targetNote==nil else { return hold() }
                defaults.set(nextSide,forKey:sidecar);sidecarSets+=1
            }
            guard pair()==Pair(raw:after,side:nextSide) else { return hold() }
            if let targetNote { noteEpoch[targetNote]=(noteEpoch[targetNote] ?? 1)+1 }
            else { positionEpoch+=1 }
            return .readbackACK
        }
    }
    // Synthetic lifecycle only. An actual CollectionStore must enter the
    // same fence before manifest edit and hold it until publication.
    func retire()->Bool {
        withFence(false) { live=false;actions.removeAll();membership=UUID();return true }
    }
    func reopenFixture()->Bool {
        withFence(false) {
            guard !held,!live,pair() != nil else{return false}
            live=true;membership=UUID();positionEpoch=1;noteEpoch.removeAll();return true
        }
    }
    // Explicit test of the synchronous guard, not a Foundation notification.
    func fixtureNestedEntryIsRejected()->Bool {
        withFence(false) { issuePosition(0)==nil && !retire() }
    }
}
