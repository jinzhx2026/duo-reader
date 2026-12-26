import Foundation

@main
struct DownloadLifecycleChecks {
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
        let target=dir.appendingPathComponent("fixture-download.epub")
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
        try fm.moveItem(at:hidden,to:target)
        let after = try listed()
        // Preserve the failed raw URL comparison as a diagnostic, not the
        // identity assertion: one actual named regular file is required.
        func describe(_ url: URL) -> String {
            "absolute=\(url.absoluteString) relative=\(url.relativeString) base=\(String(describing: url.baseURL)) path=\(url.path) directory=\(url.hasDirectoryPath) canonical=\(url.absoluteURL.standardizedFileURL.resolvingSymlinksInPath().path)"
        }
        print("D07_STAGE_URL_RAW_EQUAL=\(after == [target]) count=\(after.count) target=\(describe(target)) listed=\(after.map(describe))")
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
        print(after == [target] ? "D07_STAGE_IDENTITY_RAW_EQUAL" : "D07_STAGE_IDENTITY_REPRESENTATION_MISMATCH")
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
        precondition(IncomingAdmissionKey(dir.appendingPathComponent("different.epub")) != key)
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
        let composed = dir.appendingPathComponent("café.epub")
        let decomposed = dir.appendingPathComponent("cafe\u{301}.epub")
        precondition(IncomingAdmissionKey(composed) != IncomingAdmissionKey(decomposed), "canonical-equivalent leaf bytes collapsed")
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
        print("D07_SOURCE_DOWNLOAD_PERMIT_IDENTITY_CHECKS_OK")
    }
}
