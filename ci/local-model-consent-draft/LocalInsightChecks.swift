import Foundation

// Pure Foundation request/consent tests. No FoundationModels, no assets,
// no actual book or private user data, no model or network/API call.
@main
enum LocalInsightChecks {
    static func main() {
        let suite = "local-insight-test-" + UUID().uuidString
        let defaults = UserDefaults(suiteName: suite)!
        defer { defaults.removePersistentDomain(forName: suite) }
        defaults.set(true, forKey: "desk.localInsights")
        precondition(LocalInsightConsent.current(in: defaults) == nil, "legacy implicit-on is not consent")
        defaults.set(LocalInsightConsent.value(for: true), forKey: LocalInsightConsent.key)
        let consent = LocalInsightConsent.current(in: defaults)!
        func make(_ quote:String = "甲文完整原句。", second:String = "乙文完整原句。",
                  firstKey:String = "owned.first", secondKey:String = "owned.second", secondIndex:Int = 8) -> LocalInsightPair {
            LocalInsightPair(topic: "原文", first: .init(key:firstKey, paragraph:1,title:"甲",quote:quote),
                          second: .init(key:secondKey,paragraph:secondIndex,title:"乙",quote:second))
        }
        let pair=make()
        func ctx(_ token:UUID?, _ p:LocalInsightPair,
                 available:Bool=true, active:Bool=true, cancelled:Bool=false) -> LocalInsightRequestState.Context {
            .init(consent:token,pair:p,available:available,active:active,cancelled:cancelled)
        }
        var state=LocalInsightRequestState()
        precondition(state.pending == nil && state.visible(in:ctx(consent,pair)) == nil)
        state.begin(ctx(nil,pair));precondition(state.pending == nil)
        state.begin(ctx(consent,pair,available:false));precondition(state.pending == nil)
        state.begin(ctx(consent,pair,active:false));precondition(state.pending == nil)
        state.begin(ctx(consent,pair,cancelled:true));precondition(state.pending == nil)
        state.begin(ctx(consent,pair));let old=state.pending!
        precondition(state.permits(old,in:ctx(consent,pair)))
        defaults.set(LocalInsightConsent.value(for:false),forKey:LocalInsightConsent.key)
        precondition(LocalInsightConsent.current(in:defaults)==nil)
        precondition(!state.permits(old,in:ctx(nil,pair)))
        defaults.set(LocalInsightConsent.value(for:true),forKey:LocalInsightConsent.key)
        let fresh=LocalInsightConsent.current(in:defaults)!
        precondition(fresh != consent)
        precondition(!state.permits(old,in:ctx(fresh,pair)),"off/on cannot resurrect old ticket even if notification coalesced")
        state.begin(ctx(fresh,pair));let newer=state.pending!
        state.complete(old,in:ctx(fresh,pair), evidence:true,text:"old result")
        state.abandon(old)
        precondition(state.pending==newer && state.visible(in:ctx(fresh,pair))==nil,"old completion must not clear newer request")
        let changed=make("甲文等长变句。")
        precondition(!state.permits(newer,in:ctx(fresh,changed)),"same address changed source")
        state.complete(newer,in:ctx(fresh,changed),evidence:true,text:"wrong source")
        precondition(state.pending==nil && state.visible(in:ctx(fresh,changed))==nil)
        state.begin(ctx(fresh,pair));let evidence=state.pending!
        state.complete(evidence,in:ctx(fresh,pair),evidence:false,text:"invalid evidence")
        precondition(state.pending==nil && state.visible(in:ctx(fresh,pair))==nil)
        state.begin(ctx(fresh,pair));let cancelled=state.pending!
        state.complete(cancelled,in:ctx(fresh,pair,cancelled:true),evidence:true,text:"cancelled")
        precondition(state.pending==nil)
        state.begin(ctx(fresh,pair));let inactive=state.pending!
        state.complete(inactive,in:ctx(fresh,pair,active:false),evidence:true,text:"background")
        precondition(state.visible(in:ctx(fresh,pair))==nil)
        state.begin(ctx(fresh,pair));let unavailable=state.pending!
        state.complete(unavailable,in:ctx(fresh,pair,available:false),evidence:true,text:"unavailable")
        precondition(state.pending==nil && state.visible(in:ctx(fresh,pair))==nil)
        state.begin(ctx(fresh,pair));let pending=state.pending!;state.abandon(pending)
        precondition(state.pending==nil,"early unavailable return must clear busy")
        state.begin(ctx(fresh,pair));let accepted=state.pending!
        state.complete(accepted,in:ctx(fresh,pair),evidence:true,text:"deterministic fake response")
        precondition(state.visible(in:ctx(fresh,pair))=="deterministic fake response")
        precondition(state.visible(in:ctx(nil,pair))==nil && state.visible(in:ctx(fresh,pair,active:false))==nil)
        state.invalidate();precondition(state.visible(in:ctx(fresh,pair))==nil)
        let one=LocalInsightEvidenceStamp(catalogRevision:4,rows:[.init(revision:"import-1:digest",catalog:Data("row".utf8),record:Data("record A".utf8))],valid:true)
        let two=LocalInsightEvidenceStamp(catalogRevision:4,rows:[.init(revision:"import-2:digest",catalog:Data("row".utf8),record:Data("record A".utf8))],valid:true)
        let three=LocalInsightEvidenceStamp(catalogRevision:5,rows:[.init(revision:"import-1:digest",catalog:Data("row".utf8),record:Data("record B".utf8))],valid:true)
        func stamped(_ stamp:LocalInsightEvidenceStamp)->LocalInsightPair {
            .init(topic:"原文",first:pair.first,second:pair.second,evidence:stamp)
        }
        let before=stamped(one), revised=stamped(two), recordChanged=stamped(three)
        state.begin(ctx(fresh,before));let presented=state.pending!
        state.complete(presented,in:ctx(fresh,before),evidence:true,text:"old answer")
        precondition(state.visible(in:ctx(fresh,before)) != nil)
        precondition(state.visible(in:ctx(fresh,revised)) == nil,"same quotation revised source hides answer")
        precondition(state.visible(in:ctx(fresh,recordChanged)) == nil,"observed catalog/record change hides answer")
        state.begin(ctx(fresh,before));let pendingRevision=state.pending!
        state.complete(pendingRevision,in:ctx(fresh,revised),evidence:true,text:"late revised")
        precondition(state.visible(in:ctx(fresh,revised)) == nil)
        state.begin(ctx(fresh,stamped(.unavailable)));precondition(state.pending == nil)
        let same=make(firstKey:"owned.first",secondKey:"owned.first",secondIndex:1)
        precondition(!same.eligible)
        let canonA=make("甲é乙"),canonB=make("甲e\u{301}乙")
        precondition(canonA != canonB,"byte-exact identity, not canonical-equivalent text")
        precondition(!LocalInsightPair.containsExact("甲é乙","甲e\u{301}乙"))
        let long=make(String(repeating:"甲",count:420)+"后段证据")
        precondition(long.firstPrompt.count==420)
        precondition(long.formatted(first:"后段证据",second:"乙文完整原句",insight:"not sent")==nil)
        precondition(long.formatted(first:"甲甲甲",second:"乙文完整原句",insight:"sent") != nil)
        precondition(canonA.formatted(first:"甲e\u{301}乙",second:"乙文完整原句",insight:"canonical mismatch")==nil)
        precondition(pair.formatted(first:"甲文",second:"乙文完整原句",insight:"short")==nil)
        print("LOCAL_INSIGHT_REQUEST_CHECKS_OK")
    }
}
