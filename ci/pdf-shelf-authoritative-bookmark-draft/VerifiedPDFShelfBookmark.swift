import Foundation
import PDFKit
import CryptoKit

/// Dormant Apple-only source adapter. Requires the reviewed corrected
/// IsolatedPDFPairEnvelope + strict lexical parser, not a raw defaults sidecar.
/// Never called by the production reader or shelf until genuine admission.
/// All current ownership checks must be synchronous on the same MainActor.
@MainActor
enum VerifiedPDFShelfBookmark {
    enum Fault: Error { case owner, changed, invalidPosition, invalidPair }

    struct Witness {
        let key: String
        let sourceDigest: String
        let committedFrameDigest: String
        let page: Int
        let pageCount: Int
        let marker: ReadingRecord.ShelfBookmark

        fileprivate init(key: String, sourceDigest: String, committedFrameDigest: String,
                         page: Int, pageCount: Int, marker: ReadingRecord.ShelfBookmark) {
            self.key = key
            self.sourceDigest = sourceDigest
            self.committedFrameDigest = committedFrameDigest
            self.page = page
            self.pageCount = pageCount
            self.marker = marker
        }
    }

    nonisolated private static func digest(_ bytes: Data) -> String {
        SHA256.hash(data: bytes).map { String(format: "%02x", $0) }.joined()
    }
    private static func owned(_ volume: OwnedVolume, _ url: URL) -> Bool {
        let d = Array(volume.id.utf8)
        return d.count == 64 && d.allSatisfy {
            (48...57).contains($0) || (97...102).contains($0)
        } && volume.file == volume.id + ".pdf" &&
            volume.storageKey == "owned." + volume.id &&
            url.isFileURL && url.lastPathComponent == volume.file
    }

    /// A future caller supplies the *current* already-admitted pair from
    /// one owned publication, plus the exact immutable frame. This function
    /// does not admit or migrate separate old keys or determine the page
    /// from untrusted raw sidecar JSON.
    ///
    /// current must bind the actual collection membership, owned canonical
    /// fileURL, catalog epoch and exact current admitted frame, not just a
    /// matching title or cached UUID. No arbitrary URL supplied by user UI.
    static func prepare(
        volume: OwnedVolume,
        catalogURL: URL,
        admittedPair: IsolatedPDFPairEnvelope,
        committedFrame: Data,
        current: @MainActor (_ key: String, _ digest: String, _ frame: Data, _ url: URL) -> Bool
    ) async throws -> Witness {
        guard owned(volume,catalogURL), admittedPair.sourceDigest == volume.id,
              current(volume.storageKey,volume.id,committedFrame,catalogURL)
        else { throw Fault.owner }
        let d = volume.id
        let verified = try await Task.detached(priority: .userInitiated) {
            let bytes = try VolumePDF.read(catalogURL,id:d)
            return (bytes, digest(bytes))
        }.value
        try Task.checkCancellation()
        let bytes = verified.0
        guard verified.1 == d,
              current(volume.storageKey,d,committedFrame,catalogURL)
        else { throw Fault.changed }
        // The very bytes checked above are the ones read by real PDFKit.
        let doc = try VolumePDF.checked(bytes)
        let n = doc.pageCount
        let p = admittedPair.anchor.page
        guard n > 0, (0..<n).contains(p), doc.page(at:p) != nil, doc.page(at:n-1) != nil,
              admittedPair.record.page == p,
              admittedPair.record.paragraphCount == nil
        else { throw Fault.invalidPosition }
        // Compute the selected page's actual eligible lines from that same
        // document, never a claimed count from raw sidecar or teaser content.
        let lineCount = VolumePDF.blocks(doc,page:p).count
        let checked = try IsolatedPDFPairEnvelope.decode(
            committedFrame, expectedDigest:d, pageCount:n, lineCount:lineCount)
        let exact = try checked.frame()
        let admitted = try admittedPair.frame()
        guard checked.sourceDigest == d, checked.record.page == p, checked.anchor.page == p,
              checked.record.paragraphCount == nil,
              exact == committedFrame, admitted == committedFrame,
              current(volume.storageKey,d,committedFrame,catalogURL)
        else { throw Fault.invalidPair }
        let marker = checked.record.shelfBookmark(count:n)
        return Witness(key:volume.storageKey, sourceDigest:d, committedFrameDigest:digest(committedFrame),
                       page:p,pageCount:n,marker:marker)
    }

    /// Default consumer seam: HOLD until an actual current same-frame
    /// witness and membership provider are wired. Returning nil removes
    /// this PDF from marks; existing physical renderer hides its ribbon.
    /// There is no fallback to teaser page count or a synthetic progress.
    static func heldForCurrentProduct(_ volume: OwnedVolume) -> ReadingRecord.ShelfBookmark? {
        nil
    }
}
