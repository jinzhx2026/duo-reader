import Foundation
import CryptoKit

// Independent host parser matrix. No app launch, UI, or network requests.
struct Fixture: Decodable {
    let expected: String
    let reason: String
    let bytes: Int
    let sha256: String
}

let expectedNames: Set<String> = [
    "Harbor-original.docx", "Harbor-stored.docx", "Reject-CRC.docx",
    "Reject-case-duplicate.docx", "Reject-encrypted-flag.docx",
    "Reject-external-main.docx", "Reject-malformed-xml.docx",
    "Reject-missing-footnote.docx", "Reject-parent-path.docx", "Reject-wrong-main-type.docx"
]
let expectedParagraphs = [
    "雾港观测记录", "清晨，白鹭停在石桥尽头。〔脚注1〕", "第一节 潮线",
    "表1 第1行 第1列：区域", "表1 第1行 第2列：水位", "表1 第2行 第1列：东岸",
    "表1 第2行 第2列：三米", "〔图形仅保留于原件〕", "图一：蓝色与绿色柱。",
    "原文末句：潮线 D09。", "〔脚注1〕此处为合成读数。"
]
let headings = [0: 1, 2: 2]

func sha(_ bytes: Data) -> String {
    SHA256.hash(data: bytes).map { String(format: "%02x", $0) }.joined()
}
func require(_ condition: @autoclosure () -> Bool, _ reason: String) {
    guard condition() else { fatalError(reason) }
}
func verifiedRead(_ url: URL, limit: Int) throws -> Data {
    let info = try url.resourceValues(forKeys: [.fileSizeKey, .isRegularFileKey, .isSymbolicLinkKey])
    require(info.isRegularFile == true && info.isSymbolicLink != true, "nonregular matrix input")
    guard let size = info.fileSize, size > 0, size <= limit else { fatalError("matrix size") }
    let bytes = try Data(contentsOf: url)
    require(bytes.count == size, "matrix input changed")
    return bytes
}
func rejected(_ label: String, body: () throws -> ImportedBook) throws -> String {
    do {
        _ = try body()
        fatalError("expected typed rejection: " + label)
    } catch let failure as ImportedBook.Failure {
        switch failure {
        case .invalid: return "invalid"
        case .tooLarge: return "tooLarge"
        case .empty: return "empty"
        }
    }
}

require(CommandLine.arguments.count == 3, "matrix folder and new stage folder")
let folder = URL(fileURLWithPath: CommandLine.arguments[1], isDirectory: true)
let stage = URL(fileURLWithPath: CommandLine.arguments[2], isDirectory: true)
let manifestRaw = try verifiedRead(folder.appendingPathComponent("manifest.json"), limit: 64 << 10)
require(sha(manifestRaw) == "a5810b82cc5046e7e935db59d751ea63719617b8411a746c39f783a09f9a9790", "matrix manifest digest")
let manifest = try JSONDecoder().decode([String: Fixture].self, from: manifestRaw)
require(Set(manifest.keys) == expectedNames, "matrix member list")
let fm = FileManager.default
let actual = try Set(fm.contentsOfDirectory(atPath: folder.path))
require(actual == expectedNames.union(["manifest.json"]), "unexpected fixture directory contents")
require(!fm.fileExists(atPath: stage.path), "stage directory must be new")
try fm.createDirectory(at: stage, withIntermediateDirectories: false)
var positives = Set<String>()
var negatives = 0

for name in manifest.keys.sorted() {
    guard let spec = manifest[name] else { fatalError("manifest") }
    let url = folder.appendingPathComponent(name)
    let bytes = try verifiedRead(url, limit: 8 << 20)
    require(bytes.count == spec.bytes && sha(bytes) == spec.sha256, "fixture hash: " + name)
    if name.hasPrefix("Harbor-") {
        require(spec.expected == "accept", "wrong accept expectation")
        let original = try ImportedBook.open(url)
        let snapshot = try ImportedBook.openSnapshot(bytes, named: url)
        require(original.paragraphs == expectedParagraphs && original.wordHeadings == headings, "original text/heading: " + name)
        require(snapshot.paragraphs == expectedParagraphs && snapshot.wordHeadings == headings, "snapshot text/heading: " + name)
        let staged = try BookInbox.stage(url, into: stage)
        let stagedBytes = try verifiedRead(staged, limit: 8 << 20)
        require(staged.pathExtension == "docx" && stagedBytes == bytes && sha(stagedBytes) == spec.sha256, "staged byte drift")
        require(positives.insert(spec.sha256).inserted, "positive digests must differ")
        print("DOCX_MATRIX ACCEPT \(name) 11 paragraphs, headings 1/2, staged exact")
    } else {
        require(name.hasPrefix("Reject-") && spec.expected == "reject", "wrong reject expectation")
        let direct = try rejected(name + " file") { try ImportedBook.open(url) }
        let snapshot = try rejected(name + " snapshot") { try ImportedBook.openSnapshot(bytes, named: url) }
        require(direct == snapshot, "parse entry points disagree")
        negatives += 1
        print("DOCX_MATRIX REJECT \(name) \(direct) both entry points")
    }
    let after = try verifiedRead(url, limit: 8 << 20)
    require(after == bytes, "fixture modified by parser")
}
let stagedNames = try fm.contentsOfDirectory(atPath: stage.path)
require(positives.count == 2 && negatives == 8 && stagedNames.count == 2, "incomplete matrix")
print("DOCX_MATRIX PASS 2 accepted / 8 rejected, both parse entry points; host only, not iOS UI")
