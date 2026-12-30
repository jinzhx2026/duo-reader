import Foundation

/// Disposable shared no-prune checkpoint codec. All old receipt files remain.
/// Hashes bind exact bytes, not inode/durability/security attestations.
enum BundledFixtureRetainedSeal {
    typealias E=BundledFixtureEnvelope
    enum Kind:UInt8 { case migrated=1, explicitlyCreated=2 }
    static let names=["retained.checkpoint.pending","retained.checkpoint.ack"]
    static func pending(kind:Kind,source:Data,origin:Data,history:[Data],base:Data)throws->Data {
        guard source.count==32,history.count==4 else { throw E.Failure.format }
        var bytes=Data("DUO-RETAINED-SEAL-P1".utf8)+Data([kind.rawValue])+source+(try E.digest(origin))
        for raw in history { bytes += try E.digest(raw) }
        bytes += try E.digest(base)
        return bytes
    }
    static func ack(pending:Data,base:Data)throws->Data {
        Data("DUO-RETAINED-SEAL-A1".utf8)+(try E.digest(pending))+(try E.digest(base))
    }
}
