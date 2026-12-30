import Foundation

@main struct FixedPrintedQuotePresentationChecks {
    typealias P=FixedPrintedQuotePlan
    typealias R=FixedPrintedQuotePresentation
    private final class RenderMarker:FixedPrintedRendererProof {}
    private final class HitMarker:ExactPrintedHitProof {}
    private final class BothMarker:FixedPrintedRendererProof,ExactPrintedHitProof {}
    static func fail(_ code:String)->Never {
        FileHandle.standardOutput.write(Data(("E02_FIXED_PRINTED_PRESENTATION_FAILURE code="+code+"\n").utf8))
        preconditionFailure("bounded printed source presentation fixture")
    }
    static func main() {
        let owner=UUID(),scene=UUID(),foreign=UUID(),render=RenderMarker(),otherRender=RenderMarker(),hitProof=HitMarker()
        let source=LibraryText.harbor.pages[0],quote="收信的地址却是一座早已停用的灯塔。",digest=Data(repeating:1,count:32)
        func context(ownerID:UUID?=nil,sceneID:UUID?=nil,generation:UInt64=1,key:BundledReadKey = .mist,
                     page:Int=0,sourceID:Data?=nil,original:String?=nil,proof:(any FixedPrintedRendererProof)?=nil)->R.Context {
            R.Context(ownerID:ownerID ?? owner,sceneID:sceneID ?? scene,generation:generation,key:key,page:page,
                      sourceIdentity:sourceID ?? digest,canonicalPage:original ?? source,rendererProof:proof ?? render)
        }
        let req=R.Request(context:context(),literal:quote)
        let exactBlock=source.components(separatedBy:"\n\n")[2]
        func current(_ c:R.Context?=nil,renderer:R.Renderer = .fixedPrinted,visibility:R.Visibility = .visibleSettled,
                     compact:Bool=false,block:Int=1,text:String?=nil)->R.Current {
            R.Current(context:c ?? context(),renderer:renderer,visibility:visibility,compact:compact,
                      blockIndex:block,renderedBlock:text ?? exactBlock)
        }
        guard case .success(let staticCandidate)=R.staticRange(req,current:current()),
              staticCandidate.plan.blockIndex==1,staticCandidate.plan.literal.utf8.elementsEqual(quote.utf8),
              Array(source.utf8)[staticCandidate.plan.original.lower..<staticCandidate.plan.original.upper].elementsEqual(quote.utf8),
              Array(exactBlock.utf8)[staticCandidate.plan.withinBlock.lower..<staticCandidate.plan.withinBlock.upper].elementsEqual(quote.utf8),
              case .success(let compact)=R.staticRange(req,current:current(compact:true)),
              compact.plan==staticCandidate.plan,
              case .failure(.explicitHitUnavailable)=R.explicitSelection(req,current:current(),hit:nil)
        else { fail("static") }
        let plan=staticCandidate.plan
        func hit(_ c:R.Context?=nil,proof:(any ExactPrintedHitProof)?=nil,block:Int=1,
                 original:P.Span?=nil,within:P.Span?=nil,literal:String?=nil)->R.Hit {
            R.Hit(context:c ?? context(),hitProof:proof ?? hitProof,blockIndex:block,
                  original:original ?? plan.original,withinBlock:within ?? plan.withinBlock,exactLiteral:literal ?? quote)
        }
        guard case .success(let selected)=R.explicitSelection(req,current:current(),hit:hit()),
              selected.plan==plan else { fail("hit") }
        let badHits=[hit(context(generation:2)),hit(context(ownerID:foreign)),hit(context(proof:otherRender)),
                     hit(block:0),hit(original:P.Span(lower:0,upper:quote.utf8.count)),
                     hit(within:P.Span(lower:0,upper:exactBlock.utf8.count)),hit(literal:exactBlock)]
        for event in badHits {
            guard case .failure(.explicitHitUnavailable)=R.explicitSelection(req,current:current(),hit:event) else { fail("hit") }
        }
        let both=BothMarker(),bothContext=context(proof:both),bothRequest=R.Request(context:bothContext,literal:quote)
        guard case .success=R.staticRange(bothRequest,current:current(bothContext)),
              case .failure(.explicitHitUnavailable)=R.explicitSelection(bothRequest,current:current(bothContext),hit:hit(bothContext,proof:both))
        else { fail("hit") }
        let stale=[context(ownerID:foreign),context(sceneID:foreign),context(generation:2),context(key:.river),
                   context(page:1),context(sourceID:Data(repeating:9,count:32)),context(original:source+"补"),context(proof:otherRender)]
        for c in stale {
            guard case .failure(.staleOwnerOrSource)=R.staticRange(req,current:current(c)) else { fail("owner") }
        }
        let falseCanonical=context(original:source+"补")
        guard case .failure(.staleOwnerOrSource)=R.staticRange(.init(context:falseCanonical,literal:quote),current:current(falseCanonical)),
              case .failure(.canvasUnsupported)=R.staticRange(req,current:current(renderer:.flowCanvas)),
              case .failure(.rendererUnavailable)=R.staticRange(req,current:current(visibility:.preview)),
              case .failure(.rendererUnavailable)=R.staticRange(req,current:current(visibility:.hidden)),
              case .failure(.rendererUnavailable)=R.staticRange(req,current:current(visibility:.transitioning)),
              case .failure(.blockMismatch)=R.staticRange(req,current:current(block:0)),
              case .failure(.blockMismatch)=R.staticRange(req,current:current(text:source.components(separatedBy:"\n\n")[1]))
        else { fail("owner") }
        guard case .failure(.literalUnavailable)=R.staticRange(.init(context:context(),literal:"灯塔"),current:current()),
              case .failure(.bodyRangeUnavailable)=R.staticRange(.init(context:context(),literal:"迟到的信"),current:current()),
              case .failure(.bodyRangeUnavailable)=R.staticRange(.init(context:context(),literal:"年的信。\n\n信封"),current:current()),
              case .failure(.literalUnavailable)=R.staticRange(.init(context:context(),literal:"不存在的原句"),current:current())
        else { fail("page") }
        let synthetic="H\n\nA\nB\n\nC"
        guard let wide=P.blocks(synthetic,compact:false),let narrow=P.blocks(synthetic,compact:true),
              wide.map(\.text)==["A\nB","C"],narrow.map(\.text)==["A","B","C"],
              case .success(let w)=P.plan(original:synthetic,quote:"B",compact:false),
              case .success(let n)=P.plan(original:synthetic,quote:"B",compact:true),
              w.blockIndex==0,n.blockIndex==1,w.original==n.original,w.withinBlock.lower==2,n.withinBlock.lower==0,
              case .success=P.plan(original:synthetic,quote:"A\nB",compact:false),
              case .failure(.notSingleBodyBlock)=P.plan(original:synthetic,quote:"A\nB",compact:true),
              let emptyHeading=P.blocks("\n\nA\nB",compact:true),emptyHeading.map(\.text)==["","","A","B"],
              case .failure(.invalidOrAmbiguousLiteral)=P.plan(original:"H\n\n句。\n\n句。",quote:"句。",compact:false),
              case .failure(.invalidOrAmbiguousLiteral)=P.plan(original:"句。\n\n句。",quote:"句。",compact:false)
        else { fail("mapping") }
        guard case .failure(.whitespaceOnly)=P.plan(original:"A B",quote:" ",compact:false),
              case .failure(.whitespaceOnly)=P.plan(original:"A\t\r\nB",quote:"\t\r\n",compact:false),
              case .success(let mixed)=P.plan(original:"H\n\n A B",quote:" A",compact:false),
              mixed.literal.utf8.elementsEqual(" A".utf8),
              case .failure(.invalidOrAmbiguousLiteral)=P.plan(original:"H\n\ne\u{301}。",quote:"é。",compact:false),
              case .success=P.plan(original:"H\n\ne\u{301}。",quote:"e\u{301}。",compact:false),
              case .failure(.invalidOrAmbiguousLiteral)=P.plan(original:"H\n\n👩‍🚀。",quote:"👩",compact:false),
              case .success=P.plan(original:"H\n\n👩‍🚀。",quote:"👩‍🚀",compact:false)
        else { fail("unicode") }
        // Isolated combining/ZWJ literal may be exact range candidates;
        // the pure plan carries no glyph/ink or actual hit proof.
        for literal in ["\u{301}","\u{200D}"] {
            guard case .success(let exact)=P.plan(original:literal,quote:literal,compact:false),
                  exact.literal.utf8.elementsEqual(literal.utf8) else { fail("unicode") }
        }
        print("E02_FIXED_PRINTED_QUOTE_PRESENTATION_OK")
    }
}
