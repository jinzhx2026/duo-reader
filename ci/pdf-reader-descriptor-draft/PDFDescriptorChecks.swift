import Foundation
import CryptoKit

// Future Apple host check, no App/PDFKit/Files. Self-authored 1-pixel
// image-only synthetic PDF. The hook is test-only and never in App source.
@main
enum PDFDescriptorChecks {
    static func sha(_ data: Data) -> String {
        SHA256.hash(data: data).map { String(format: "%02x", $0) }.joined()
    }
    static func reject(_ action: () throws -> Data) {
        do { _ = try action(); preconditionFailure("unexpected PDF read") }
        catch { return }
    }
    static func main() throws {
        let fm = FileManager.default
        let root = fm.temporaryDirectory.appendingPathComponent("pdf-descriptor-" + UUID().uuidString)
        try fm.createDirectory(at: root, withIntermediateDirectories: false)
        defer { try? fm.removeItem(at: root) }
        let original = Data(base64Encoded: "JVBERi0xLjQKJeLjz9MKMSAwIG9iago8PCAvVHlwZSAvQ2F0YWxvZyAvUGFnZXMgMiAwIFIgPj4KZW5kb2JqCjIgMCBvYmoKPDwgL1R5cGUgL1BhZ2VzIC9LaWRzIFszIDAgUl0gL0NvdW50IDEgPj4KZW5kb2JqCjMgMCBvYmoKPDwgL1R5cGUgL1BhZ2UgL1BhcmVudCAyIDAgUiAvTWVkaWFCb3ggWzAgMCA3MiA3Ml0gL1Jlc291cmNlcyA8PCAvWE9iamVjdCA8PCAvSW0wIDQgMCBSID4+ID4+IC9Db250ZW50cyA1IDAgUiA+PgplbmRvYmoKNCAwIG9iago8PCAvVHlwZSAvWE9iamVjdCAvU3VidHlwZSAvSW1hZ2UgL1dpZHRoIDEgL0hlaWdodCAxIC9Db2xvclNwYWNlIC9EZXZpY2VHcmF5IC9CaXRzUGVyQ29tcG9uZW50IDggL0xlbmd0aCAxID4+CnN0cmVhbQqACmVuZHN0cmVhbQplbmRvYmoKNSAwIG9iago8PCAvTGVuZ3RoIDI5ID4+CnN0cmVhbQpxCjcyIDAgMCA3MiAwIDAgY20KL0ltMCBEbwpRCmVuZHN0cmVhbQplbmRvYmoKeHJlZgowIDYKMDAwMDAwMDAwMCA2NTUzNSBmIAowMDAwMDAwMDE1IDAwMDAwIG4gCjAwMDAwMDAwNjQgMDAwMDAgbiAKMDAwMDAwMDEyMSAwMDAwMCBuIAowMDAwMDAwMjQ5IDAwMDAwIG4gCjAwMDAwMDAzOTMgMDAwMDAgbiAKdHJhaWxlcgo8PCAvU2l6ZSA2IC9Sb290IDEgMCBSID4+CnN0YXJ0eHJlZgo0NzEKJSVFT0YK")!
        let digest = sha(original)
        precondition(digest == "02a11f2617dca7a46631efa10e3ab64f30f3b0cc2dcb325bb12dc9862dd95877")
        let input = root.appendingPathComponent("original.pdf")
        let target = root.appendingPathComponent("known-target.pdf")
        try original.write(to: input)
        try original.write(to: target)
        let clean = try CandidatePDFRead.read(input, id: digest)
        precondition(clean == original)
        // Force a single deterministic replacement AFTER legacy metadata
        // validation, BEFORE its independent Data(contentsOf:) open.
        var legacyHookRan = false
        LegacyPDFRead.hook = {
            try fm.removeItem(at: input)
            try fm.createSymbolicLink(at: input, withDestinationURL: target)
            legacyHookRan = true
        }
        let legacy = try LegacyPDFRead.read(input, id: digest)
        LegacyPDFRead.hook = nil
        precondition(legacyHookRan && legacy == original)
        reject { try CandidatePDFRead.read(input, id: digest) }
        try fm.removeItem(at: input)
        try original.write(to: input)
        // Candidate descriptor was opened while the path was regular.
        // Replacement after fstat must still be rejected by final proof.
        var candidateHookRan = false
        CandidatePDFRead.hook = {
            try fm.removeItem(at: input)
            try fm.createSymbolicLink(at: input, withDestinationURL: target)
            candidateHookRan = true
        }
        reject { try CandidatePDFRead.read(input, id: digest) }
        CandidatePDFRead.hook = nil
        precondition(candidateHookRan)
        let targetAfter = try Data(contentsOf: target)
        precondition(targetAfter == original)
        try fm.removeItem(at: input)
        var changed = original
        changed[changed.count - 2] ^= 1
        precondition(changed.count == original.count && sha(changed) != digest)
        try changed.write(to: input)
        reject { try CandidatePDFRead.read(input, id: digest) }
        try original.write(to: input)
        let restored = try CandidatePDFRead.read(input, id: digest)
        precondition(restored == original)
        print("PDF_DESCRIPTOR_SYNTHETIC_INTERLEAVING_ONLY_OK")
    }
}
