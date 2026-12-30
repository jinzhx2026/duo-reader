// Linux-only dormant synthetic helper; not application ownership or persistence.
import Foundation
import Glibc

@MainActor
final class PendingFixtureStore {
    enum Failure: Error { case refused }
    enum Format: String {
        case epub, docx
        var cap: Int { self == .epub ? 128 << 20 : 8 << 20 }
    }
    struct Ticket: Equatable {
        fileprivate let instance: UUID
        fileprivate let request: UUID
        fileprivate let leaf: String
    }
    private struct Identity: Equatable {
        let dev: UInt64
        let ino: UInt64
        init(_ s: stat) { dev = UInt64(s.st_dev); ino = UInt64(s.st_ino) }
    }
    private struct Stamp: Equatable {
        let identity: Identity
        let size: Int64
        let mode: UInt32
        let uid: UInt32
        let links: UInt64
        let mt: Int64
        let mn: Int64
        let ct: Int64
        let cn: Int64
        init(_ s: stat) {
            identity = Identity(s)
            size = Int64(s.st_size); mode = UInt32(s.st_mode)
            uid = UInt32(s.st_uid); links = UInt64(s.st_nlink)
            mt = Int64(s.st_mtim.tv_sec); mn = Int64(s.st_mtim.tv_nsec)
            ct = Int64(s.st_ctim.tv_sec); cn = Int64(s.st_ctim.tv_nsec)
        }
    }
    private struct Witness {
        let ticket: Ticket
        let bytes: Data
        let stamp: Stamp
    }
    private let instance = UUID()
    private let name = "AdmissionPending"
    private let parent: Int32
    private let dir: Int32
    private let parentIdentity: Identity
    private let childIdentity: Identity
    private var used = Set<UUID>()
    private var witnesses: [UUID: Witness] = [:]
    private static let dirFlags = O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC

    private static func privateDir(_ s: stat) -> Bool {
        s.st_mode & mode_t(S_IFMT) == mode_t(S_IFDIR)
            && s.st_mode & mode_t(0o777) == 0o700 && s.st_uid == getuid()
    }

    // Only the synthetic caller can supply its already opened private parent.
    // Open "." relative to that descriptor, then create an exclusive child.
    init(ownedSyntheticParent: Int32) throws {
        var initial = stat(), p = stat()
        guard fstat(ownedSyntheticParent, &initial) == 0, Self.privateDir(initial)
        else { throw Failure.refused }
        let parentCopy = ".".withCString { openat(ownedSyntheticParent, $0, Self.dirFlags) }
        guard parentCopy >= 0 else { throw Failure.refused }
        guard fstat(parentCopy, &p) == 0, Self.privateDir(p), Identity(initial) == Identity(p),
              "AdmissionPending".withCString({ mkdirat(parentCopy, $0, 0o700) }) == 0
        else { _ = Glibc.close(parentCopy); throw Failure.refused }
        let d = "AdmissionPending".withCString { openat(parentCopy, $0, Self.dirFlags) }
        guard d >= 0 else { _ = Glibc.close(parentCopy); throw Failure.refused }
        var live = stat(), named = stat()
        guard fstat(d, &live) == 0,
              "AdmissionPending".withCString({ fstatat(parentCopy, $0, &named, AT_SYMLINK_NOFOLLOW) }) == 0,
              Self.privateDir(live), Self.privateDir(named), Identity(live) == Identity(named)
        else { _ = Glibc.close(d); _ = Glibc.close(parentCopy); throw Failure.refused }
        parent = parentCopy; dir = d
        parentIdentity = Identity(p); childIdentity = Identity(live)
    }

    deinit { _ = Glibc.close(dir); _ = Glibc.close(parent) }

    private func currentDirectory() -> Bool {
        var p = stat(), a = stat(), b = stat()
        return fstat(parent, &p) == 0 && Self.privateDir(p) && Identity(p) == parentIdentity
            && fstat(dir, &a) == 0
            && name.withCString({ fstatat(parent, $0, &b, AT_SYMLINK_NOFOLLOW) }) == 0
            && Self.privateDir(a) && Self.privateDir(b)
            && Identity(a) == childIdentity && Identity(b) == childIdentity
    }

    private func verified(_ fd: Int32, _ leaf: String, _ expected: Data) -> Stamp? {
        var a = stat(), b = stat(), c = stat()
        guard currentDirectory(), fstat(fd, &a) == 0,
              a.st_mode & mode_t(S_IFMT) == mode_t(S_IFREG),
              a.st_mode & mode_t(0o777) == 0o600, a.st_uid == getuid(), a.st_nlink == 1,
              Int64(a.st_size) == Int64(expected.count), lseek(fd, 0, SEEK_SET) == 0
        else { return nil }
        var actual = Data(), buffer = [UInt8](repeating: 0, count: 65536)
        while true {
            let n = buffer.withUnsafeMutableBytes { Glibc.read(fd, $0.baseAddress, $0.count) }
            if n < 0 && errno == EINTR { continue }
            guard n >= 0 else { return nil }
            if n == 0 { break }
            guard n <= expected.count - actual.count else { return nil }
            actual.append(contentsOf: buffer.prefix(n))
        }
        guard actual == expected, fstat(fd, &b) == 0,
              leaf.withCString({ fstatat(dir, $0, &c, AT_SYMLINK_NOFOLLOW) }) == 0,
              Stamp(a) == Stamp(b), Stamp(a) == Stamp(c), currentDirectory()
        else { return nil }
        return Stamp(a)
    }

    // Failure consumes the synthetic request and leaves any created bytes held.
    // No cleanup/removal, auto-retry, catalog or generic scan.
    func stage(request: UUID, format: Format, bytes: Data) throws -> Ticket {
        guard used.insert(request).inserted, !bytes.isEmpty, bytes.count <= format.cap,
              currentDirectory() else { throw Failure.refused }
        let leaf = request.uuidString.lowercased() + "." + format.rawValue
        let fd = leaf.withCString {
            openat(dir, $0, O_RDWR | O_CREAT | O_EXCL | O_NOFOLLOW | O_NONBLOCK | O_CLOEXEC, 0o600)
        }
        guard fd >= 0 else { throw Failure.refused }
        defer { _ = Glibc.close(fd) }
        var n = 0
        try bytes.withUnsafeBytes { raw in
            guard let base = raw.baseAddress else { throw Failure.refused }
            while n < raw.count {
                let k = Glibc.write(fd, base.advanced(by: n), raw.count - n)
                if k < 0 && errno == EINTR { continue }
                guard k > 0 else { throw Failure.refused }
                n += k
            }
        }
        guard fsync(fd) == 0, let stamp = verified(fd, leaf, bytes) else { throw Failure.refused }
        let ticket = Ticket(instance: instance, request: request, leaf: leaf)
        witnesses[request] = Witness(ticket: ticket, bytes: bytes, stamp: stamp)
        return ticket
    }

    // This is an observed matching copy, not an authorization, receipt,
    // filesystem durability claim, or actual rejection parser result.
    func retainedObservation(_ ticket: Ticket) -> Bool {
        guard ticket.instance == instance, let known = witnesses[ticket.request],
              known.ticket == ticket, currentDirectory() else { return false }
        let fd = ticket.leaf.withCString { openat(dir, $0, O_RDONLY | O_NOFOLLOW | O_NONBLOCK | O_CLOEXEC) }
        guard fd >= 0 else { return false }
        defer { _ = Glibc.close(fd) }
        return verified(fd, ticket.leaf, known.bytes) == known.stamp
    }
}
