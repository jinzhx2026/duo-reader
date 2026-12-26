import Foundation
import CryptoKit
import Darwin

// Candidate-only read-only verification of an already accepted owned original.
// A content hash proves identity, not parser or reading correctness.
enum ArchiveFileCheck {
    enum Failure: Error { case invalidIdentity, unavailable, invalidFile, changed }

    private static func canonicalSize(id: String, file: String) throws -> Int64 {
        guard id.utf8.count == 64, id.utf8.allSatisfy({
            (48...57).contains($0) || (97...102).contains($0)
        }) else { throw Failure.invalidIdentity }
        switch file {
        case id + ".txt", id + ".docx": return 8 << 20
        case id + ".epub", id + ".pdf": return 128 << 20
        default: throw Failure.invalidIdentity
        }
    }

    private static func regular(_ info: stat) -> Bool {
        (info.st_mode & mode_t(S_IFMT)) == mode_t(S_IFREG)
    }

    private static func same(_ a: stat, _ b: stat) -> Bool {
        regular(a) && regular(b) && a.st_dev == b.st_dev && a.st_ino == b.st_ino &&
            a.st_size == b.st_size &&
            a.st_mtimespec.tv_sec == b.st_mtimespec.tv_sec &&
            a.st_mtimespec.tv_nsec == b.st_mtimespec.tv_nsec &&
            a.st_ctimespec.tv_sec == b.st_ctimespec.tv_sec &&
            a.st_ctimespec.tv_nsec == b.st_ctimespec.tv_nsec
    }

    /// Caller must run outside the UI actor, then recheck catalog generation
    /// before committing restore. Never modifies or repairs stored bytes.
    static func verify(root: URL, id: String, file: String) throws {
        let maxSize = try canonicalSize(id: id, file: file)
        guard root.isFileURL else { throw Failure.invalidIdentity }
        let url = root.appendingPathComponent(file, isDirectory: false)
        let fd = url.withUnsafeFileSystemRepresentation { path -> Int32 in
            guard let path else { return -1 }
            return Darwin.open(path, O_RDONLY | O_NOFOLLOW | O_NONBLOCK | O_CLOEXEC)
        }
        guard fd >= 0 else { throw Failure.unavailable }
        defer { _ = Darwin.close(fd) }
        var before = stat()
        guard fstat(fd, &before) == 0, regular(before),
              before.st_size > 0, before.st_size <= maxSize else { throw Failure.invalidFile }
        var sha = SHA256(), buffer = [UInt8](repeating: 0, count: 256 * 1024)
        var total: Int64 = 0
        while true {
            let n = buffer.withUnsafeMutableBytes { raw in
                Darwin.read(fd, raw.baseAddress, raw.count)
            }
            if n < 0 && errno == EINTR { continue }
            guard n >= 0 else { throw Failure.unavailable }
            if n == 0 { break }
            total += Int64(n)
            guard total <= before.st_size && total <= maxSize else { throw Failure.changed }
            sha.update(data: Data(buffer.prefix(n)))
        }
        var after = stat(), atPath = stat()
        let rc = url.withUnsafeFileSystemRepresentation { path -> Int32 in
            guard let path else { return -1 }
            return lstat(path, &atPath)
        }
        guard total == before.st_size, fstat(fd, &after) == 0, rc == 0,
              same(before, after), same(before, atPath) else { throw Failure.changed }
        let actual = sha.finalize().map { String(format: "%02x", $0) }.joined()
        guard actual == id else { throw Failure.changed }
    }
}
