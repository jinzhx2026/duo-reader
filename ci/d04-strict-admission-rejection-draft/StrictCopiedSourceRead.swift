// Dormant decoder-side primitive, not authorization or a product entry.
import Foundation
#if canImport(Darwin)
import Darwin
#elseif canImport(Glibc)
import Glibc
#else
#error("Unsupported host")
#endif

// For later use only within the actual CollectionStore source file, after its
// consumed matching asCopy request/controller and fixed format are established.
// The primitive grants no permission and never accepts external provider paths.
enum StrictCopiedSourceRead {
    enum Failure: Error { case refused }
    enum Format: String {
        case epub, docx
        var cap: Int { self == .epub ? 128 << 20 : 8 << 20 }
    }
    private struct Identity: Equatable {
        let dev: dev_t
        let ino: ino_t
        init(_ s: stat) { dev = s.st_dev; ino = s.st_ino }
    }
    private struct Stamp: Equatable {
        let id: Identity
        let mode: mode_t
        let uid: uid_t
        let links: nlink_t
        let size: off_t
        let mt: Int64
        let mn: Int64
        let ct: Int64
        let cn: Int64
        init(_ s: stat) {
            id = Identity(s); mode = s.st_mode; uid = s.st_uid
            links = s.st_nlink; size = s.st_size
            #if canImport(Darwin)
            mt = Int64(s.st_mtimespec.tv_sec); mn = Int64(s.st_mtimespec.tv_nsec)
            ct = Int64(s.st_ctimespec.tv_sec); cn = Int64(s.st_ctimespec.tv_nsec)
            #else
            mt = Int64(s.st_mtim.tv_sec); mn = Int64(s.st_mtim.tv_nsec)
            ct = Int64(s.st_ctim.tv_sec); cn = Int64(s.st_ctim.tv_nsec)
            #endif
        }
    }
    private struct Directory {
        let fd: Int32
        let name: String
        let id: Identity
    }
    private static let dirFlags = O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC
    private static let leafFlags = O_RDONLY | O_NOFOLLOW | O_NONBLOCK | O_CLOEXEC

    private static func plainLocal(_ url: URL) -> Bool {
        url.isFileURL && (url.host == nil || url.host == "") &&
        url.user == nil && url.password == nil && url.port == nil &&
        url.query == nil && url.fragment == nil
    }
    private static func components(_ path: String, allowTrailingSlash: Bool) -> [String]? {
        guard path.utf8.first == 47, !path.utf8.contains(0) else { return nil }
        var p = path.split(separator: "/", omittingEmptySubsequences: false).map(String.init)
        guard p.first == "" else { return nil }
        p.removeFirst()
        if allowTrailingSlash && p.last == "" { p.removeLast() }
        guard !p.isEmpty, p.allSatisfy({ !$0.isEmpty && $0 != "." && $0 != ".." }) else { return nil }
        return p
    }
    private static func privateDirectory(_ s: stat) -> Bool {
        s.st_mode & mode_t(S_IFMT) == mode_t(S_IFDIR) &&
        s.st_mode & mode_t(0o022) == 0 && s.st_uid == getuid()
    }
    private static func localFile(_ s: stat, cap: Int) -> Bool {
        s.st_mode & mode_t(S_IFMT) == mode_t(S_IFREG) &&
        s.st_uid == getuid() && s.st_nlink == 1 &&
        s.st_mode & mode_t(0o022) == 0 &&
        s.st_size > 0 && s.st_size <= off_t(cap)
    }
    private static func readFD(_ fd: Int32, _ p: UnsafeMutableRawPointer?, _ count: Int) -> Int {
        #if canImport(Darwin)
        return Darwin.read(fd, p, count)
        #else
        return Glibc.read(fd, p, count)
        #endif
    }

    private static func route(_ selected: URL, format: Format, trustedRoot: URL) throws -> ([String], [String]) {
        guard plainLocal(selected), plainLocal(trustedRoot),
              selected.pathExtension.lowercased() == format.rawValue,
              let root = components(trustedRoot.path, allowTrailingSlash: true),
              let src = components(selected.path, allowTrailingSlash: false),
              src.count > root.count, src.count - root.count <= 16,
              zip(root, src).allSatisfy({ $0.0.utf8.elementsEqual($0.1.utf8) })
        else { throw Failure.refused }
        return (root, Array(src.dropFirst(root.count)))
    }

    // This portable primitive takes a trusted, already app-owned fixture/root.
    // Never supply the selected URL's parent as trustedRoot.
    // Source root ancestors come only from trusted system app tmp path; source
    // relative component traversal uses nofollow and independently named inode.
    static func capture(_ selected: URL, format: Format, trustedRoot: URL) throws -> Data {
        let (root, relative) = try route(selected, format: format, trustedRoot: trustedRoot)
        guard let leaf = relative.last else { throw Failure.refused }
        let rootPath = "/" + root.joined(separator: "/")
        let rootFD = rootPath.withCString { open($0, dirFlags) }
        guard rootFD >= 0 else { throw Failure.refused }
        var dirs = [Directory]()
        defer {
            for d in dirs.reversed() { _ = close(d.fd) }
            _ = close(rootFD)
        }
        var r = stat(), namedRoot = stat()
        guard fstat(rootFD, &r) == 0, privateDirectory(r),
              rootPath.withCString({ lstat($0, &namedRoot) }) == 0,
              privateDirectory(namedRoot), Identity(r) == Identity(namedRoot)
        else { throw Failure.refused }
        let rootID = Identity(r)
        var parent = rootFD
        for name in relative.dropLast() {
            let next = name.withCString { openat(parent, $0, dirFlags) }
            guard next >= 0 else { throw Failure.refused }
            var a = stat(), b = stat()
            guard fstat(next, &a) == 0, privateDirectory(a),
                  name.withCString({ fstatat(parent, $0, &b, AT_SYMLINK_NOFOLLOW) }) == 0,
                  privateDirectory(b), Identity(a) == Identity(b)
            else { _ = close(next); throw Failure.refused }
            dirs.append(Directory(fd: next, name: name, id: Identity(a)))
            parent = next
        }
        func chainCurrent() -> Bool {
            var a = stat(), b = stat()
            guard fstat(rootFD, &a) == 0, privateDirectory(a), Identity(a) == rootID,
                  rootPath.withCString({ lstat($0, &b) }) == 0,
                  privateDirectory(b), Identity(b) == rootID else { return false }
            var p = rootFD
            for d in dirs {
                guard fstat(d.fd, &a) == 0, privateDirectory(a), Identity(a) == d.id,
                      d.name.withCString({ fstatat(p, $0, &b, AT_SYMLINK_NOFOLLOW) }) == 0,
                      privateDirectory(b), Identity(b) == d.id else { return false }
                p = d.fd
            }
            return true
        }
        var pre = stat(), opened = stat()
        guard chainCurrent(),
              leaf.withCString({ fstatat(parent, $0, &pre, AT_SYMLINK_NOFOLLOW) }) == 0,
              localFile(pre, cap: format.cap) else { throw Failure.refused }
        let fd = leaf.withCString { openat(parent, $0, leafFlags) }
        guard fd >= 0 else { throw Failure.refused }
        defer { _ = close(fd) }
        guard fstat(fd, &opened) == 0, localFile(opened, cap: format.cap),
              Stamp(pre) == Stamp(opened) else { throw Failure.refused }
        let size = Int(opened.st_size)
        var data = Data()
        data.reserveCapacity(size)
        var buffer = [UInt8](repeating: 0, count: 65536)
        while data.count < size {
            let need = min(size - data.count, buffer.count)
            let n = buffer.withUnsafeMutableBytes { readFD(fd, $0.baseAddress, need) }
            // Fail closed on interruption; no unbounded retry.
            guard n > 0, n <= need else { throw Failure.refused }
            data.append(contentsOf: buffer.prefix(n))
        }
        let eof = buffer.withUnsafeMutableBytes { readFD(fd, $0.baseAddress, 1) }
        var post = stat(), named = stat()
        guard eof == 0, fstat(fd, &post) == 0,
              leaf.withCString({ fstatat(parent, $0, &named, AT_SYMLINK_NOFOLLOW) }) == 0,
              Stamp(opened) == Stamp(post), Stamp(opened) == Stamp(named),
              chainCurrent(), data.count == size else { throw Failure.refused }
        return data
    }

    #if os(iOS)
    // Call only after Store consumes the real asCopy delegate callback, on a
    // single owned worker for that request. No external-provider fallback.
    static func selectedCopy(_ selected: URL, format: Format) throws -> Data {
        let root = FileManager.default.temporaryDirectory
        _ = try route(selected, format: format, trustedRoot: root)
        let scoped = selected.startAccessingSecurityScopedResource()
        defer { if scoped { selected.stopAccessingSecurityScopedResource() } }
        return try capture(selected, format: format, trustedRoot: root)
    }
    #endif
}
