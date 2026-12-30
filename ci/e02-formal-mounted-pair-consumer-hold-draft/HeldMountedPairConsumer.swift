#if DUO_REVIEW_MOUNTED_PAIR_CONSUMER
#if !DUO_MOUNTED_PAIR_CONSUMER_TYPECHECK_ONLY || !DUO_REVIEW_BUNDLED_READ_CONSUMERS || !DUO_READ_CONSUMERS_TYPECHECK_ONLY
#error("Held mounted pair consumer requires prior read-only typecheck review")
#endif
import SwiftUI

// Publication has no source text, old record, graph, draft, or proof objects.
// The actual root (not provided) must first retire/clear the mounted gate and
// all other derived caches synchronously, publish masked status before any
// new async work, and replace this immutable environment publication.
enum HeldMountedPairPublication {
    enum Phase:Equatable { case checking, ready, held, unavailable }
    case importedOnly
    case explicitPair(mountID:UUID,generation:UInt64,phase:Phase)
    var isExplicitPair:Bool {
        if case .explicitPair=self { return true }
        return false
    }
}
struct HeldMountedPairRenderProjection {
    struct Card {
        let key:BundledReadKey
        let sourceIdentity:Data
        let origin:BundledReadOrigin
        let revision:UInt64
        let capability:any BundledReadPresentationCapability
        let title:String
        let page:Int
        let exactLiteral:String
        fileprivate func matches(_ candidate:BundledAtlasReadCandidate)->Bool {
            key==candidate.display.key && sourceIdentity==candidate.display.sourceIdentity &&
            origin==candidate.display.origin && revision==candidate.display.revision &&
            capability === candidate.capability && !title.isEmpty &&
            (0..<key.pageCount).contains(page) && !exactLiteral.isEmpty
        }
    }
    let mountID:UUID
    let gateDisplay:MountedBundledPairGate.Display
    let first:Card
    let second:Card
    fileprivate var matchesGate:Bool {
        first.key != second.key &&
        first.capability !== second.capability &&
        first.matches(gateDisplay.first) && second.matches(gateDisplay.second)
    }
}
@MainActor protocol HeldMountedPairReadPort:AnyObject {
    // Read-only current root lookup, never issue/reacquire/mutate or start async.
    // Root must derive both cards from independently exact canonical current
    // source literals (UTF8 range/identity), actual retained raw proof and
    // one atomic gate result, not display fallback or arbitrary card strings.
    func currentPair(mountID:UUID,generation:UInt64)->HeldMountedPairRenderProjection?
    // Independently compare current root/scene/generation/mount identity,
    // exact pair+both read proof objects and retained source/raw proofs. Shape
    // checks above are corroboration only, not literal/source admission.
    func stillCurrent(_ projection:HeldMountedPairRenderProjection)->Bool
    // Exact root-owned close, never invoke a stock destination/save callback.
    func closePair(mountID:UUID,generation:UInt64)
}
private struct HeldMountedPairPublicationKey:EnvironmentKey {
    static let defaultValue:HeldMountedPairPublication = .importedOnly
}
private struct HeldMountedPairReadPortKey:EnvironmentKey {
    static let defaultValue:(any HeldMountedPairReadPort)?=nil
}
extension EnvironmentValues {
    var heldMountedPairPublication:HeldMountedPairPublication {
        get { self[HeldMountedPairPublicationKey.self] }
        set { self[HeldMountedPairPublicationKey.self]=newValue }
    }
    var heldMountedPairReadPort:(any HeldMountedPairReadPort)? {
        get { self[HeldMountedPairReadPortKey.self] }
        set { self[HeldMountedPairReadPortKey.self]=newValue }
    }
}

@MainActor struct HeldMountedPairSurface:View {
    let publication:HeldMountedPairPublication
    @Environment(\.heldMountedPairReadPort) private var root
    private struct RenderIdentity:Hashable {
        let mountID:UUID
        let generation:UInt64
    }
    var body:some View {
        switch publication {
        case .importedOnly:
            Text("内置书星图暂待核验").accessibilityIdentifier("held-pair-unavailable")
        case let .explicitPair(id,generation,phase):
            VStack(spacing:16) {
                if phase == .ready,let root,
                   let projection=root.currentPair(mountID:id,generation:generation),
                   projection.mountID==id,projection.gateDisplay.generation==generation,
                   projection.matchesGate,root.stillCurrent(projection) {
                    // No @State graph/source/draft, no async, no callbacks
                    // for annotation/open/citation, no optimistic mutation.
                    VStack(spacing:16) {
                        card(projection.first)
                        card(projection.second)
                    }.id(RenderIdentity(mountID:id,generation:generation))
                } else {
                    Text(phase == .checking ? "正在核对双书来源" : "双书来源暂不可用")
                        .accessibilityIdentifier("held-pair-unavailable")
                }
                if let root {
                    Button("关闭对照") { root.closePair(mountID:id,generation:generation) }
                }
            }.padding()
        }
    }
    private func card(_ value:HeldMountedPairRenderProjection.Card)->some View {
        VStack(alignment:.leading,spacing:8) {
            Text(value.title).font(.headline)
            Text("原文第 \(value.page+1) 页").font(.caption)
            Text(value.exactLiteral).font(.system(.body,design:.serif))
        }.frame(maxWidth:.infinity,alignment:.leading)
    }
}
#endif
