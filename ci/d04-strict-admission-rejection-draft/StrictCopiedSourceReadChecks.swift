// Linux-only synthetic fixture. Does not exercise UIKit, scope or provider behavior.
import Foundation
import Glibc

@main
struct StrictCopiedSourceReadChecks {
    @MainActor static func main() throws {
        var template = Array((FileManager.default.temporaryDirectory.path + "/strictcapture.XXXXXX").utf8CString)
        guard let directory = template.withUnsafeMutableBufferPointer({ b -> String? in
            guard let base = b.baseAddress, let path = mkdtemp(base) else { return nil }
            return String(cString: path)
        }) else { fatalError("fixture-root") }
        let root = URL(fileURLWithPath: directory, isDirectory: true)
        defer { try? FileManager.default.removeItem(at: root) }
        let fm = FileManager.default
        let source = root.appendingPathComponent("copy", isDirectory: true)
        let nested = source.appendingPathComponent("picked", isDirectory: true)
        let pendingRoot = root.appendingPathComponent("pending-root", isDirectory: true)
        for d in [source, nested, pendingRoot] {
            guard d.path.withCString({ mkdir($0, 0o700) }) == 0 else { fatalError("mkdir") }
        }
        let bytes = Data([0x50, 0x4b, 0, 0xff, 0x0d, 0x0a])
        let a = nested.appendingPathComponent("safe.EPUB")
        try bytes.write(to: a)
        guard a.path.withCString({ chmod($0, 0o600) }) == 0 else { fatalError("chmod") }
        var count = 0
        func checked(_ result: Bool) { precondition(result); count += 1 }
        func rejects(_ url: URL, _ format: StrictCopiedSourceRead.Format = .epub, root override: URL? = nil) {
            do { _ = try StrictCopiedSourceRead.capture(url, format: format, trustedRoot: override ?? source)
                fatalError("unexpected capture")
            } catch StrictCopiedSourceRead.Failure.refused { count += 1 }
            catch { fatalError("unexpected error") }
        }
        let captured = try StrictCopiedSourceRead.capture(a, format: .epub, trustedRoot: source)
        let originalBefore = try Data(contentsOf: a)
        checked(captured == bytes && originalBefore == bytes)
        rejects(a, .docx)
        let empty = nested.appendingPathComponent("empty.epub")
        try Data().write(to: empty); rejects(empty)
        let outside = root.appendingPathComponent("outside.epub")
        try bytes.write(to: outside); rejects(outside)
        let sibling = root.appendingPathComponent("copy-sibling", isDirectory: true)
        guard sibling.path.withCString({ mkdir($0, 0o700) }) == 0 else { fatalError("mkdir") }
        let siblingFile = sibling.appendingPathComponent("file.epub")
        try bytes.write(to: siblingFile); rejects(siblingFile)
        let link = nested.appendingPathComponent("alias.epub")
        guard a.path.withCString({ from in link.path.withCString { symlink(from, $0) } }) == 0 else { fatalError("symlink") }
        rejects(link)
        let nestedAlias = source.appendingPathComponent("alias", isDirectory: true)
        guard nested.path.withCString({ from in nestedAlias.path.withCString { symlink(from, $0) } }) == 0 else { fatalError("symlink") }
        rejects(nestedAlias.appendingPathComponent("safe.EPUB"))
        let rootAlias = root.appendingPathComponent("alias-root", isDirectory: true)
        guard source.path.withCString({ from in rootAlias.path.withCString { symlink(from, $0) } }) == 0 else { fatalError("symlink") }
        rejects(rootAlias.appendingPathComponent("picked", isDirectory: true).appendingPathComponent("safe.EPUB"), root: rootAlias)
        let hard = nested.appendingPathComponent("hard.epub")
        guard a.path.withCString({ from in hard.path.withCString { Glibc.link(from, $0) } }) == 0 else { fatalError("link") }
        rejects(a); try fm.removeItem(at: hard)
        let fifo = nested.appendingPathComponent("pipe.epub")
        guard fifo.path.withCString({ mkfifo($0, 0o600) }) == 0 else { fatalError("fifo") }
        rejects(fifo)
        let big = nested.appendingPathComponent("big.docx")
        let fd = big.path.withCString { open($0, O_WRONLY | O_CREAT | O_EXCL, 0o600) }
        guard fd >= 0 else { fatalError("open") }
        let truncated = ftruncate(fd, off_t((8 << 20) + 1))
        _ = close(fd)
        guard truncated == 0 else { fatalError("truncate") }
        rejects(big, .docx)
        guard nested.path.withCString({ chmod($0, 0o770) }) == 0 else { fatalError("chmod") }
        rejects(a)
        guard nested.path.withCString({ chmod($0, 0o700) }) == 0 else { fatalError("chmod") }

        // Real existing synthetic pending store; independent from product authority.
        let stageParent = pendingRoot.path.withCString { open($0, O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC) }
        guard stageParent >= 0 else { fatalError("stage-parent") }
        defer { _ = close(stageParent) }
        let store = try PendingFixtureStore(ownedSyntheticParent: stageParent)
        let id = UUID()
        let ticket = try store.stage(request: id, format: .epub, bytes: captured)
        let originalAfter = try Data(contentsOf: a)
        checked(store.retainedObservation(ticket) && originalAfter == bytes)
        do { _ = try store.stage(request: id, format: .epub, bytes: captured); fatalError("duplicate") }
        catch PendingFixtureStore.Failure.refused { count += 1 }
        let collisionID = UUID()
        let collision = pendingRoot.appendingPathComponent("AdmissionPending").appendingPathComponent(collisionID.uuidString.lowercased() + ".epub")
        let unrelated = Data([7, 8, 9])
        try unrelated.write(to: collision)
        do { _ = try store.stage(request: collisionID, format: .epub, bytes: captured); fatalError("collision") }
        catch PendingFixtureStore.Failure.refused {
            let collidedBytes = try Data(contentsOf: collision)
            checked(collidedBytes == unrelated && store.retainedObservation(ticket))
        }
        guard count == 15 else { fatalError("case-count") }
        print("D04 STRICT COPY DESCRIPTOR SYNTHETIC OK 15")
    }
}
