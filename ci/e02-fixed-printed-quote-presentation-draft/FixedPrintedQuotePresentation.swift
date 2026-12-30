import Foundation

// Dormant exact fixed-page source-range proposal. No SwiftUI, root issuer,
// actual renderer/ink/hit-test, UI accessibility marker, storage or editor.
enum FixedPrintedQuotePlan {
    struct Span:Equatable {
        let lower:Int
        let upper:Int
    }
    struct Block {
        let source:Span
        let text:String
    }
    struct Plan:Equatable {
        let original:Span
        let blockIndex:Int
        let withinBlock:Span
        let literal:String
        // Literal byte equality is explicit at every trust boundary; plain
        // Equatable is not used as source authority.
    }
    enum Failure:Error,Equatable { case whitespaceOnly, invalidOrAmbiguousLiteral, notSingleBodyBlock, projectionMismatch }

    // Exact ASCII separator splitting with original source offsets. Headings
    // are not body blocks; compact joins replace double separator with single.
    private static func split(_ bytes:[UInt8],range:Range<Int>,separator:[UInt8])->[Range<Int>] {
        var result=[Range<Int>](),start=range.lowerBound,i=start
        while i<=range.upperBound-separator.count {
            let end=i+separator.count
            if bytes[i..<end].elementsEqual(separator) {
                result.append(start..<i);start=end;i=end
            } else { i+=1 }
        }
        result.append(start..<range.upperBound)
        return result
    }
    static func blocks(_ original:String,compact:Bool)->[Block]? {
        let bytes=Array(original.utf8)
        guard bytes.count<=65536 else { return nil }
        let originalParts=split(bytes,range:0..<bytes.count,separator:[10,10])
        let headingPresent=originalParts.count>1 && !originalParts[0].isEmpty
        let ranges:[Range<Int>]
        if headingPresent {
            if compact { ranges=originalParts.dropFirst().flatMap{split(bytes,range:$0,separator:[10])} }
            else { ranges=Array(originalParts.dropFirst()) }
        } else {
            ranges=split(bytes,range:0..<bytes.count,separator:compact ? [10] : [10,10])
        }
        // Corroborate against exact stock SpreadReader.fixedPage source logic.
        let pieces=original.components(separatedBy:"\n\n")
        let heading=pieces.count>1 ? pieces[0] : ""
        let paragraphs=heading.isEmpty ? original : pieces.dropFirst().joined(separator:compact ? "\n" : "\n\n")
        let rendered=paragraphs.components(separatedBy:compact ? "\n" : "\n\n")
        guard ranges.count==rendered.count else { return nil }
        var blocks=[Block]()
        for (range,text) in zip(ranges,rendered) {
            guard bytes[range].elementsEqual(text.utf8) else { return nil }
            blocks.append(Block(source:Span(lower:range.lowerBound,upper:range.upperBound),text:text))
        }
        return blocks
    }
    private static func uniqueSpan(_ quote:String,in original:String)->Span? {
        let body=AttributedString(original)
        guard String(body.characters).utf8.elementsEqual(original.utf8),
              let range=PrintedQuoteRange.unique(quote,in:body)
        else { return nil }
        let lower=String(body.characters[body.startIndex..<range.lowerBound]).utf8.count
        let literal=String(body.characters[range])
        guard literal.utf8.elementsEqual(quote.utf8) else { return nil }
        let upper=lower+literal.utf8.count
        let bytes=Array(original.utf8)
        guard lower>=0,upper<=bytes.count,bytes[lower..<upper].elementsEqual(quote.utf8) else { return nil }
        return Span(lower:lower,upper:upper)
    }
    static func plan(original:String,quote:String,compact:Bool)->Result<Plan,Failure> {
        guard original.utf8.count<=65536,quote.utf8.count<=16384,!quote.isEmpty else { return .failure(.invalidOrAmbiguousLiteral) }
        // This is a conservative meaningful-selection policy only. Do not
        // trim/repair old notes; non-whitespace is NOT proof of printed ink
        // (e.g. combining-only/ZWJ). Actual glyph evidence is separate.
        guard quote.unicodeScalars.contains(where:{!CharacterSet.whitespacesAndNewlines.contains($0)})
        else { return .failure(.whitespaceOnly) }
        guard let source=uniqueSpan(quote,in:original) else { return .failure(.invalidOrAmbiguousLiteral) }
        guard let blocks=blocks(original,compact:compact) else { return .failure(.projectionMismatch) }
        let matching=blocks.enumerated().filter{ source.lower >= $0.element.source.lower && source.upper <= $0.element.source.upper }
        guard matching.count==1,let found=matching.first else { return .failure(.notSingleBodyBlock) }
        let relative=Span(lower:source.lower-found.element.source.lower,upper:source.upper-found.element.source.lower)
        guard uniqueSpan(quote,in:found.element.text)==relative else { return .failure(.projectionMismatch) }
        return .success(Plan(original:source,blockIndex:found.offset,withinBlock:relative,literal:quote))
    }
}

// Opaque external proof interfaces. No concrete issuer or authenticity by
// conformance. Actual root/renderer must independently issue/revalidate.
protocol FixedPrintedRendererProof:AnyObject {}
protocol ExactPrintedHitProof:AnyObject {}

enum FixedPrintedQuotePresentation {
    struct Context {
        let ownerID:UUID
        let sceneID:UUID
        let generation:UInt64
        let key:BundledReadKey
        let page:Int
        let sourceIdentity:Data
        let canonicalPage:String
        let rendererProof:any FixedPrintedRendererProof
    }
    struct Request {
        // Captured from actual root-issued citation/selected literal, not a
        // displayed first-line fallback or page index.
        let context:Context
        let literal:String
    }
    enum Renderer:Equatable { case fixedPrinted, flowCanvas, unsupported }
    enum Visibility:Equatable { case visibleSettled, preview, hidden, transitioning }
    struct Current {
        let context:Context
        let renderer:Renderer
        let visibility:Visibility
        let compact:Bool
        let blockIndex:Int
        let renderedBlock:String
    }
    struct Hit {
        let context:Context
        let hitProof:any ExactPrintedHitProof
        let blockIndex:Int
        let original:FixedPrintedQuotePlan.Span
        let withinBlock:FixedPrintedQuotePlan.Span
        let exactLiteral:String
    }
    enum Rejection:Error,Equatable { case staleOwnerOrSource, rendererUnavailable, canvasUnsupported, nonWhitespaceRequired, literalUnavailable, bodyRangeUnavailable, blockMismatch, explicitHitUnavailable }
    struct StaticRangeCandidate {
        let plan:FixedPrintedQuotePlan.Plan
        // Even a visible/settled root observation plus range plan is only
        // eligibility for static styling; no pixels or actual hit claim.
    }
    struct ExplicitSourceSelectionCandidate {
        let plan:FixedPrintedQuotePlan.Plan
        // Not authorization to invoke editor/write; actual root must prove
        // exact renderer hit/selection and issue a separate editor ticket.
    }

    static func staticRange(_ request:Request,current:Current)->Result<StaticRangeCandidate,Rejection> {
        guard same(request.context,current.context),canonical(current.context) else { return .failure(.staleOwnerOrSource) }
        guard current.visibility == .visibleSettled else { return .failure(.rendererUnavailable) }
        if current.renderer == .flowCanvas { return .failure(.canvasUnsupported) }
        guard current.renderer == .fixedPrinted else { return .failure(.rendererUnavailable) }
        let plan:FixedPrintedQuotePlan.Plan
        switch FixedPrintedQuotePlan.plan(original:current.context.canonicalPage,quote:request.literal,compact:current.compact) {
        case .success(let value):plan=value
        case .failure(.whitespaceOnly):return .failure(.nonWhitespaceRequired)
        case .failure(.notSingleBodyBlock):return .failure(.bodyRangeUnavailable)
        default:return .failure(.literalUnavailable)
        }
        guard plan.blockIndex==current.blockIndex,
              let blocks=FixedPrintedQuotePlan.blocks(current.context.canonicalPage,compact:current.compact),
              blocks.indices.contains(plan.blockIndex),
              blocks[plan.blockIndex].text.utf8.elementsEqual(current.renderedBlock.utf8)
        else { return .failure(.blockMismatch) }
        return .success(StaticRangeCandidate(plan:plan))
    }
    static func explicitSelection(_ request:Request,current:Current,hit:Hit?)->Result<ExplicitSourceSelectionCandidate,Rejection> {
        guard case .success(let staticCandidate)=staticRange(request,current:current) else { return .failure(.explicitHitUnavailable) }
        let plan=staticCandidate.plan
        // Stock whole-block double tap, AX ink ID or Canvas offset alone
        // does not supply these exact independent actual hit proofs.
        guard let hit,same(hit.context,current.context),
              hit.hitProof !== current.context.rendererProof,
              hit.blockIndex==plan.blockIndex,hit.original==plan.original,hit.withinBlock==plan.withinBlock,
              hit.exactLiteral.utf8.elementsEqual(plan.literal.utf8)
        else { return .failure(.explicitHitUnavailable) }
        return .success(ExplicitSourceSelectionCandidate(plan:plan))
    }
    private static func same(_ a:Context,_ b:Context)->Bool {
        a.ownerID==b.ownerID && a.sceneID==b.sceneID && a.generation==b.generation &&
        a.key==b.key && a.page==b.page && a.sourceIdentity==b.sourceIdentity &&
        a.canonicalPage.utf8.elementsEqual(b.canonicalPage.utf8) && a.rendererProof === b.rendererProof
    }
    private static func canonical(_ c:Context)->Bool {
        let pages:[String]
        switch c.key {
        case .mist:pages=LibraryText.harbor.pages
        case .river:pages=LibraryText.river.pages
        case .night:pages=LibraryText.night.pages
        case .hills:pages=LibraryText.maps.pages
        }
        return c.generation>0 && c.sourceIdentity.count==32 && pages.indices.contains(c.page) &&
            pages[c.page].utf8.elementsEqual(c.canonicalPage.utf8)
    }
}
