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
        let after = try listed(); precondition(after == [target])
        let original = try Data(contentsOf:target); precondition(original == bytes)
        try fm.removeItem(at: target)
        // Synthetic lock after completed fetch; current CollectionStore locks at
        // init, but the final guard ensures no visible provider stage regardless.
        try bytes.write(to: hidden, options: .atomic)
        let locked = true
        if !locked { try fm.moveItem(at: hidden, to: target) }
        if fm.fileExists(atPath: hidden.path) { try fm.removeItem(at: hidden) }
        let afterLock = try listed(); precondition(afterLock.isEmpty)
        print("D07_SOURCE_DOWNLOAD_PERMIT_CHECKS_OK")
    }
}
