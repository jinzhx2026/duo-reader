
// Appended to the existing archive helper matrix, never a user collection.
let transactionRoot = root.appendingPathComponent("transaction", isDirectory: true)
try fm.createDirectory(at: transactionRoot, withIntermediateDirectories: false)
require(CommandLine.arguments.count == 5, "expected TXT, EPUB, DOCX synthetic donors")
for arg in CommandLine.arguments.dropFirst(2) {
    let donor = URL(fileURLWithPath: arg)
    let original = try Data(contentsOf: donor)
    let digest = SHA256.hash(data: original).map { String(format: "%02x", $0) }.joined()
    let name = digest + "." + donor.pathExtension
    let target = transactionRoot.appendingPathComponent(name)
    try original.write(to: target, options: .atomic)
    let proof = try ArchiveFileCheck.verify(root: transactionRoot, id: digest, file: name)
    require(ArchiveFileCheck.stillMatches(root: transactionRoot, proof: proof), "fresh proof")
    var changed = original
    changed[changed.startIndex] ^= 1
    require(changed.count == original.count, "same length")
    try changed.write(to: target, options: .atomic)
    require(!ArchiveFileCheck.stillMatches(root: transactionRoot, proof: proof), "stale proof")
    rejects("changed-transaction-" + donor.pathExtension) {
        _ = try ArchiveFileCheck.verify(root: transactionRoot, id: digest, file: name)
    }
    rejects("refill-must-not-overwrite-corrupt-" + donor.pathExtension) {
        try ArchiveFileCheck.refillMissing(root: transactionRoot, id: digest, file: name, incoming: donor)
    }
    let stillChanged = try Data(contentsOf: target)
    require(stillChanged == changed, "must preserve corrupt original")
    try fm.removeItem(at: target) // synthetic fixture only
    do {
        _ = try ArchiveFileCheck.verify(root: transactionRoot, id: digest, file: name)
        fatalError("accepted absent original")
    } catch ArchiveFileCheck.Failure.missing {}
    let wrong = transactionRoot.appendingPathComponent("wrong-" + UUID().uuidString + "." + donor.pathExtension)
    try changed.write(to: wrong)
    rejects("wrong-incoming-" + donor.pathExtension) {
        try ArchiveFileCheck.refillMissing(root: transactionRoot, id: digest, file: name, incoming: wrong)
    }
    require(!fm.fileExists(atPath: target.path), "failed refill created original")
    try ArchiveFileCheck.refillMissing(root: transactionRoot, id: digest, file: name, incoming: donor)
    let restored = try Data(contentsOf: target)
    require(restored == original, "refill exact bytes")
    let recovered = try ArchiveFileCheck.verify(root: transactionRoot, id: digest, file: name)
    require(ArchiveFileCheck.stillMatches(root: transactionRoot, proof: recovered), "fresh refill proof")
    rejects("repeated-refill-" + donor.pathExtension) {
        try ArchiveFileCheck.refillMissing(root: transactionRoot, id: digest, file: name, incoming: donor)
    }
    let afterRepeat = try Data(contentsOf: target)
    require(afterRepeat == original, "repeated refill changed bytes")
    let names = try fm.contentsOfDirectory(atPath: transactionRoot.path)
    require(!names.contains(where: { $0.hasPrefix(".archive-refill-") }), "staging directory leak")
    try fm.removeItem(at: target)
    try fm.createSymbolicLink(at: target, withDestinationURL: donor)
    rejects("refill-symlink-" + donor.pathExtension) {
        try ArchiveFileCheck.refillMissing(root: transactionRoot, id: digest, file: name, incoming: donor)
    }
    let donorAfter = try Data(contentsOf: donor)
    require(donorAfter == original, "mutated donor")
    try fm.removeItem(at: target)
    try fm.removeItem(at: wrong)
    print("ARCHIVE_TRANSACTION_HOST_VALID", donor.pathExtension, digest)
}
print("ARCHIVE_TRANSACTION_HOST_MATRIX_OK")
