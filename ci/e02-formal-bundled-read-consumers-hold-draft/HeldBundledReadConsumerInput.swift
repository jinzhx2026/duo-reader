#if DUO_REVIEW_BUNDLED_READ_CONSUMERS
#if !DUO_READ_CONSUMERS_TYPECHECK_ONLY
#error("Held review only; no bundled read consumer activation")
#endif
import SwiftUI

// Typecheck-only input. No real root issuer, observer, token, write API or
// protected-data claim. Root must supply replacement immutable observations
// synchronously on actual invalidation and purge sensitive references.
struct HeldBundledReadConsumerInput {
    let values:[BundledReadKey:BundledShelfReadValues]
    func value(for key:String)->BundledShelfReadValues? {
        guard let canonical=BundledReadKey(exact:key),
              let value=values[canonical],value.key==canonical else { return nil }
        return value
    }
}
private struct HeldBundledReadConsumerInputKey:EnvironmentKey {
    static let defaultValue:HeldBundledReadConsumerInput?=nil
}
extension EnvironmentValues {
    var heldBundledReadConsumerInput:HeldBundledReadConsumerInput? {
        get { self[HeldBundledReadConsumerInputKey.self] }
        set { self[HeldBundledReadConsumerInputKey.self]=newValue }
    }
}

enum HeldBundledReadConsumerText {
    static func progress(_ value:BundledShelfReadValues?)->String {
        guard let value else { return "阅读状态暂不可用" }
        switch value.availability {
        case .unavailable:return "阅读状态暂不可用"
        case .needsExplicitCreation:return "待读取确认"
        case .held:
            if let page=value.originalPage { return "待读取核验 · 上次确认第 \(page+1) 页" }
            return "待读取核验"
        case .admitted:
            guard let ack=value.lastAcknowledged else { return "阅读状态暂不可用" }
            let record=ack.record
            return record.seen.isEmpty ? "未翻阅" : "原版第 \(record.page+1) 页 · 已翻阅 \(record.seen.count) 页"
        }
    }
    static func shelfLabel(_ value:BundledShelfReadValues?,unopened:String)->String {
        guard let value else { return "阅读状态暂不可用" }
        guard value.availability == .admitted,let ack=value.lastAcknowledged else { return progress(value) }
        switch ack.record.shelfMark {
        case .unopened:return unopened
        case .visited:return "读至第 \(ack.record.page+1) 页"
        case .annotated:return "笔记 \(ack.record.notes.count)"
        case .starred:return "重点 \(ack.record.importantNotes.count)"
        }
    }
    static func mark(_ value:BundledShelfReadValues?)->ReadingRecord.ShelfBookmark? {
        guard let value,value.availability == .admitted else { return nil }
        return value.bookmark
    }
}
#endif
