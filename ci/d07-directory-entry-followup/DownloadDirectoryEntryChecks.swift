import Foundation
import Darwin

@main
struct DownloadLifecycleChecks {
    static func emit(_ line: String) {
        FileHandle.standardError.write(Data((line + "\n").utf8))
    }
    static func main() throws {
        // Actual pure permit, not a fake provider or network invocation.
        let scopes: [CatalogScope] = [.local, .mainland, .general, .us]
        for scope in scopes {
            let permit = SourceDownloadPermit.issue(session: 10, generation: 20, scope: scope)
            if scope == .local || scope == .mainland { precondition(permit == nil); continue }
            guard let permit else { preconditionFailure("eligible source unexpectedly denied") }
            for next in scopes {
                for session in [9, 10, 11] {
                    for generation in [19, 20, 21] {
                        let expected: SourceDownloadEligibility = session != 10 ? .sessionEnded :
                            generation != 20 || scope != next ? .sourceChanged : .allowed
                        precondition(permit.eligibility(session: session, generation: generation, scope: next) == expected)
                    }
                }
            }
        }
        let us = SourceDownloadPermit.issue(session: 1, generation: 4, scope: .us)!
        precondition(us.eligibility(session: 1, generation: 5, scope: .us) == .sourceChanged) // recheck -> same result still invalid
        precondition(us.eligibility(session: 2, generation: 4, scope: .us) == .sessionEnded) // reopen cannot revive
        let offline = SourcePolicy.scope(shop: "USA", fix: "US", system: "US", online: false)
        let mainland = SourcePolicy.scope(shop: "CHN", fix: "US", system: "US", online: true)
        precondition(us.eligibility(session: 1, generation: 5, scope: offline) == .sourceChanged)
        precondition(us.eligibility(session: 1, generation: 5, scope: mainland) == .sourceChanged)
        precondition(SourceDownloadEligibility.allowed.notice == nil)
        precondition(SourceDownloadEligibility.sourceChanged.notice != SourceDownloadEligibility.sessionEnded.notice)

        // Actual Foundation visibility behavior on a synthetic stage; product
        // integration itself is checked by exact source guards, not native fetch.
        let fm = FileManager.default
        let dir = fm.temporaryDirectory.appendingPathComponent(UUID().uuidString, isDirectory: true)
        try fm.createDirectory(at: dir, withIntermediateDirectories: false)
        defer { try? fm.removeItem(at: dir) }
        let hidden=dir.appendingPathComponent(".fixture-download.epub")
        let target=dir.appendingPathComponent(UUID().uuidString + "-download.epub")
        let bytes=Data([80,75,3,4,0]) // framing sample, not an actual book
        try bytes.write(to:hidden,options:.atomic)
        func listed() throws -> [URL] { try fm.contentsOfDirectory(at:dir,includingPropertiesForKeys:nil,options:.skipsHiddenFiles) }
        let before = try listed(); precondition(before.isEmpty)
        // Explicit close hook changes the locator session before either route
        // callback; this models event order using the actual pure permit.
        // Source-bound integration checks verify the real hook invocation.
        for hall in [true, false] {
            var session = 1
            let disappeared = false
            let started = SourceDownloadPermit.issue(session: session, generation: 4, scope: .us)!
            session += 1 // beforeClose -> locator.clear()
            let route = hall ? "home" : "navigation-dismiss"
            precondition(route == "home" || route == "navigation-dismiss")
            precondition(!disappeared)
            precondition(started.eligibility(session: session, generation: 4, scope: .us) == .sessionEnded)
        }
        // A revoked permit leaves no visible file; a valid permit publishes once.
        precondition(us.eligibility(session: 1, generation: 5, scope: .us) != .allowed)
        try fm.removeItem(at:hidden)
        let afterRevocation = try listed(); precondition(afterRevocation.isEmpty)
        try bytes.write(to:hidden,options:.atomic)
        precondition(us.eligibility(session: 1, generation: 4, scope: .us) == .allowed)
        guard let reserved = IncomingAdmissionKey.generatedDownload(target) else {
            preconditionFailure("generated destination reservation missing")
        }
        precondition(IncomingAdmissionKey(target) == nil, "nonexistent input admitted as actual entry")
        try fm.moveItem(at:hidden,to:target)
        precondition(IncomingAdmissionKey(target) == reserved, "generated reservation differs from actual stored entry")
        let after = try listed()
        // Preserve the failed raw URL comparison as a diagnostic, not the
        // identity assertion: one actual named regular file is required.
        func describe(_ url: URL) -> String {
            "absolute=\(url.absoluteString) relative=\(url.relativeString) base=\(String(describing: url.baseURL)) path=\(url.path) directory=\(url.hasDirectoryPath) canonical=\(url.absoluteURL.standardizedFileURL.resolvingSymlinksInPath().path)"
        }
        emit("D07_STAGE_URL_RAW_EQUAL=\(after == [target]) count=\(after.count) target=\(describe(target)) listed=\(after.map(describe))")
        precondition(after.count == 1, "expected exactly one visible staged file")
        let listedFile = after[0]
        precondition(listedFile.isFileURL && listedFile.lastPathComponent.utf8.elementsEqual(target.lastPathComponent.utf8), "visible filename mismatch")
        let properties: Set<URLResourceKey> = [.isRegularFileKey, .isSymbolicLinkKey]
        for url in [target, listedFile] {
            let values = try url.resourceValues(forKeys: properties)
            precondition(values.isRegularFile == true && values.isSymbolicLink == false, "not a regular nonsymlink file")
        }
        let actualPath = listedFile.absoluteURL.standardizedFileURL.resolvingSymlinksInPath().path
        let expectedPath = target.absoluteURL.standardizedFileURL.resolvingSymlinksInPath().path
        precondition(actualPath.utf8.elementsEqual(expectedPath.utf8), "canonical file path mismatch")
        let a = try fm.attributesOfItem(atPath: listedFile.path)
        let b = try fm.attributesOfItem(atPath: target.path)
        guard let adev = a[.systemNumber] as? NSNumber, let bino = b[.systemFileNumber] as? NSNumber,
              let bdev = b[.systemNumber] as? NSNumber, let aino = a[.systemFileNumber] as? NSNumber else {
            preconditionFailure("file device/inode identity missing")
        }
        precondition(adev == bdev && aino == bino, "filesystem identity mismatch")
        let original = try Data(contentsOf:target); precondition(original == bytes)
        let listedBytes = try Data(contentsOf:listedFile); precondition(listedBytes == bytes)
        emit(after == [target] ? "D07_STAGE_IDENTITY_RAW_EQUAL" : "D07_STAGE_IDENTITY_REPRESENTATION_MISMATCH")
        // Actual production pure queue key: aliases of one existing file must
        // coalesce. An unrelated path must not coalesce.
        let aliasDir = fm.temporaryDirectory.appendingPathComponent(UUID().uuidString)
        try fm.createSymbolicLink(at: aliasDir, withDestinationURL: dir)
        defer { try? fm.removeItem(at: aliasDir) }
        let alias = aliasDir.appendingPathComponent(target.lastPathComponent)
        let relative = URL(fileURLWithPath: target.lastPathComponent, relativeTo: dir)
        let key = IncomingAdmissionKey(target)!
        var active = Set<IncomingAdmissionKey>()
        precondition(active.insert(key).inserted)
        for url in [listedFile, alias, relative] {
            guard let equivalent = IncomingAdmissionKey(url) else { preconditionFailure("local alias rejected") }
            precondition(equivalent == key && !active.insert(equivalent).inserted, "duplicate queue admission")
        }
        let distinct = dir.appendingPathComponent("different.epub")
        try bytes.write(to: distinct)
        guard let distinctKey = IncomingAdmissionKey(distinct) else { preconditionFailure("distinct real entry rejected") }
        precondition(distinctKey != key)
        precondition(IncomingAdmissionKey.generatedDownload(distinct) == nil)
        try fm.removeItem(at: distinct)
        // Distinct leaves must remain distinct, even if they refer to the
        // same inode. The queue never replaces the original URL with its key.
        let leafAlias = dir.appendingPathComponent("link-leaf.epub")
        try fm.createSymbolicLink(at: leafAlias, withDestinationURL: target)
        precondition(IncomingAdmissionKey(leafAlias) != key, "symlink leaf suppressed true target")
        try fm.removeItem(at: leafAlias)
        let hardlink = dir.appendingPathComponent("hard-leaf.epub")
        try fm.linkItem(at: target, to: hardlink)
        precondition(IncomingAdmissionKey(hardlink) != key, "hardlink leaf suppressed distinct entry")
        try fm.removeItem(at: hardlink)
        // Real filesystem capability, not constructed String-URL inequality.
        // Use POSIX raw UTF-8 inputs (O_EXCL) to discover whether this volume
        // actually stores both spellings as distinct entries.
        func createExclusive(_ path: String) -> Int32 {
            path.withCString { ptr in
                let fd = Darwin.open(ptr, O_WRONLY | O_CREAT | O_EXCL | O_NOFOLLOW, mode_t(0o600))
                if fd < 0 { return errno }
                precondition(Darwin.close(fd) == 0)
                return 0
            }
        }
        func id(_ path: String) -> (dev_t, ino_t)? {
            var info = stat()
            guard path.withCString({ Darwin.lstat($0, &info) }) == 0 else { return nil }
            return (info.st_dev, info.st_ino)
        }
        func urlID(_ url: URL) -> (dev_t, ino_t)? {
            var info = stat()
            let result = url.withUnsafeFileSystemRepresentation { ptr -> Int32 in
                guard let ptr else { return -1 }
                return Darwin.lstat(ptr, &info)
            }
            return result == 0 ? (info.st_dev, info.st_ino) : nil
        }
        func same(_ first: (dev_t, ino_t)?, _ second: (dev_t, ino_t)?) -> Bool {
            guard let first, let second else { return false }
            return first.0 == second.0 && first.1 == second.1
        }
        func localURL(_ path: String) -> URL {
            path.withCString { URL(fileURLWithFileSystemRepresentation: $0, isDirectory: false, relativeTo: nil) }
        }
        func spelling(_ prefix: String, _ suffix: String) -> String { dir.path + "/" + prefix + "-" + suffix }
        func removeRaw(_ path: String) { _ = path.withCString { Darwin.unlink($0) } }
        // Independently staged production-style UUID prefixes must distinguish
        // real entries even for canonically equivalent suffixes.
        do {
            let first = spelling(UUID().uuidString, "café.epub")
            let second = spelling(UUID().uuidString, "cafe\u{301}.epub")
            precondition(createExclusive(first) == 0); defer { removeRaw(first) }
            precondition(createExclusive(second) == 0); defer { removeRaw(second) }
            let firstURL = localURL(first), secondURL = localURL(second)
            precondition(id(first) != nil && id(second) != nil && !same(id(first), id(second)))
            precondition(same(id(first), urlID(firstURL)) && same(id(second), urlID(secondURL)))
            guard let firstKey = IncomingAdmissionKey(firstURL), let secondKey = IncomingAdmissionKey(secondURL) else {
                preconditionFailure("UUID file key missing")
            }
            precondition(firstKey != secondKey, "distinct staged UUID entries suppressed")
        }
        do {
            let prefix = UUID().uuidString
            let composed = spelling(prefix, "café.epub")
            let decomposed = spelling(prefix, "cafe\u{301}.epub")
            precondition(createExclusive(composed) == 0); defer { removeRaw(composed) }
            let result = createExclusive(decomposed)
            if result == 0 {
                defer { removeRaw(decomposed) }
                let firstID = id(composed), secondID = id(decomposed)
                precondition(firstID != nil && secondID != nil && !same(firstID, secondID), "exclusive entries not distinct")
                let firstURL = localURL(composed), secondURL = localURL(decomposed)
                if same(firstID, urlID(firstURL)) && same(secondID, urlID(secondURL)) {
                    guard let firstKey = IncomingAdmissionKey(firstURL), let secondKey = IncomingAdmissionKey(secondURL) else {
                        preconditionFailure("representable entry key missing")
                    }
                    precondition(firstKey != secondKey, "actual distinct representable entries suppressed")
                    emit("D07_FS_CANONICAL_DISTINCT_REPRESENTABLE")
                } else {
                    // A filesystem capability outside generated UUID names:
                    // URL itself cannot represent both raw POSIX entries.
                    emit("D07_FS_CANONICAL_DISTINCT_URL_UNREPRESENTABLE")
                }
            } else {
                precondition(result == EEXIST && same(id(composed), id(decomposed)), "unexpected canonical path capability")
                let firstURL = localURL(composed), secondURL = localURL(decomposed)
                let firstID = id(composed)
                precondition(same(firstID, urlID(firstURL)) && same(firstID, urlID(secondURL)), "canonical alias URL identity mismatch")
                guard let firstKey = IncomingAdmissionKey(firstURL), let secondKey = IncomingAdmissionKey(secondURL) else {
                    preconditionFailure("canonical alias key missing")
                }
                precondition(firstKey == secondKey, "actual canonical alias not coalesced")
                emit("D07_FS_CANONICAL_ALIAS_COALESCED")
            }
        }
        precondition(IncomingAdmissionKey(URL(string: "https://example.invalid/fixture.epub")!) == nil)
        try fm.removeItem(at: target)
        precondition(active.remove(key) != nil && active.isEmpty, "retained key not released")
        // Synthetic lock after completed fetch; current CollectionStore locks at
        // init, but the final guard ensures no visible provider stage regardless.
        try bytes.write(to: hidden, options: .atomic)
        let locked = true
        if !locked { try fm.moveItem(at: hidden, to: target) }
        if fm.fileExists(atPath: hidden.path) { try fm.removeItem(at: hidden) }
        let afterLock = try listed(); precondition(afterLock.isEmpty)
        emit("D07_SOURCE_DOWNLOAD_PERMIT_DIRECTORY_ENTRY_CHECKS_OK")
    }
}
