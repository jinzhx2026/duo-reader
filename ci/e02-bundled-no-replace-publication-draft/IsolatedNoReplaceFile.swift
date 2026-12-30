import Foundation
import Glibc

/// Linux-only, cooperating isolated fixture. No live App store, owner or CAS.
/// This helper offers no overwrite/update or migration API.
/// fsync return values are syscall acknowledgements, not power-loss proof.
final class IsolatedNoReplaceFile {
    enum Member: String { case legacy = "legacy.fixture", backup = "legacy.backup", envelope = "migration.envelope" }
    enum Presence { case absent, present }
    enum Fault: String, Error {
        case privateDirectory, invalidFile, oversized, readFailed, changed
        case createFailed, writeFailed, fileSyncFailed, destinationExists, linkFailed
        case postPublishUncertain
    }
    struct Identity: Equatable {
        fileprivate let device: UInt64
        fileprivate let inode: UInt64
    }
    struct Image: Equatable {
        let raw: Data
        fileprivate let identity: Identity
    }
    private struct Meta: Equatable {
        let identity: Identity
        let size: Int
    }
    private let directory: Int32
    private let name: String
    private let cap = 1 << 20
    private var uncertain = false

    init(path: String, member: Member) throws {
        name = member.rawValue
        let url = URL(fileURLWithPath: path).standardizedFileURL
        guard path.hasPrefix("/tmp/duo-record-file."), url.path == path,
              url.resolvingSymlinksInPath().path == path else { throw Fault.privateDirectory }
        let fd = Glibc.open(path, O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC)
        guard fd >= 0 else { throw Fault.privateDirectory }
        var held = stat(), visible = stat()
        guard fstat(fd, &held) == 0, lstat(path, &visible) == 0,
              (held.st_mode & mode_t(S_IFMT)) == mode_t(S_IFDIR),
              (visible.st_mode & mode_t(S_IFMT)) == mode_t(S_IFDIR),
              held.st_uid == geteuid(), visible.st_uid == geteuid(),
              (held.st_mode & mode_t(0o7777)) == mode_t(0o700),
              (visible.st_mode & mode_t(0o7777)) == mode_t(0o700),
              held.st_dev == visible.st_dev, held.st_ino == visible.st_ino
        else { _ = Glibc.close(fd); throw Fault.privateDirectory }
        directory = fd
    }
    deinit { _ = Glibc.close(directory) }

    private func checked(_ s: stat, links: UInt64 = 1) throws -> Meta {
        guard (s.st_mode & mode_t(S_IFMT)) == mode_t(S_IFREG),
              (s.st_mode & mode_t(0o7777)) == mode_t(0o600),
              s.st_uid == geteuid(), UInt64(s.st_nlink) == links else { throw Fault.invalidFile }
        guard s.st_size >= 0, s.st_size <= off_t(cap) else { throw Fault.oversized }
        return Meta(identity: Identity(device: UInt64(s.st_dev), inode: UInt64(s.st_ino)),
                    size: Int(s.st_size))
    }
    private func held(_ fd: Int32, links: UInt64 = 1) throws -> Meta {
        var s = stat()
        guard fstat(fd, &s) == 0 else { throw Fault.invalidFile }
        return try checked(s, links: links)
    }
    private func visible(_ member: String, links: UInt64 = 1) throws -> Meta {
        var s = stat()
        guard fstatat(directory, member, &s, AT_SYMLINK_NOFOLLOW) == 0
        else { throw Fault.invalidFile }
        return try checked(s, links: links)
    }

    func readCurrent() throws -> Image {
        guard !uncertain else { throw Fault.postPublishUncertain }
        return try readFile(name)
    }

    private func readFile(_ member: String) throws -> Image {
        let fd = Glibc.openat(directory, member, O_RDONLY | O_NOFOLLOW | O_CLOEXEC | O_NONBLOCK)
        guard fd >= 0 else { throw Fault.invalidFile }
        defer { _ = Glibc.close(fd) }
        let before = try held(fd)
        guard try visible(member) == before else { throw Fault.changed }
        var result = Data()
        var buffer = [UInt8](repeating: 0, count: 4096)
        while true {
            let amount = buffer.withUnsafeMutableBytes {
                Glibc.read(fd, $0.baseAddress!, $0.count)
            }
            if amount == 0 { break }
            if amount < 0 {
                if errno == EINTR { continue }
                throw Fault.readFailed
            }
            guard amount <= cap - result.count else { throw Fault.oversized }
            result.append(contentsOf: buffer.prefix(amount))
        }
        guard result.count == before.size, try held(fd) == before,
              try visible(member) == before else { throw Fault.changed }
        return Image(raw: result, identity: before.identity)
    }

    private func writeAll(_ fd: Int32, _ raw: Data) throws {
        guard !raw.isEmpty, raw.count <= cap else { throw Fault.oversized }
        try raw.withUnsafeBytes { buffer in
            var offset = 0
            while offset < buffer.count {
                let amount = Glibc.write(fd, buffer.baseAddress!.advanced(by: offset),
                                         buffer.count - offset)
                if amount < 0 && errno == EINTR { continue }
                guard amount > 0 else { throw Fault.writeFailed }
                offset += amount
            }
        }
    }

    // Fixture-only presence query; only ENOENT is absence. Invalid target is HOLD.
    func presence() throws -> Presence {
        guard !uncertain else { throw Fault.postPublishUncertain }
        var s = stat()
        let rc = fstatat(directory, name, &s, AT_SYMLINK_NOFOLLOW)
        if rc != 0 {
            if errno == ENOENT { return .absent }
            throw Fault.invalidFile
        }
        _ = try checked(s)
        return .present
    }

    // Actual Linux same-directory atomic no-replace publication. The temporary
    // second name is removed only after both names and held fd agree exactly.
    // This is not a crash/power-loss proof, nor the iOS production implementation.
    func publishNoReplace(_ raw: Data) throws -> Image {
        guard !uncertain else { throw Fault.postPublishUncertain }
        let temp = "record.tmp." + UUID().uuidString
        let fd = Glibc.openat(directory, temp,
            O_WRONLY | O_CREAT | O_EXCL | O_NOFOLLOW | O_CLOEXEC, mode_t(0o600))
        guard fd >= 0 else { throw Fault.createFailed }
        defer { _ = Glibc.close(fd) }
        let initial = try held(fd)
        var linkSucceeded = false
        defer {
            // Failed link never removes or changes destination. Only remove our
            // unpublished temporary name if identity is still exact.
            if !linkSucceeded, let candidate = try? visible(temp),
               candidate.identity == initial.identity {
                _ = unlinkat(directory, temp, 0)
            }
        }
        guard try visible(temp) == initial else { throw Fault.changed }
        try writeAll(fd, raw)
        guard fsync(fd) == 0 else { throw Fault.fileSyncFailed }
        let completed = try held(fd)
        let staged = try readFile(temp)
        guard completed.identity == initial.identity, completed.size == raw.count,
              staged.identity == initial.identity, staged.raw == raw,
              try visible(temp) == completed else { throw Fault.changed }
        // No preflight existence check can substitute for the atomic link.
        if linkat(directory, temp, directory, name, 0) != 0 {
            let code = errno
            if code == EEXIST { throw Fault.destinationExists }
            throw Fault.linkFailed
        }
        linkSucceeded = true
        // From here, never unlink destination or retry publication.
        var acknowledged = false
        defer { if !acknowledged { uncertain = true } }
        guard try held(fd, links: 2) == completed,
              try visible(temp, links: 2) == completed,
              try visible(name, links: 2) == completed
        else { throw Fault.postPublishUncertain }
        guard unlinkat(directory, temp, 0) == 0,
              try held(fd) == completed,
              try visible(name) == completed
        else { throw Fault.postPublishUncertain }
        var discarded = stat()
        guard fstatat(directory, temp, &discarded, AT_SYMLINK_NOFOLLOW) != 0,
              errno == ENOENT, fsync(directory) == 0
        else { throw Fault.postPublishUncertain }
        guard let result = try? readCurrent(), result.raw == raw,
              result.identity == initial.identity else { throw Fault.postPublishUncertain }
        acknowledged = true
        return result
    }
}
