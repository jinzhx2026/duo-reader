#if DUO_REVIEW_FIXED_PRINTED_QUOTE
#if !DUO_FIXED_PRINTED_QUOTE_TYPECHECK_ONLY
#error("Held fixed printed quote review only")
#endif
import SwiftUI

// Actual root publisher/issuer/renderer hit acquisition NOT supplied.
// Publication is scoped to one already mounted renderer or separate Atlas
// review surface. Never inject one proof into both backing/visible readers.
struct HeldPrintedQuotePublication {
    enum Role:Equatable { case readerRenderer, atlasReview }
    let mountID:UUID
    let generation:UInt64
    let role:Role
    let hitEventID:UUID?
}
struct HeldPrintedStaticObservation {
    let mountID:UUID
    let role:HeldPrintedQuotePublication.Role
    let request:FixedPrintedQuotePresentation.Request
    let current:FixedPrintedQuotePresentation.Current
}
struct HeldPrintedHitObservation {
    let mountID:UUID
    let eventID:UUID
    let role:HeldPrintedQuotePublication.Role
    let request:FixedPrintedQuotePresentation.Request
    let current:FixedPrintedQuotePresentation.Current
    let hit:FixedPrintedQuotePresentation.Hit
}
@MainActor protocol HeldPrintedQuoteReviewPort:AnyObject {
    // Read-only already-issued *actual* mounted source/renderer proof, never
    // mint/reacquire from a block/address or perform actual UI work.
    func currentStatic(_ publication:HeldPrintedQuotePublication)->HeldPrintedStaticObservation?
    // Independent actual exact hit event (not a whole-block callback/AX ID).
    func currentHit(_ publication:HeldPrintedQuotePublication,eventID:UUID)->HeldPrintedHitObservation?
}
private struct HeldPrintedQuotePublicationKey:EnvironmentKey {
    static let defaultValue:HeldPrintedQuotePublication?=nil
}
private struct HeldPrintedQuoteReviewPortKey:EnvironmentKey {
    static let defaultValue:(any HeldPrintedQuoteReviewPort)?=nil
}
extension EnvironmentValues {
    var heldPrintedQuotePublication:HeldPrintedQuotePublication? {
        get { self[HeldPrintedQuotePublicationKey.self] }
        set { self[HeldPrintedQuotePublicationKey.self]=newValue }
    }
    var heldPrintedQuoteReviewPort:(any HeldPrintedQuoteReviewPort)? {
        get { self[HeldPrintedQuoteReviewPortKey.self] }
        set { self[HeldPrintedQuoteReviewPortKey.self]=newValue }
    }
}

@MainActor enum HeldPrintedQuoteReview {
    typealias R=FixedPrintedQuotePresentation
    static func staticObservation(_ publication:HeldPrintedQuotePublication,root:any HeldPrintedQuoteReviewPort)
        ->(HeldPrintedStaticObservation,R.StaticRangeCandidate)? {
        guard publication.generation>0,let observation=root.currentStatic(publication),
              observation.mountID==publication.mountID,observation.role==publication.role,
              observation.current.context.generation==publication.generation,
              observation.request.context.generation==publication.generation,
              case .success(let candidate)=R.staticRange(observation.request,current:observation.current)
        else { return nil }
        return(observation,candidate)
    }
    // Future range adapter only. Not used to color a stock Metal-cached leaf
    // until actual root generation invalidation is wired through the renderer.
    static func citationRange(citation:ReadingDestination,key:String,page:Int,blockIndex:Int,compact:Bool,
                              sourceBlock:String,body:AttributedString,publication:HeldPrintedQuotePublication?,
                              root:(any HeldPrintedQuoteReviewPort)?)->Range<AttributedString.Index>? {
        guard let root,let publication,publication.role == .readerRenderer,
              let (observation,candidate)=staticObservation(publication,root:root),
              citation.address.book.utf8.elementsEqual(key.utf8),citation.address.page==page,
              observation.current.context.key.rawValue.utf8.elementsEqual(key.utf8),
              observation.current.context.page==page,observation.current.blockIndex==blockIndex,
              observation.current.compact==compact,
              observation.current.renderedBlock.utf8.elementsEqual(sourceBlock.utf8),
              observation.request.literal.utf8.elementsEqual(citation.quote.utf8),
              String(body.characters).utf8.elementsEqual(sourceBlock.utf8),
              let range=PrintedQuoteRange.unique(candidate.plan.literal,in:body)
        else { return nil }
        let lower=String(body.characters[body.startIndex..<range.lowerBound]).utf8.count
        let literal=String(body.characters[range])
        guard literal.utf8.elementsEqual(candidate.plan.literal.utf8),
              candidate.plan.withinBlock.lower==lower,candidate.plan.withinBlock.upper==lower+literal.utf8.count else { return nil }
        // Static attributed range candidate only, no hit/ink/style proof.
        return range
    }
    static func hasSeparateSelectionCandidate(_ publication:HeldPrintedQuotePublication,
              staticObservation:HeldPrintedStaticObservation,candidate:R.StaticRangeCandidate,
              root:any HeldPrintedQuoteReviewPort)->Bool {
        guard let eventID=publication.hitEventID,let hit=root.currentHit(publication,eventID:eventID),
              hit.mountID==publication.mountID,hit.eventID==eventID,hit.role==publication.role,
              hit.current.context.generation==publication.generation,
              hit.current.context.ownerID==staticObservation.current.context.ownerID,
              hit.current.context.sceneID==staticObservation.current.context.sceneID,
              hit.current.context.rendererProof === staticObservation.current.context.rendererProof,
              hit.current.context.sourceIdentity==staticObservation.current.context.sourceIdentity,
              hit.current.context.key==staticObservation.current.context.key,
              hit.current.context.page==staticObservation.current.context.page,
              hit.request.literal.utf8.elementsEqual(staticObservation.request.literal.utf8),
              case .success(let selected)=R.explicitSelection(hit.request,current:hit.current,hit:hit.hit),
              selected.plan.original==candidate.plan.original,
              selected.plan.blockIndex==candidate.plan.blockIndex,
              selected.plan.withinBlock==candidate.plan.withinBlock,
              selected.plan.literal.utf8.elementsEqual(candidate.plan.literal.utf8)
        else { return false }
        return true
    }
}

// Separate label surface. Never produce AX "ink" or a click/edit proof from
// this Text, show first-sentence fallback, or open an editor/destination.
@MainActor struct HeldPrintedQuoteReviewSurface:View {
    let allowedKeys:Set<BundledReadKey>
    @Environment(\.heldPrintedQuotePublication) private var publication
    @Environment(\.heldPrintedQuoteReviewPort) private var root
    var body:some View {
        VStack(spacing:12) {
            if let publication,publication.role == .atlasReview,let root,
               let (observation,candidate)=HeldPrintedQuoteReview.staticObservation(publication,root:root),
               allowedKeys.contains(observation.current.context.key) {
                Text(candidate.plan.literal).font(.system(.body,design:.serif))
                Text("静态原文范围候选（不是点击或编辑证明）").font(.caption)
                if HeldPrintedQuoteReview.hasSeparateSelectionCandidate(publication,staticObservation:observation,candidate:candidate,root:root) {
                    Text("独立选中范围候选（待正式编辑授权）").font(.caption)
                }
            } else {
                Text("原文范围暂待核验")
            }
        }.padding()
    }
}
#endif
