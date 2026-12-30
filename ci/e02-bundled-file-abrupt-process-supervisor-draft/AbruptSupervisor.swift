import Foundation
import Glibc
import Dispatch

// Linux-only orchestration for the exact harmless test-only fixture.
// The caller must apply and verify core=0 and file-size <= 1 MiB before invocation.
// No Foundation.Process, no group signals, no pid lookups or production paths.
private let binary = "/tmp/abrupt-fixture"
private let cap = 1 << 20
private enum Failure: Error { case blocked, timeout }
private func check(_ ok: Bool) throws { guard ok else { throw Failure.blocked } }

private struct Meta: Equatable {
    let device: UInt64
    let inode: UInt64
    let mode: UInt32
    let uid: UInt32
    let gid: UInt32
    let links: UInt64
    let size: Int64
    let msec: Int64
    let mnsec: Int64
    let csec: Int64
    let cnsec: Int64
    init(_ s: stat) {
        device = UInt64(s.st_dev); inode = UInt64(s.st_ino)
        mode = UInt32(s.st_mode); uid = UInt32(s.st_uid); gid = UInt32(s.st_gid)
        links = UInt64(s.st_nlink); size = Int64(s.st_size)
        msec = Int64(s.st_mtim.tv_sec); mnsec = Int64(s.st_mtim.tv_nsec)
        csec = Int64(s.st_ctim.tv_sec); cnsec = Int64(s.st_ctim.tv_nsec)
    }
    func identity(_ other: Meta) -> Bool {
        device == other.device && inode == other.inode && mode == other.mode && uid == other.uid
    }
}

private struct Member: Equatable { let meta: Meta; let raw: Data }

private func fdMeta(_ fd: Int32) throws -> Meta {
    var s = stat(); try check(fstat(fd, &s) == 0); return Meta(s)
}
private func pathMeta(_ path: String) throws -> Meta {
    var s = stat(); try check(lstat(path, &s) == 0); return Meta(s)
}
private func memberMeta(_ fd: Int32, _ name: String) throws -> Meta {
    var s = stat()
    try check(fstatat(fd, name, &s, AT_SYMLINK_NOFOLLOW) == 0)
    return Meta(s)
}
private func privateDir(_ prefix: String) throws -> String {
    var bytes = (prefix + ".XXXXXX").utf8CString
    let path = try bytes.withUnsafeMutableBufferPointer { buffer -> String in
        guard let p = Glibc.mkdtemp(buffer.baseAddress!) else { throw Failure.blocked }
        return String(cString: p)
    }
    return path
}
private func openDir(_ path: String) throws -> Int32 {
    let fd = Glibc.open(path, O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC)
    try check(fd >= 0)
    do {
        let held = try fdMeta(fd)
        try check(held.mode & UInt32(S_IFMT) == UInt32(S_IFDIR)
                  && held.mode & 0o7777 == 0o700 && held.uid == UInt32(geteuid()))
        try check(held == pathMeta(path))
        return fd
    } catch { _ = Glibc.close(fd); throw error }
}
private func names(_ dfd: Int32) throws -> [String] {
    let listingFD = Glibc.openat(dfd, ".", O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC)
    try check(listingFD >= 0)
    guard let dp = fdopendir(listingFD) else { _ = Glibc.close(listingFD); throw Failure.blocked }
    defer { _ = closedir(dp) }
    var out: [String] = []
    while true {
        errno = 0
        guard let entry = readdir(dp) else { try check(errno == 0); break }
        let name = try withUnsafeBytes(of: &entry.pointee.d_name) { bytes -> String in
            guard let end = bytes.firstIndex(of: 0),
                  let name = String(bytes: bytes.prefix(end), encoding: .utf8)
            else { throw Failure.blocked }
            return name
        }
        if name == "." || name == ".." { continue }
        try check(out.count < 2 && !out.contains(name))
        out.append(name)
    }
    return out.sorted()
}
private func readFD(_ fd: Int32, _ max: Int) throws -> Data {
    var output = Data()
    var buffer = [UInt8](repeating: 0, count: 4096)
    while true {
        let want = min(4096, max + 1 - output.count)
        try check(want > 0)
        let n = buffer.withUnsafeMutableBytes { Glibc.read(fd, $0.baseAddress!, want) }
        if n == 0 { return output }
        if n < 0 && errno == EINTR { continue }
        try check(n > 0 && n <= max - output.count)
        output.append(contentsOf: buffer.prefix(n))
    }
}
private func member(_ dir: Int32, _ name: String) throws -> Member {
    let fd = Glibc.openat(dir, name, O_RDONLY | O_NOFOLLOW | O_NONBLOCK | O_CLOEXEC)
    try check(fd >= 0)
    defer { _ = Glibc.close(fd) }
    let before = try fdMeta(fd)
    try check(before.mode & UInt32(S_IFMT) == UInt32(S_IFREG)
              && before.mode & 0o7777 == 0o600 && before.uid == UInt32(geteuid())
              && before.links == 1 && before.size > 0 && before.size <= Int64(cap))
    try check(before == memberMeta(dir, name))
    let bytes = try readFD(fd, cap)
    try check(Int64(bytes.count) == before.size)
    try check(before == fdMeta(fd))
    try check(before == memberMeta(dir, name))
    return Member(meta: before, raw: bytes)
}
private func canonicalTemp(_ name: String) -> Bool {
    let prefix = "record.tmp."
    guard name.hasPrefix(prefix), let u = UUID(uuidString: String(name.dropFirst(prefix.count)))
    else { return false }
    return name == prefix + u.uuidString
}
private struct Snapshot: Equatable {
    let dir: Meta
    let members: [String: Member]
    let temp: String?
}
private func snapshot(_ fd: Int32, _ path: String, _ staged: Bool) throws -> Snapshot {
    let dir = try fdMeta(fd)
    try check(dir == pathMeta(path))
    try check(dir.mode & 0o7777 == 0o700 && dir.uid == UInt32(geteuid()))
    let found = try names(fd)
    try check(found.count == (staged ? 2 : 1) && found.contains("record.json"))
    let temp = found.first { $0 != "record.json" }
    if staged { try check(temp.map(canonicalTemp) == true) } else { try check(temp == nil) }
    var items: [String: Member] = [:]
    for name in found { items[name] = try member(fd, name) }
    try check(found == names(fd))
    try check(dir == fdMeta(fd))
    try check(dir == pathMeta(path))
    return Snapshot(dir: dir, members: items, temp: temp)
}
private func cleanup(_ fd: Int32, _ path: String, _ snap: Snapshot) throws {
    try check(snap == snapshot(fd, path, snap.temp != nil))
    for (name, value) in snap.members {
        try check(value == member(fd, name))
        try check(unlinkat(fd, name, 0) == 0)
    }
    try check(try names(fd).isEmpty)
    try check(snap.dir.identity(fdMeta(fd)))
    try check(snap.dir.identity(pathMeta(path)))
    try check(rmdir(path) == 0)
}

// Anonymous private stdout/stderr files instead of pipes; no inter-process pipe
// deadlock or material leaking. Wrapper RLIMIT_FSIZE protects child disk writes.
private func anonymousLog(_ fd: Int32, _ name: String) throws -> Int32 {
    let f = Glibc.openat(fd, name, O_RDWR | O_CREAT | O_EXCL | O_NOFOLLOW | O_CLOEXEC, mode_t(0o600))
    try check(f > 2)
    do {
        let m = try fdMeta(f)
        try check(m.mode & UInt32(S_IFMT) == UInt32(S_IFREG) && m.mode & 0o7777 == 0o600
                  && m.uid == UInt32(geteuid()) && m.links == 1 && m.size == 0)
        try check(m == memberMeta(fd, name))
        try check(unlinkat(fd, name, 0) == 0)
        try check(try fdMeta(f).links == 0)
        return f
    } catch { _ = Glibc.close(f); throw error }
}
private func now() -> UInt64 { DispatchTime.now().uptimeNanoseconds }
private func waitExact(_ pid: pid_t) throws -> Int32 {
    let due = now() + 12_000_000_000
    var status: Int32 = 0
    while true {
        let result = waitpid(pid, &status, WNOHANG)
        if result == pid { return status }
        if result < 0 {
            if errno == EINTR && now() < due { continue }
            throw Failure.blocked
        }
        try check(result == 0)
        if now() >= due {
            // Only this directly spawned PID, just confirmed still our child
            // by waitpid==0; this process has no other child waiters. An exiting
            // unreaped child cannot recycle its PID. Timeout is never a pass.
            let killed = Glibc.kill(pid, SIGKILL)
            let killErrno = errno
            if killed != 0 && killErrno != ESRCH { throw Failure.blocked }
            let reapDue = now() + 3_000_000_000
            while now() < reapDue {
                let r = waitpid(pid, &status, WNOHANG)
                if r == pid { throw Failure.timeout }
                if r < 0 && errno != EINTR { throw Failure.blocked }
                _ = usleep(10_000)
            }
            throw Failure.timeout
        }
        _ = usleep(10_000)
    }
}
private func execute(_ args: [String], _ rc: Int32, _ marker: (pid_t) -> String, _ bin: Meta) throws -> pid_t {
    try check(bin == pathMeta(binary))
    let logs = try privateDir("/tmp/duo-abrupt-log")
    let ld = try openDir(logs); defer { _ = Glibc.close(ld) }
    let out = try anonymousLog(ld, "out"); defer { _ = Glibc.close(out) }
    let err = try anonymousLog(ld, "err"); defer { _ = Glibc.close(err) }
    try check(try names(ld).isEmpty)
    try check(try fdMeta(ld).identity(pathMeta(logs)))
    try check(rmdir(logs) == 0)
    let input = Glibc.open("/dev/null", O_RDONLY | O_CLOEXEC); try check(input > 2)
    defer { _ = Glibc.close(input) }
    var actions = posix_spawn_file_actions_t()
    try check(posix_spawn_file_actions_init(&actions) == 0)
    defer { _ = posix_spawn_file_actions_destroy(&actions) }
    for (from, to) in [(input, Int32(0)), (out, Int32(1)), (err, Int32(2))] {
        try check(posix_spawn_file_actions_adddup2(&actions, from, to) == 0)
        try check(posix_spawn_file_actions_addclose(&actions, from) == 0)
    }
    var argv = ([binary] + args).map { strdup($0) }
    defer { for p in argv { if let p = p { free(p) } } }
    try check(argv.allSatisfy { $0 != nil })
    argv.append(nil)
    var pid: pid_t = 0
    let spawnResult = argv.withUnsafeMutableBufferPointer { av in
        binary.withCString { path in
            posix_spawn(&pid, path, &actions, nil, av.baseAddress!, environ)
        }
    }
    try check(spawnResult == 0 && pid > 0)
    let status = try waitExact(pid)
    try check(status == (rc << 8))
    try check(bin == pathMeta(binary))
    let a = try fdMeta(out), b = try fdMeta(err)
    try check(a.links == 0 && b.links == 0 && a.uid == UInt32(geteuid())
              && b.uid == UInt32(geteuid()) && a.size > 0 && a.size < 512 && b.size == 0)
    try check(lseek(out, 0, SEEK_SET) == 0)
    try check(try readFD(out, 511) == Data(marker(pid).utf8))
    try check(a == fdMeta(out))
    try check(b == fdMeta(err))
    return pid
}

@main
private struct AbruptSupervisor {
    static func main() {
        do {
            try check(CommandLine.arguments.count == 1)
            try check(URL(fileURLWithPath: binary).resolvingSymlinksInPath().path == binary)
            let bin = try pathMeta(binary)
            try check(bin.mode & UInt32(S_IFMT) == UInt32(S_IFREG) && bin.links == 1
                      && bin.uid == UInt32(geteuid()) && bin.mode & 0o022 == 0 && bin.mode & 0o100 != 0)
            _ = umask(0o077)
            for (label, point) in [("GRACEFUL", 0), ("PRE_RENAME", 1), ("POST_RENAME_PRE_DIRSYNC", 2), ("POST_DIRSYNC_PRE_READBACK", 3)] {
                let path = try privateDir("/tmp/duo-record-file")
                let fd = try openDir(path); defer { _ = Glibc.close(fd) }
                let writer: pid_t
                if point == 0 {
                    writer = try execute(["writer", path], 0, {
                        "E02_FILE_PROCESS_WRITER_OK pid=\($0) fileSync=2 dirSync=2 rename=2\n"
                    }, bin)
                } else {
                    let modes = ["writer-pre", "writer-renamed", "writer-synced"]
                    writer = try execute([modes[point - 1], path], Int32(70 + point), {
                        "E02_ABRUPT_POINT_\(point) pid=\($0)\n"
                    }, bin)
                }
                let before = try snapshot(fd, path, point == 1)
                let reader: pid_t
                if point == 1 {
                    guard let temp = before.temp else { throw Failure.blocked }
                    reader = try execute(["reader-pre", path, String(writer), temp], 0, {
                        "E02_ABRUPT_PRE_READER_OK pid=\($0)\n"
                    }, bin)
                } else {
                    reader = try execute(["reader", path, String(writer)], 0, {
                        "E02_FILE_PROCESS_READER_OK pid=\($0)\n"
                    }, bin)
                }
                try check(reader != writer)
                try check(before == snapshot(fd, path, point == 1))
                try cleanup(fd, path, before)
                print("ABRUPT_CASE=\(label) RESULT=PASS DISTINCT_PROCESSES=YES MEMBERS_READONLY=YES")
            }
            print("ABRUPT_RECEIPT_OK CASES=4 POWER_LOSS=NOT_TESTED APP=NOT_RUN")
        } catch {
            print("ABRUPT_RUN_BLOCKED")
            Glibc.exit(1)
        }
    }
}
