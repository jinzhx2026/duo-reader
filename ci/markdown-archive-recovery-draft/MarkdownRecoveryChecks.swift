import Foundation
import CryptoKit

// Future exact Apple Foundation/CryptoKit fixture, no App, Files or UI.
@main
enum MarkdownRecoveryChecks {
    static func digest(_ data: Data) -> String {
        SHA256.hash(data: data).map { String(format: "%02x", $0) }.joined()
    }
    static func rejected(_ action: () throws -> Void) {
        do { try action(); preconditionFailure("unexpected archive admission") }
        catch { return }
    }
    static func main() throws {
        let fm = FileManager.default
        let root = fm.temporaryDirectory.appendingPathComponent("md-recovery-" + UUID().uuidString)
        try fm.createDirectory(at: root, withIntermediateDirectories: false)
        defer { try? fm.removeItem(at: root) }
        let original = Data("# Alpha\r\nliteral <script>\n".utf8)
        let changed = Data("# Omega\r\n.literal<script>\n".utf8)
        precondition(original.count == changed.count && original != changed)
        let id = digest(original)
        let md = root.appendingPathComponent(id + ".md")
        let incoming = root.appendingPathComponent("incoming.txt")
        try original.write(to: md)
        try original.write(to: incoming)
        func restore() throws {
            try MarkdownRecoveryAdmission.check(file: md.lastPathComponent, digest: id) {
                try MarkdownArchive.read(md, digest: $0)
            }
        }
        try restore()
        // Same archived winner for manual restore and a known exact TXT input.
        let incomingBytes = try Data(contentsOf: incoming)
        precondition(digest(incomingBytes) == id)
        try restore()
        try changed.write(to: md)
        rejected { try restore() }
        let archiveAfterFailure = try Data(contentsOf: md)
        let incomingAfterFailure = try Data(contentsOf: incoming)
        precondition(archiveAfterFailure == changed && incomingAfterFailure == original)
        try original.write(to: md)
        try restore()
        for invalid in [Data([0xc0, 0xaf]), Data([0x41, 0, 0x42])] {
            let invalidID = digest(invalid)
            let file = root.appendingPathComponent(invalidID + ".md")
            try invalid.write(to: file)
            rejected {
                try MarkdownRecoveryAdmission.check(file: file.lastPathComponent, digest: invalidID) {
                    try MarkdownArchive.read(file, digest: $0)
                }
            }
            let bytes = try Data(contentsOf: file)
            precondition(bytes == invalid)
        }
        var readCount = 0
        for ext in ["txt", "pdf", "epub", "docx"] {
            try MarkdownRecoveryAdmission.check(file: id + "." + ext, digest: id) { _ in
                readCount += 1
                return Data()
            }
        }
        precondition(readCount == 0)
        for file in ["../" + id + ".md", id + ".MD", "other.md"] {
            rejected {
                try MarkdownRecoveryAdmission.check(file: file, digest: id) { _ in
                    readCount += 1
                    return original
                }
            }
        }
        rejected {
            try MarkdownRecoveryAdmission.check(file: "x.md", digest: "x") { _ in
                readCount += 1
                return original
            }
        }
        precondition(readCount == 0)
        try fm.removeItem(at: md)
        try fm.createSymbolicLink(at: md, withDestinationURL: incoming)
        rejected { try restore() }
        print("MARKDOWN_ARCHIVE_RECOVERY_ADMISSION_ONLY_OK")
    }
}
