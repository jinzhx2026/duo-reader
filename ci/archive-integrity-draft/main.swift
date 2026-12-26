import Foundation
import CryptoKit
import Darwin

func require(_ condition: @autoclosure () -> Bool, _ reason: String) {
    if !condition() { fatalError(reason) }
}
func rejects(_ label: String, _ action: () throws -> Void) {
    do { try action(); fatalError("accepted " + label) }
    catch { print("ARCHIVE_REJECT", label) }
}
let fm = FileManager.default
let root = URL(fileURLWithPath: CommandLine.arguments[1], isDirectory: true)
try fm.createDirectory(at: root, withIntermediateDirectories: false)
let payload = Data("DuoReader synthetic archived bytes".utf8)
let id = SHA256.hash(data: payload).map { String(format: "%02x", $0) }.joined()
for ext in ["txt", "epub", "pdf", "docx"] {
    let file = id + "." + ext
    let url = root.appendingPathComponent(file)
    try payload.write(to: url)
    try ArchiveFileCheck.verify(root: root, id: id, file: file)
    let exact = try Data(contentsOf: url)
    require(exact == payload, "verification changed original")
    try Data(payload.reversed()).write(to: url)
    rejects("same-size mutation-" + ext) {
        try ArchiveFileCheck.verify(root: root, id: id, file: file)
    }
    try fm.removeItem(at: url)
    rejects("missing-" + ext) { try ArchiveFileCheck.verify(root: root, id: id, file: file) }
    require(fm.createFile(atPath: url.path, contents: Data()), "oversize fixture")
    let handle = try FileHandle(forWritingTo: url)
    let max = (ext == "txt" || ext == "docx" ? 8 : 128) << 20
    try handle.truncate(atOffset: UInt64(max + 1))
    try handle.close()
    rejects("oversize-" + ext) { try ArchiveFileCheck.verify(root: root, id: id, file: file) }
    try fm.removeItem(at: url)
    let target = root.appendingPathComponent("target-" + ext)
    try payload.write(to: target)
    try fm.createSymbolicLink(at: url, withDestinationURL: target)
    rejects("symlink-" + ext) { try ArchiveFileCheck.verify(root: root, id: id, file: file) }
    try fm.removeItem(at: url)
    try fm.createDirectory(at: url, withIntermediateDirectories: false)
    rejects("directory-" + ext) { try ArchiveFileCheck.verify(root: root, id: id, file: file) }
    try fm.removeItem(at: url)
}
let malformed = ["../" + id + ".pdf", id + ".zip", id + ".PDF", "sample.txt"]
for file in malformed {
    rejects("noncanonical-path") { try ArchiveFileCheck.verify(root: root, id: id, file: file) }
}
rejects("noncanonical-id") { try ArchiveFileCheck.verify(root: root, id: id.uppercased(), file: id + ".txt") }
let fifo = root.appendingPathComponent(id + ".txt")
let fifoResult = fifo.withUnsafeFileSystemRepresentation { path -> Int32 in
    guard let path else { return -1 }
    return mkfifo(path, 0o600)
}
require(fifoResult == 0, "fifo fixture")
rejects("fifo") { try ArchiveFileCheck.verify(root: root, id: id, file: fifo.lastPathComponent) }
print("ARCHIVE_HOST_MATRIX_OK")
