import XCTest

@MainActor
final class FilesRejectedTXTTests: XCTestCase {
    private var stem = "OrbitHarbor"
    private let local = ["On My iPhone", "我的 iPhone", "我的iPhone"]
    private func mark(_ stage: String) {
        print("D09-TXT-REJECT", stage, Date().timeIntervalSince1970)
    }
    private func named(_ query: XCUIElementQuery, _ labels: [String]) -> XCUIElement {
        query.matching(NSPredicate(format: "label IN %@", labels as NSArray)).firstMatch
    }
    private func ready(_ item: XCUIElement, _ stage: String, timeout: TimeInterval = 25) {
        XCTAssertTrue(item.waitForExistence(timeout: timeout), stage + "-exists")
        XCTAssertTrue(item.wait(for: \.isHittable, toEqual: true, timeout: 15), stage + "-hittable")
        XCTAssertTrue(item.isEnabled, stage + "-enabled")
    }
    private func tap(_ item: XCUIElement, _ stage: String) {
        ready(item, stage)
        mark(stage)
        item.tap()
    }
    private func atRoot(_ host: XCUIApplication, timeout: TimeInterval) -> Bool {
        let bars = host.navigationBars
        let title = bars.matching(NSPredicate(format: "identifier IN %@ OR label IN %@",
                                              local as NSArray, local as NSArray)).firstMatch
        // The iOS 27.3 remote export sheet can surface its title and empty-state
        // message as static text without exposing a NavigationBar in the host.
        let labels = named(host.staticTexts, local + [
            "On My iPhone is Empty", "“我的 iPhone”为空", "我的 iPhone 为空"
        ])
        let deadline = ProcessInfo.processInfo.systemUptime + timeout
        repeat {
            if title.exists || named(bars.staticTexts, local).exists || labels.exists { return true }
            RunLoop.current.run(until: Date().addingTimeInterval(0.25))
        } while ProcessInfo.processInfo.systemUptime < deadline
        return false
    }
    private func root(_ host: XCUIApplication, _ stage: String) {
        // Allow the system export sheet to finish loading before navigating.
        if !atRoot(host, timeout: stage == "save" ? 18 : 5) {
            let location = host.cells.matching(NSPredicate(
                format: "label BEGINSWITH %@ OR label BEGINSWITH %@ OR label BEGINSWITH %@",
                local[0], local[1], local[2])).firstMatch
            if !location.exists {
                let browse = named(host.buttons, ["Browse", "浏览"])
                let tab = named(host.tabBars.buttons, ["Browse", "浏览"])
                if tab.exists && tab.isHittable { tap(tab, stage + "-browse-tab") }
                else if browse.exists && browse.isHittable { tap(browse, stage + "-browse") }
                else {
                    print("D09 picker hierarchy", stage, String(host.debugDescription.prefix(18_000)))
                    XCTFail(stage + "-system-picker controls inaccessible")
                    return
                }
            }
            if !atRoot(host, timeout: 1) {
                if location.waitForExistence(timeout: 4) { tap(location, stage + "-device") }
                else { tap(named(host.descendants(matching: .any), local), stage + "-location") }
            }
        }
        XCTAssertTrue(atRoot(host, timeout: 12), stage + " missing local root title")
        mark(stage + "-root")
    }
    private func hasNavigationTitle(_ host: XCUIApplication, _ labels: [String]) -> Bool {
        let bars = host.navigationBars
        let title = bars.matching(NSPredicate(format: "identifier IN %@ OR label IN %@",
                                               labels as NSArray, labels as NSArray)).firstMatch
        return title.exists || named(bars.staticTexts, labels).exists
    }

    // In the Browse/Locations overview, the On My iPhone location row can
    // expose the same static text as a real local root. A title or empty-state
    // label alone is therefore not readiness. Preserve the exact unique file
    // gate, and actually enter the local location from Browse when needed.
    private func readerRoot(_ host: XCUIApplication, _ stage: String) -> Bool {
        let began = ProcessInfo.processInfo.systemUptime
        let hardDeadline = began + 225  // original initial/navigation/file waits combined
        var deadline = began + 80
        var phase = "initial-load"
        var browsed = false
        var enteredLocation = false
        var beganFileWait = false
        var lastRootNavigation = false
        var lastBrowseNavigation = false
        var lastFileExists = false
        let items = document(host)
        let item = items.firstMatch
        let location = host.cells.matching(NSPredicate(
            format: "label BEGINSWITH %@ OR label BEGINSWITH %@ OR label BEGINSWITH %@",
            local[0], local[1], local[2])).firstMatch
        let locationButton = named(host.buttons, local)
        let browseLabels = ["Browse", "浏览"]
        let browse = named(host.buttons, browseLabels)
        let tab = named(host.tabBars.buttons, browseLabels)
        func actionable(_ element: XCUIElement) -> Bool {
            element.exists && element.isHittable && element.isEnabled
        }
        repeat {
            let localNavigation = hasNavigationTitle(host, local)
            let browseNavigation = hasNavigationTitle(host, browseLabels)
            // Remote Files can put the real root title in static text instead
            // of a NavigationBar. Only use that fallback outside a Browse
            // navigation header, and only with the exact actionable file.
            let rootCandidate = localNavigation || (!browseNavigation && atRoot(host, timeout: 0))
            let fileExists = rootCandidate && item.exists
            lastRootNavigation = localNavigation
            lastBrowseNavigation = browseNavigation
            lastFileExists = fileExists
            if fileExists {
                let matches = items.count
                if matches != 1 {
                    print("D09 picker hierarchy", stage, String(host.debugDescription.prefix(18_000)))
                    XCTFail(stage + "-duplicate-document: " + String(matches))
                    return false
                }
                if item.isHittable && item.isEnabled {
                    print("D09 picker root and exact file readiness", stage, phase,
                          ProcessInfo.processInfo.systemUptime - began)
                    mark(stage + "-root")
                    return true
                }
            }

            if localNavigation && !browseNavigation && !beganFileWait {
                // Local navigation was observed, not just a location row.
                // Preserve the original 60-second file loading budget once.
                beganFileWait = true
                phase = "local-file"
                deadline = ProcessInfo.processInfo.systemUptime + 60
                mark(stage + "-local-title")
            }

            // A visible actionable location row is navigation, not a document.
            // Do not tap it while inside the real local root waiting for a file.
            // Browse navigation permits it even if a stale root title exists.
            let mayNavigate = !localNavigation || browseNavigation
            if !fileExists && mayNavigate && !enteredLocation && actionable(location) {
                mark(stage + "-device")
                location.tap()
                enteredLocation = true
                phase = "location-transition"
                deadline = ProcessInfo.processInfo.systemUptime + 40
            } else if !fileExists && mayNavigate && !enteredLocation && actionable(locationButton) {
                mark(stage + "-location")
                locationButton.tap()
                enteredLocation = true
                phase = "location-transition"
                deadline = ProcessInfo.processInfo.systemUptime + 40
            } else if !fileExists && mayNavigate && !browsed && !enteredLocation {
                if actionable(tab) {
                    mark(stage + "-browse-tab")
                    tab.tap()
                    browsed = true
                    phase = "browse-transition"
                    deadline = ProcessInfo.processInfo.systemUptime + 45
                } else if actionable(browse) {
                    mark(stage + "-browse")
                    browse.tap()
                    browsed = true
                    phase = "browse-transition"
                    deadline = ProcessInfo.processInfo.systemUptime + 45
                }
            }
            RunLoop.current.run(until: Date().addingTimeInterval(0.25))
        } while ProcessInfo.processInfo.systemUptime < min(deadline, hardDeadline)
        print("D09 picker hierarchy", stage, String(host.debugDescription.prefix(18_000)))
        print("D09 picker timeout", stage, phase, ProcessInfo.processInfo.systemUptime - began,
              "local-navigation", lastRootNavigation, "browse-navigation", lastBrowseNavigation,
              "exact-file", lastFileExists, "entered-location", enteredLocation)
        XCTFail(stage + "-system-picker exact file not ready: " + phase)
        return false
    }

    private func document(_ host: XCUIApplication) -> XCUIElementQuery {
        // Exact basename, optional hidden extension and VoiceOver metadata.
        let exact: (String, String)
        switch stem {
        case "OrbitHarbor": exact = (#"^OrbitHarbor(\.txt)?([,，\n].*)?$"#, #"^OrbitHarbor(\.txt)?$"#)
        case "OrbitInvalidUTF8": exact = (#"^OrbitInvalidUTF8(\.txt)?([,，\n].*)?$"#, #"^OrbitInvalidUTF8(\.txt)?$"#)
        case "OrbitBlankTXT": exact = (#"^OrbitBlankTXT(\.txt)?([,，\n].*)?$"#, #"^OrbitBlankTXT(\.txt)?$"#)
        default:
            XCTFail("Unexpected fixture basename")
            exact = ("(?!)", "(?!)")
        }
        return host.cells.matching(NSPredicate(format: "label MATCHES %@ OR identifier MATCHES %@",
                                              exact.0, exact.1))
    }
    private func waitUntil(_ seconds: TimeInterval, _ condition: () -> Bool) -> Bool {
        let cutoff = ProcessInfo.processInfo.systemUptime + seconds
        repeat {
            if condition() { return true }
            RunLoop.current.run(until: Date().addingTimeInterval(0.2))
        } while ProcessInfo.processInfo.systemUptime < cutoff
        return false
    }
    private func select(_ host: XCUIApplication, _ stage: String, returned: XCUIElement) throws {
        guard readerRoot(host, stage) else { throw NSError(domain: "D09RejectPicker", code: 1) }
        let rows = document(host), item = rows.firstMatch
        ready(item, stage + "-document", timeout: 60)
        XCTAssertEqual(rows.count, 1)
        XCTAssertFalse(returned.exists, "Stale return element while picker is open")
        tap(item, stage + "-select")
        let confirm = named(host.buttons, ["Open", "打开", "Add", "添加", "Done", "完成"])
        var confirmed = false
        XCTAssertTrue(waitUntil(45) {
            if returned.exists && !item.exists { return true }
            if !confirmed && item.exists && confirm.exists && confirm.isHittable && confirm.isEnabled && confirm.identifier != "personal-close" {
                confirm.tap(); confirmed = true
            }
            return false
        }, "No exact picker return")
        XCTAssertTrue(item.waitForNonExistence(timeout: 10))
    }
    // Run separately on fresh leases; never reuse a failure message from another case.
    func testInvalidUTF8KeepsExistingBook() throws {
        try runRejection(kind: "invalid-utf8", stem: "OrbitInvalidUTF8", bundle: "com.jin.duoreject.invalid")
    }
    func testBlankTXTKeepsExistingBook() throws {
        try runRejection(kind: "blank", stem: "OrbitBlankTXT", bundle: "com.jin.duoreject.blank")
    }
    private func runRejection(kind: String, stem rejectedStem: String, bundle rejectedBundle: String) throws {
        continueAfterFailure = false
        XCUIDevice.shared.orientation = .portrait
        guard let session = ProcessInfo.processInfo.environment["D09_REJECT_SESSION"],
              let token = UUID(uuidString: session), token.uuidString == session else {
            throw NSError(domain: "D09RejectExternallyBoundSessionRequired", code: 1)
        }
        let folder = FileManager.default.urls(for: .documentDirectory, in: .userDomainMask)[0]
            .appendingPathComponent("d09-reject-" + session, isDirectory: true)
        try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: false)
        // This case has its own state contract. No ACK producer or old receipt is reused.
        func checkpoint(_ stage: String, result: String = "") throws {
            let nonce = UUID().uuidString
            let request = folder.appendingPathComponent(stage + ".request")
            let ack = folder.appendingPathComponent(stage + ".ack")
            XCTAssertFalse(FileManager.default.fileExists(atPath: ack.path))
            try JSONSerialization.data(withJSONObject: ["stage":stage,"session":session,"nonce":nonce,
                                                        "epoch":Date().timeIntervalSince1970, "result":result, "kind":kind],
                                       options: .sortedKeys).write(to: request, options: [.withoutOverwriting])
            guard waitUntil(75, { FileManager.default.fileExists(atPath: ack.path) }) else {
                throw NSError(domain: "D09RejectHostRequired", code: 2)
            }
            XCTAssertEqual(try Data(contentsOf: ack), Data(nonce.utf8))
            mark(stage)
        }
        func saveAndVerify(_ bundle: String, _ name: String) throws {
            stem = name
            let donor = XCUIApplication(bundleIdentifier: bundle)
            donor.launchEnvironment["D09_REJECT_SESSION"] = session
            donor.launch()
            tap(donor.buttons["courier-export"], "export-" + name)
            root(donor, "save")
            XCTAssertFalse(document(donor).firstMatch.exists, "Refuse overwriting local Files fixture")
            tap(named(donor.buttons, ["Save", "存储", "保存"]), "save-" + name)
            XCTAssertTrue(named(donor.staticTexts, ["saved"]).waitForExistence(timeout: 25))
            tap(donor.buttons["courier-check"], "reopen-" + name)
            try select(donor, "verify-" + name, returned: named(donor.staticTexts, ["bytes-confirmed"]))
            XCTAssertTrue(named(donor.staticTexts, ["bytes-confirmed"]).waitForExistence(timeout: 25))
        }
        try saveAndVerify("com.jin.duoreject.original", "OrbitHarbor")
        try saveAndVerify(rejectedBundle, rejectedStem)
        let app = XCUIApplication()
        app.launchEnvironment["D09_REJECT_SESSION"] = session
        app.launch()
        let gate = app.buttons["enter-library"]
        tap(gate, "actual-enter")
        XCTAssertTrue(gate.waitForNonExistence(timeout: 95))
        ready(app.buttons["volume-0"], "first-book", timeout: 60)
        tap(app.buttons["personal-shelf"], "inventory")
        ready(app.buttons["personal-close"], "inventory-open")
        let count = app.staticTexts["owned-count"]
        ready(count, "fresh-count")
        XCTAssertTrue(count.label.contains("藏书 0 册"))
        let owned = app.buttons["owned-OrbitHarbor"], localButton = app.buttons["collection-local"]
        XCTAssertFalse(owned.exists)
        stem = "OrbitHarbor"
        tap(localButton, "initial-local")
        XCTAssertTrue(app.buttons["personal-close"].waitForNonExistence(timeout: 15))
        try select(app, "original", returned: localButton)
        ready(owned, "initial-owned", timeout: 60)
        ready(count, "initial-count")
        XCTAssertTrue(count.label.contains("藏书 1 册"))
        XCTAssertFalse(app.buttons["owned-" + rejectedStem].exists)
        try checkpoint("first-import")

        // Real nondefault metadata and manual group before the rejection attempt.
        tap(app.buttons["move-OrbitHarbor"], "group-menu")
        tap(named(app.buttons, ["文学"]), "group-literature")
        ready(owned, "grouped")
        XCTAssertTrue(owned.label.contains("文学"))
        tap(app.buttons["move-OrbitHarbor"], "rename-menu")
        tap(named(app.buttons, ["修改书名"]), "rename")
        let field = app.alerts.textFields.firstMatch
        ready(field, "rename-field")
        XCTAssertEqual(field.value as? String, "OrbitHarbor")
        field.tap()
        field.typeText(String(repeating: XCUIKeyboardKey.delete.rawValue, count: "OrbitHarbor".count))
        let retained = "OrbitHarbor Retained"
        field.typeText(retained)
        XCTAssertEqual(field.value as? String, retained)
        tap(app.alerts.buttons["保存"], "rename-save")
        let kept = app.buttons["owned-" + retained]
        ready(kept, "renamed-owned")
        XCTAssertTrue(kept.label.contains("文学"))
        XCTAssertFalse(owned.exists)

        // Genuine paragraph-2 source and dwell; no seed, direct ID, or fake scroll.
        let quote = "木船绕过浅滩，驶向灯塔。"
        tap(app.buttons["passage-search"], "search")
        let query = app.textFields["passage-query"]
        tap(query, "query")
        query.typeText("木船绕过浅滩")
        XCTAssertEqual(query.value as? String, "木船绕过浅滩")
        query.typeText("\n")
        let hits = app.descendants(matching: .any).matching(NSPredicate(format: "identifier BEGINSWITH %@", "passage-hit-"))
        let hit = app.descendants(matching: .any)["passage-hit-1"].firstMatch
        ready(hit, "exact-hit", timeout: 60)
        XCTAssertEqual(hits.count, 1)
        XCTAssertFalse(app.staticTexts["passage-warning"].exists)
        XCTAssertFalse(app.descendants(matching: .any)["passage-pending"].firstMatch.exists)
        XCTAssertTrue(hit.label.contains(retained) && hit.label.contains("第 2 段"))
        tap(hit, "source-context")
        let original = app.staticTexts["passage-original-1"]
        ready(original, "source-original")
        XCTAssertEqual(original.label, quote)
        tap(app.buttons["passage-read"], "source-reader")
        XCTAssertTrue(original.waitForNonExistence(timeout: 45))
        let ink = app.staticTexts["owned-ink-1"], tools = app.buttons["owned-tools"]
        ready(ink, "reader-ink", timeout: 60)
        ready(tools, "reader-tools")
        XCTAssertEqual(ink.label, quote)
        XCTAssertEqual(tools.value as? String, retained)
        let scroll = app.scrollViews.firstMatch
        XCTAssertTrue(scroll.exists)
        XCTAssertGreaterThanOrEqual(scroll.frame.intersection(ink.frame).height, min(20, ink.frame.height))
        RunLoop.current.run(until: Date().addingTimeInterval(2))
        XCTAssertEqual(ink.label, quote)
        XCTAssertGreaterThanOrEqual(scroll.frame.intersection(ink.frame).height, min(20, ink.frame.height))
        tap(tools, "reader-tools-open")
        tap(app.buttons["owned-close"], "reader-return")
        tap(app.buttons["personal-shelf"], "inventory-reopen")
        ready(kept, "prior-owned")
        let failureText = "无法入馆，请核对文件格式、可用空间及是否有加密保护。"
        let failureMessage = app.staticTexts.matching(NSPredicate(format: "label == %@", failureText))
        XCTAssertFalse(failureMessage.firstMatch.exists, "Stale failure indication")
        try checkpoint("baseline")

        // Second actual picker targets the exact malformed or whitespace-only fixture.
        stem = rejectedStem
        tap(localButton, "reject-local")
        XCTAssertTrue(app.buttons["personal-close"].waitForNonExistence(timeout: 15))
        try select(app, "reject", returned: localButton)
        let message = failureMessage.firstMatch
        XCTAssertTrue(message.waitForExistence(timeout: 45), "No product import failure result")
        XCTAssertEqual(failureMessage.count, 1)
        ready(kept, "kept-book-after-rejection")
        ready(count, "rejection-count")
        XCTAssertTrue(count.label.contains("藏书 1 册"))
        XCTAssertEqual(app.buttons.matching(identifier: "owned-" + retained).count, 1)
        XCTAssertTrue(kept.label.contains("文学"))
        XCTAssertFalse(app.buttons["owned-" + rejectedStem].exists)
        XCTAssertFalse(owned.exists)
        try checkpoint("rejected", result: message.label)
        RunLoop.current.run(until: Date().addingTimeInterval(5))
        ready(kept, "kept-book-settled")
        ready(count, "settled-count")
        XCTAssertTrue(count.label.contains("藏书 1 册"))
        XCTAssertFalse(app.buttons["owned-" + rejectedStem].exists)
        try checkpoint("settled")
    }
}
