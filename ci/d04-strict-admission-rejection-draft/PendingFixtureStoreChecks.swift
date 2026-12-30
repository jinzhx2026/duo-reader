import Foundation
import Glibc

@main
struct PendingFixtureStoreChecks {
    @MainActor static func main() throws {
        func need(_ ok: Bool) { if !ok { fatalError("synthetic descriptor fixture") } }
        func refuses(_ action: () throws -> Void) {
            do { try action(); fatalError("unexpected admission") } catch PendingFixtureStore.Failure.refused {} catch { fatalError("unexpected fixture error") }
        }
        var template = Array((NSTemporaryDirectory() + "duo-pending-XXXXXX").utf8CString)
        let path = template.withUnsafeMutableBufferPointer { b -> String? in
            guard let base = b.baseAddress, let p = mkdtemp(base) else { return nil }
            return String(cString: p)
        }
        guard let path else { throw PendingFixtureStore.Failure.refused }
        let rootURL = URL(fileURLWithPath: path, isDirectory: true)
        defer { try? FileManager.default.removeItem(at: rootURL) }
        let parent = path.withCString { open($0, O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC) }
        need(parent >= 0)
        defer { _ = Glibc.close(parent) }
        let store = try PendingFixtureStore(ownedSyntheticParent: parent)
        refuses { _ = try PendingFixtureStore(ownedSyntheticParent: parent) }
        let child = "AdmissionPending".withCString { openat(parent, $0, O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC) }
        need(child >= 0)
        defer { _ = Glibc.close(child) }
        let bytes = Data("synthetic exact staged bytes".utf8)
        let request = UUID()
        let leaf = request.uuidString.lowercased() + ".epub"
        let ticket = try store.stage(request: request, format: .epub, bytes: bytes)
        need(store.retainedObservation(ticket))
        let url = rootURL.appendingPathComponent("AdmissionPending").appendingPathComponent(leaf)
        let initial = try Data(contentsOf: url)
        need(initial == bytes)
        refuses { _ = try store.stage(request: request, format: .epub, bytes: bytes) }

        let collision = UUID()
        let collisionLeaf = collision.uuidString.lowercased() + ".docx"
        let collisionURL = rootURL.appendingPathComponent("AdmissionPending").appendingPathComponent(collisionLeaf)
        func create(_ file: String, _ data: Data) {
            let fd = file.withCString { openat(child, $0, O_WRONLY | O_CREAT | O_EXCL | O_NOFOLLOW | O_CLOEXEC, 0o600) }
            need(fd >= 0)
            defer { _ = Glibc.close(fd) }
            // Only tiny fixed synthetic bytes; fail fixture if partial write.
            need(data.withUnsafeBytes { Glibc.write(fd, $0.baseAddress, $0.count) } == data.count)
        }
        create(collisionLeaf, bytes)
        refuses { _ = try store.stage(request: collision, format: .docx, bytes: Data("different".utf8)) }
        refuses { _ = try store.stage(request: collision, format: .docx, bytes: bytes) }
        let collisionRead = try Data(contentsOf: collisionURL)
        need(collisionRead == bytes)

        need("OtherOwner".withCString { mkdirat(parent, $0, 0o700) } == 0)
        let otherFD = "OtherOwner".withCString { openat(parent, $0, O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC) }
        need(otherFD >= 0)
        defer { _ = Glibc.close(otherFD) }
        let other = try PendingFixtureStore(ownedSyntheticParent: otherFD)
        let otherTicket = try other.stage(request: UUID(), format: .docx, bytes: bytes)
        need(other.retainedObservation(otherTicket) && !store.retainedObservation(otherTicket))

        need(leaf.withCString { a in "preserved.old".withCString { b in renameat(child,a,child,b) } } == 0)
        create(leaf, bytes)
        need(!store.retainedObservation(ticket))
        let replacement = try Data(contentsOf: url)
        let preserved = try Data(contentsOf: rootURL.appendingPathComponent("AdmissionPending/preserved.old"))
        need(replacement == bytes && preserved == bytes)

        let second = UUID(), secondLeaf = second.uuidString.lowercased() + ".docx"
        let secondTicket = try store.stage(request: second, format: .docx, bytes: bytes)
        need(store.retainedObservation(secondTicket))
        need(secondLeaf.withCString { a in "preserved-second.old".withCString { b in renameat(child,a,child,b) } } == 0)
        need("preserved-second.old".withCString { a in secondLeaf.withCString { b in symlinkat(a,child,b) } } == 0)
        need(!store.retainedObservation(secondTicket))
        var symlink = stat()
        need(secondLeaf.withCString { fstatat(child,$0,&symlink,AT_SYMLINK_NOFOLLOW) } == 0
             && symlink.st_mode & mode_t(S_IFMT) == mode_t(S_IFLNK))
        let tooLarge = UUID(), tooLargeLeaf = tooLarge.uuidString.lowercased() + ".docx"
        refuses { _ = try store.stage(request: tooLarge, format: .docx, bytes: Data(count: (8 << 20) + 1)) }
        var absent = stat()
        need(tooLargeLeaf.withCString { fstatat(child,$0,&absent,AT_SYMLINK_NOFOLLOW) } != 0 && errno == ENOENT)
        refuses { _ = try store.stage(request: tooLarge, format: .docx, bytes: bytes) }

        let finalTicket = try store.stage(request: UUID(), format: .epub, bytes: bytes)
        need(store.retainedObservation(finalTicket))
        // Prove the held child descriptor is not adopted by name after replacement.
        need("AdmissionPending".withCString { a in "AdmissionPending-old".withCString { b in renameat(parent,a,parent,b) } } == 0)
        need("AdmissionPending".withCString { mkdirat(parent,$0,0o700) } == 0)
        need(!store.retainedObservation(finalTicket))
        refuses { _ = try store.stage(request: UUID(), format: .epub, bytes: bytes) }
        print("D04 SWIFT SYNTHETIC PENDING STORE FIXTURE OK")
    }
}
