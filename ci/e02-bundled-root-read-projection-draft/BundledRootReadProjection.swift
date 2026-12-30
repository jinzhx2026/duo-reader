import Foundation

// Dormant, read-only Foundation value boundary. No storage, SwiftUI, actual
// process owner, migration or native protected-data proof. The future real
// root alone supplies current admitted status and validates proof tokens.
enum BundledReadKey: String, CaseIterable {
    case mist="reader.sample.mist"
    case river="reader.sample.river"
    case night="reader.sample.night"
    case hills="reader.sample.hills"

    init?(exact value:String) {
        guard let key=Self.allCases.first(where:{Data($0.rawValue.utf8)==Data(value.utf8)}) else { return nil }
        self=key
    }
    var pageCount:Int {
        switch self {
        case .mist:return LibraryText.harbor.pages.count
        case .river:return LibraryText.river.pages.count
        case .night:return LibraryText.night.pages.count
        case .hills:return LibraryText.maps.pages.count
        }
    }
}

enum BundledReadOrigin:Equatable { case migratedLegacy, explicitlyCreated }

// A typed display copy of a last ACK only. Construction is NOT admission;
// the root must already have verified canonical source identity, full semantic
// source/record proof and exact backend receipt. No raw data or writer API.
struct BundledLastAcknowledged:Equatable {
    let key:BundledReadKey
    let sourceIdentity:Data
    let origin:BundledReadOrigin
    let revision:UInt64
    let record:ReadingRecord

    init?(key:BundledReadKey,sourceIdentity:Data,origin:BundledReadOrigin,revision:UInt64,record:ReadingRecord) {
        let count=key.pageCount
        guard count>0,sourceIdentity.count==32,revision>0,
              record.paragraphCount==nil,record.extracts==nil,
              (0..<count).contains(record.page),
              record.bookmarks.allSatisfy({(0..<count).contains($0)}),
              record.seen.allSatisfy({(0..<count).contains($0)}),
              record.notes.keys.allSatisfy({(0..<count).contains($0)})
        else { return nil }
        self.key=key;self.sourceIdentity=sourceIdentity;self.origin=origin
        self.revision=revision;self.record=record
    }
}

// Read-presentation evidence only. The actual root supplies the concrete
// object, tracks exact instance + source/revision/scene/proof and must
// revalidate on presentation/async completion. Conformance or possession
// alone authorizes nothing; no writable capability or issuer is provided.
protocol BundledReadPresentationCapability:AnyObject {}

struct BundledAtlasReadCandidate {
    let display:BundledLastAcknowledged
    let capability:any BundledReadPresentationCapability
}

struct BundledShelfReadValues:Equatable {
    enum Availability:Equatable { case admitted, needsExplicitCreation, held, unavailable }
    let key:BundledReadKey
    let availability:Availability
    let lastAcknowledged:BundledLastAcknowledged?
    // No fabricated default book record or unopened bookmark. Admitted
    // genuine unopened record may have a legitimate unopened bookmark.
    var bookmark:ReadingRecord.ShelfBookmark? {
        lastAcknowledged.map{$0.record.shelfBookmark(count:key.pageCount)}
    }
    var originalPage:Int? { lastAcknowledged?.record.page }
    var visitedCount:Int? { lastAcknowledged?.record.seen.count }
    var noteCount:Int? { lastAcknowledged?.record.notes.count }
    var importantCount:Int? { lastAcknowledged?.record.importantNotes.count }
}

enum BundledRootReadState {
    case admitted(BundledLastAcknowledged,readPresentation:(any BundledReadPresentationCapability)?)
    case needsExplicitCreation(BundledReadKey)
    case held(BundledReadKey,lastAcknowledged:BundledLastAcknowledged?)
    case unavailable(BundledReadKey)

    // A root-supplied protected-display decision, never an entitlement or
    // data-protection guarantee from a view. Callers must hide snapshots and
    // clear their references when actual protection/lifecycle changes.
    func shelf(expected:BundledReadKey,protectedDisplayAllowed:Bool)->BundledShelfReadValues {
        let unavailable=BundledShelfReadValues(key:expected,availability:.unavailable,lastAcknowledged:nil)
        guard protectedDisplayAllowed else { return unavailable }
        switch self {
        case .admitted(let ack,_):
            guard ack.key==expected else { return unavailable }
            return BundledShelfReadValues(key:expected,availability:.admitted,lastAcknowledged:ack)
        case .needsExplicitCreation(let key):
            guard key==expected else { return unavailable }
            return BundledShelfReadValues(key:expected,availability:.needsExplicitCreation,lastAcknowledged:nil)
        case .held(let key,let ack):
            guard key==expected,ack.map({$0.key==key}) ?? true else { return unavailable }
            return BundledShelfReadValues(key:expected,availability:.held,lastAcknowledged:ack)
        case .unavailable:
            return unavailable
        }
    }

    // An offer, not verified authorization. The real root must compare the
    // same current token instance and complete exact proof again before
    // showing actionable Atlas/citation context (and again after async work).
    // Read-only current at command budget limit may still get read token;
    // held/needsCreate/unavailable never get one.
    func atlasCandidate(expected:BundledReadKey,protectedDisplayAllowed:Bool)->BundledAtlasReadCandidate? {
        guard protectedDisplayAllowed,case .admitted(let ack,let token)=self,
              ack.key==expected,let token else { return nil }
        return BundledAtlasReadCandidate(display:ack,capability:token)
    }

    // Both candidates remain untrusted until the same root revalidates
    // both concurrently current proofs/instance identities. No partial
    // cross-book pairing if one is held or unavailable.
    static func atlasPair(first:BundledRootReadState,firstKey:BundledReadKey,
                          second:BundledRootReadState,secondKey:BundledReadKey,
                          protectedDisplayAllowed:Bool)->(BundledAtlasReadCandidate,BundledAtlasReadCandidate)? {
        guard firstKey != secondKey,
              let a=first.atlasCandidate(expected:firstKey,protectedDisplayAllowed:protectedDisplayAllowed),
              let b=second.atlasCandidate(expected:secondKey,protectedDisplayAllowed:protectedDisplayAllowed),
              a.capability !== b.capability else { return nil }
        return(a,b)
    }
}
