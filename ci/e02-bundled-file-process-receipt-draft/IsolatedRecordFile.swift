import Foundation
import Glibc

/// Linux-only, cooperating isolated fixture. No live App store, owner or CAS.
/// An atomic same-directory rename is not an atomic compare-and-swap.
/// fsync return values are syscall acknowledgements, not power-loss proof.
final class IsolatedRecordFile {
    enum Fault: String, Error {
        case privateDirectory, invalidFile, oversized, readFailed, changed
        case createFailed, writeFailed, fileSyncFailed, renameFailed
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
    private let name = "record.json"
    private let cap = 1 << 20
    private var uncertain = false

    init(path: String) throws {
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

    private func checked(_ s: stat) throws -> Meta {
        guard (s.st_mode & mode_t(S_IFMT)) == mode_t(S_IFREG),
              (s.st_mode & mode_t(0o7777)) == mode_t(0o600),
              s.st_uid == geteuid(), s.st_nlink == 1 else { throw Fault.invalidFile }
        guard s.st_size >= 0, s.st_size <= off_t(cap) else { throw Fault.oversized }
        return Meta(identity: Identity(device: UInt64(s.st_dev), inode: UInt64(s.st_ino)),
                    size: Int(s.st_size))
    }
    private func held(_ fd: Int32) throws -> Meta {
        var s = stat()
        guard fstat(fd, &s) == 0 else { throw Fault.invalidFile }
        return try checked(s)
    }
    private func visible(_ member: String) throws -> Meta {
        var s = stat()
        guard fstatat(directory, member, &s, AT_SYMLINK_NOFOLLOW) == 0
        else { throw Fault.invalidFile }
        return try checked(s)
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

    // Test setup only: exclusive create in fresh fixture directory. Existing
    // member, symlink or foreign file is never overwritten during seeding.
    func seedFixture(_ raw: Data) throws -> Image {
        guard !uncertain else { throw Fault.postPublishUncertain }
        let fd = Glibc.openat(directory, name,
            O_WRONLY | O_CREAT | O_EXCL | O_NOFOLLOW | O_CLOEXEC, mode_t(0o600))
        guard fd >= 0 else { throw Fault.createFailed }
        defer { _ = Glibc.close(fd) }
        var complete = false
        defer { if !complete { uncertain = true } }
        let initial = try held(fd)
        guard try visible(name) == initial else { throw Fault.changed }
        try writeAll(fd, raw)
        guard fsync(fd) == 0 else { throw Fault.fileSyncFailed }
        guard fsync(directory) == 0 else { throw Fault.postPublishUncertain }
        guard let result = try? readCurrent(), result.raw == raw, result.identity == initial.identity
        else { throw Fault.postPublishUncertain }
        complete = true
        return result
    }

    // Cooperating sequential writer: compare both raw bytes and identity
    // immediately before atomic name publication. No external-writer CAS.
    func publish(expected: Image, replacement: Data) throws -> Image {
        guard try readCurrent() == expected, replacement != expected.raw
        else { throw Fault.changed }
        let temp = "record.tmp." + UUID().uuidString
        let fd = Glibc.openat(directory, temp,
            O_WRONLY | O_CREAT | O_EXCL | O_NOFOLLOW | O_CLOEXEC, mode_t(0o600))
        guard fd >= 0 else { throw Fault.createFailed }
        defer { _ = Glibc.close(fd) }
        let initial = try held(fd)
        var published = false
        defer {
            // Only an unpublished temp with our exact identity is cleaned.
            if !published, let candidate = try? visible(temp),
               candidate.identity == initial.identity {
                _ = unlinkat(directory, temp, 0)
            }
        }
        guard try visible(temp) == initial else { throw Fault.changed }
        try writeAll(fd, replacement)
        guard fsync(fd) == 0 else { throw Fault.fileSyncFailed }
        let completed = try held(fd)
        let staged = try readFile(temp)
        guard completed.identity == initial.identity, completed.size == replacement.count,
              staged.identity == initial.identity, staged.raw == replacement,
              try visible(temp) == completed, try readCurrent() == expected,
              try visible(temp) == completed else { throw Fault.changed }
        guard renameat(directory, temp, directory, name) == 0 else { throw Fault.renameFailed }
        published = true
        // Publication happened. Any uncertainty after this point must not
        // roll back data, retry rename or silently report an unchanged file.
        guard fsync(directory) == 0 else {
            uncertain = true
            throw Fault.postPublishUncertain
        }
        guard let result = try? readCurrent(), result.raw == replacement,
              result.identity == initial.identity else {
            uncertain = true
            throw Fault.postPublishUncertain
        }
        return result
    }
}
