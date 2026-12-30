#if DUO_REVIEW_IMPORTED_POSITION_WRITER
#if !DUO_IMPORTED_POSITION_WRITER_TYPECHECK_ONLY
#error("Held imported reader writer review only")
#endif
import SwiftUI

// Display-only review input from a future real root's previously issued
// event. No view issuance, arbitrary target-to-token lookup, or commitment.
struct HeldImportedPositionReviewInput {
    let mountID:UUID
    let eventID:UUID
    let target:Int
    let pending:ImportedTextPositionIntent.Pending
}
struct HeldImportedPositionReviewObservation {
    let mountID:UUID
    let eventID:UUID
    let current:ImportedTextPositionIntent.Current
    let latestRaw:Data
}
@MainActor protocol HeldImportedPositionReviewPort:AnyObject {
    // Read-only, never issue/reacquire/commit. Actual root must independently
    // verify same currently mounted reader/event, owner/membership/source/
    // position generation and latest authoritative strict raw observation.
    func currentForReview(_ input:HeldImportedPositionReviewInput)->HeldImportedPositionReviewObservation?
}
private struct HeldImportedPositionReviewInputKey:EnvironmentKey {
    static let defaultValue:HeldImportedPositionReviewInput?=nil
}
private struct HeldImportedPositionReviewPortKey:EnvironmentKey {
    static let defaultValue:(any HeldImportedPositionReviewPort)?=nil
}
extension EnvironmentValues {
    var heldImportedPositionReviewInput:HeldImportedPositionReviewInput? {
        get { self[HeldImportedPositionReviewInputKey.self] }
        set { self[HeldImportedPositionReviewInputKey.self]=newValue }
    }
    var heldImportedPositionReviewPort:(any HeldImportedPositionReviewPort)? {
        get { self[HeldImportedPositionReviewPortKey.self] }
        set { self[HeldImportedPositionReviewPortKey.self]=newValue }
    }
}

@MainActor enum HeldImportedPositionReview {
    static func inspect(key:String,target:Int,input:HeldImportedPositionReviewInput?,
                        root:(any HeldImportedPositionReviewPort)?)->String {
        guard let root,let input,input.target==target,
              input.pending.requestedPosition==target,
              input.pending.expectedContext.key.utf8.elementsEqual(key.utf8),
              let live=root.currentForReview(input),
              live.mountID==input.mountID,live.eventID==input.eventID,
              live.current.key.utf8.elementsEqual(key.utf8)
        else { return "阅读位置待真实根核验，未保存" }
        switch ImportedTextPositionIntent.propose(input.pending,live:live.current,latestData:live.latestRaw) {
        case .success(.noChange):return "位置未变化；待正式根确认，无写入"
        case .success(.changed(_,_,let position)) where position==target:
            // No raw bytes returned to UI, no cached reading mutation,
            // no .paragraph write and no ACK/close inferred from proposal.
            return "位置提案已核对；待正式保存服务，无写入"
        default:return "阅读位置提案暂不可用，未保存"
        }
    }
}
#endif
