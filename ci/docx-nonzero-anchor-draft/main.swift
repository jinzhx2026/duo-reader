import Foundation
import CryptoKit

// Compile with exact product ImportedBook.swift and Config/Inbox.swift on Mac.
// Reports actual parser outputs, not expected rows or synthetic success.
func sha(_ data: Data) -> String {
    SHA256.hash(data: data).map { String(format: "%02x", $0) }.joined()
}
func read(_ url: URL) throws -> Data {
    let info = try url.resourceValues(forKeys: [.fileSizeKey, .isRegularFileKey, .isSymbolicLinkKey])
    guard info.isRegularFile == true, info.isSymbolicLink != true, let size = info.fileSize,
          size > 0, size <= 8 << 20 else { fatalError("unsafe parser input") }
    let bytes = try Data(contentsOf: url)
    guard bytes.count == size else { fatalError("parser input changed") }
    return bytes
}
func info(_ book: ImportedBook) -> [String: Any] {
    ["rows": book.paragraphs, "headings": Dictionary(uniqueKeysWithValues: book.wordHeadings.map { (String($0.key),$0.value) })]
}
guard CommandLine.arguments.count == 3 else { fatalError("fixture and fresh stage directory required") }
let url = URL(fileURLWithPath: CommandLine.arguments[1])
let stage = URL(fileURLWithPath: CommandLine.arguments[2],isDirectory:true)
let raw = try read(url)
guard url.lastPathComponent == "HarborAnchor.docx", raw.count == 834603,
      sha(raw) == "f25eba022b3545150b0073cd4c1b92a0b8ec857fd103dbc584af3271de551898",
      !FileManager.default.fileExists(atPath:stage.path) else { fatalError("fixture or stage identity") }
let direct = try ImportedBook.open(url)
let snapshot = try ImportedBook.openSnapshot(raw,named:url)
guard direct.paragraphs == snapshot.paragraphs, direct.wordHeadings == snapshot.wordHeadings,
      direct.paragraphs.count == 29, direct.wordHeadings == [0:1,2:2] else { fatalError("unsupported parser shape") }
try FileManager.default.createDirectory(at:stage,withIntermediateDirectories:false)
let staged = try BookInbox.stage(url,into:stage)
let stagedRaw = try read(staged)
let after = try read(url)
guard staged.pathExtension == "docx", stagedRaw == raw, after == raw else { fatalError("staging bytes") }
let report: [String:Any] = ["version":"DOCX-ANCHOR-PARSER-1","name":url.lastPathComponent,
    "bytes":raw.count,"sha256":sha(raw),"direct":info(direct),"snapshot":info(snapshot),
    "stage":["extension":staged.pathExtension,"bytes":stagedRaw.count,"sha256":sha(stagedRaw),"originalUnchanged":after==raw]]
let output = try JSONSerialization.data(withJSONObject:report,options:[.sortedKeys])
FileHandle.standardOutput.write(output)
