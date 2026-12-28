import Foundation
import CryptoKit
import Darwin

// Candidate-only read-only verification of an already accepted owned original.
// A content hash proves identity, not parser or reading correctness.
enum ArchiveFileCheck {
    enum Failure: Error { case invalidIdentity, missing, unavailable, invalidFile, changed }
    struct Proof: Sendable {
        let id: String
        let file: String
        fileprivate let device: dev_t
        fileprivate let inode: UInt64
        fileprivate let size: Int64
        fileprivate let modified: Int
        fileprivate let modifiedNanos: Int
        fileprivate let changed: Int
        fileprivate let changedNanos: Int

        fileprivate init(id: String, file: String, info: stat) {
            self.id = id; self.file = file
            device = info.st_dev; inode = UInt64(info.st_ino); size = info.st_size
            modified = info.st_mtimespec.tv_sec; modifiedNanos = info.st_mtimespec.tv_nsec
            changed = info.st_ctimespec.tv_sec; changedNanos = info.st_ctimespec.tv_nsec
        }
        fileprivate func matches(_ info: stat) -> Bool {
            ArchiveFileCheck.regular(info) && device == info.st_dev && inode == UInt64(info.st_ino) &&
            size == info.st_size && modified == info.st_mtimespec.tv_sec && modifiedNanos == info.st_mtimespec.tv_nsec &&
            changed == info.st_ctimespec.tv_sec && changedNanos == info.st_ctimespec.tv_nsec
        }
    }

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
    @discardableResult static func verify(root: URL, id: String, file: String) throws -> Proof {
        guard root.isFileURL else { throw Failure.invalidIdentity }
        return try verifyURL(root.appendingPathComponent(file, isDirectory: false), id: id, file: file)
    }

    private static func verifyURL(_ url: URL, id: String, file: String) throws -> Proof {
        let maxSize = try canonicalSize(id: id, file: file)
        guard url.isFileURL else { throw Failure.invalidIdentity }
        let fd = url.withUnsafeFileSystemRepresentation { path -> Int32 in
            guard let path else { return -1 }
            return Darwin.open(path, O_RDONLY | O_NOFOLLOW | O_NONBLOCK | O_CLOEXEC)
        }
        guard fd >= 0 else {
            throw errno == ENOENT ? Failure.missing : Failure.unavailable
        }
        defer { _ = Darwin.close(fd) }
        var before = stat()
        guard fstat(fd, &before) == 0, regular(before),
              before.st_size > 0, before.st_size <= maxSize else { throw Failure.invalidFile }
        var sha = SHA256(), buffer = [UInt8](repeating: 0, count: 256 * 1024)
        var total: Int64 = 0
        while true {
            try Task.checkCancellation()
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
        return Proof(id: id, file: file, info: after)
    }

    // Cheap final descriptor/path-generation witness on the caller's actor;
    // does not repeat a potentially large SHA-256 scan.
    static func stillMatches(root: URL, proof: Proof) -> Bool {
        guard root.isFileURL, (try? canonicalSize(id: proof.id, file: proof.file)) != nil else { return false }
        return matchesURL(root.appendingPathComponent(proof.file, isDirectory: false), proof: proof)
    }

    // Duplicate admission must also prove the actual staged incoming path.
    // Never consume a different or subsequently replaced staged file.
    static func verifyIncoming(_ incoming: URL, id: String, file: String) throws -> Proof {
        guard incoming.isFileURL,
              incoming.pathExtension == URL(fileURLWithPath: file).pathExtension else { throw Failure.invalidIdentity }
        return try verifyURL(incoming, id: id, file: file)
    }

    static func stillMatchesIncoming(_ incoming: URL, proof: Proof) -> Bool {
        guard incoming.isFileURL, (try? canonicalSize(id: proof.id, file: proof.file)) != nil,
              incoming.pathExtension == URL(fileURLWithPath: proof.file).pathExtension else { return false }
        return matchesURL(incoming, proof: proof)
    }

    private static func matchesURL(_ path: URL, proof: Proof) -> Bool {
        var info = stat()
        return path.withUnsafeFileSystemRepresentation { raw in
            guard let raw else { return false }
            return lstat(raw, &info) == 0 && proof.matches(info)
        }
    }

    // Only for an exact duplicate import with a genuinely absent archived
    // original. Copy to a private stage, hash that stage, link without overwrite,
    // and verify the published identity. A corrupt or linked original is never
    // removed or replaced. Incoming copy is not consumed here.
    static func refillMissing(root: URL, id: String, file: String, incoming: URL) throws {
        _ = try canonicalSize(id: id, file: file)
        guard root.isFileURL, incoming.isFileURL,
              incoming.pathExtension == URL(fileURLWithPath: file).pathExtension else { throw Failure.invalidIdentity }
        let dest = root.appendingPathComponent(file, isDirectory: false)
        var info = stat()
        let missing = dest.withUnsafeFileSystemRepresentation { path -> Bool in
            guard let path else { return false }
            return lstat(path, &info) != 0 && errno == ENOENT
        }
        guard missing else { throw Failure.changed }
        // Guard the incoming descriptor before any copy and verify the staged
        // bytes after the copy to detect a changed source.
        _ = try verifyURL(incoming, id: id, file: file)
        let stageDir = root.appendingPathComponent(".archive-refill-" + UUID().uuidString, isDirectory: true)
        try FileManager.default.createDirectory(at: stageDir, withIntermediateDirectories: false,
                                                attributes: [.posixPermissions: 0o700])
        let stage = stageDir.appendingPathComponent("original", isDirectory: false)
        defer { try? FileManager.default.removeItem(at: stageDir) } // only our exclusive staging directory
        try FileManager.default.copyItem(at: incoming, to: stage)
        let verified = try verifyURL(stage, id: id, file: file)
        try Task.checkCancellation()
        var staged = stat()
        guard stage.withUnsafeFileSystemRepresentation({ path in
            guard let path else { return false }
            return lstat(path, &staged) == 0 && verified.matches(staged)
        }) else { throw Failure.changed }
        let rc = stage.withUnsafeFileSystemRepresentation { from -> Int32 in
            guard let from else { return -1 }
            return dest.withUnsafeFileSystemRepresentation { to -> Int32 in
                guard let to else { return -1 }
                return Darwin.link(from, to)
            }
        }
        guard rc == 0 else { throw Failure.changed }
        // Link changes ctime; verify published bytes again before reporting success.
        try verify(root: root, id: id, file: file)
    }
}
