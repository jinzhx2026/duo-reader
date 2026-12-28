import XCTest

@MainActor
final class FilesNonemptyCancelTests: XCTestCase {
    private let local = ["On My iPhone", "我的 iPhone", "我的iPhone"]
    private func mark(_ stage: String) {
        print("D09-NONEMPTY-CANCEL", stage, Date().timeIntervalSince1970)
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
        host.cells.matching(NSPredicate(format: "label MATCHES %@ OR identifier MATCHES %@",
            #"^OrbitHarbor(\.txt)?([,，\n].*)?$"#, #"^OrbitHarbor(\.txt)?$"#))
    }
    func testExportThenCancelTwicePreservesCatalog() throws {
        continueAfterFailure = false
        let dir = FileManager.default.urls(for: .documentDirectory, in: .userDomainMask)[0]
            .appendingPathComponent("phone-layout-" + UUID().uuidString, isDirectory: true)
        try FileManager.default.createDirectory(at: dir, withIntermediateDirectories: true)
        func signal(_ clip: String, _ phase: String) throws {
            let file = dir.appendingPathComponent(clip + "." + phase)
            try Data(String(Date().timeIntervalSince1970).utf8).write(to: file, options: .atomic)
            let limit = ProcessInfo.processInfo.systemUptime + 55
            while !FileManager.default.fileExists(atPath: file.appendingPathExtension("ack").path) {
                if ProcessInfo.processInfo.systemUptime > limit { throw NSError(domain: "D09Recorder", code: 1) }
                RunLoop.current.run(until: Date().addingTimeInterval(0.1))
            }
        }
        let stateDir = dir.deletingLastPathComponent()
            .appendingPathComponent("d09-nonempty-cancel-" + UUID().uuidString, isDirectory: true)
        try FileManager.default.createDirectory(at: stateDir, withIntermediateDirectories: false)
        func checkpoint(_ stage: String) throws {
            let nonce = UUID().uuidString
            let request = stateDir.appendingPathComponent(stage + ".json")
            let payload = try JSONSerialization.data(withJSONObject: [
                "stage": stage, "nonce": nonce, "epoch": Date().timeIntervalSince1970
            ], options: [.sortedKeys])
            try payload.write(to: request, options: [.withoutOverwriting])
            let ack = request.appendingPathExtension("ack")
            let limit = ProcessInfo.processInfo.systemUptime + 75
            while !FileManager.default.fileExists(atPath: ack.path) {
                if ProcessInfo.processInfo.systemUptime > limit { throw NSError(domain: "D09NonemptyState", code: 1) }
                RunLoop.current.run(until: Date().addingTimeInterval(0.1))
            }
            XCTAssertEqual(try Data(contentsOf: ack), Data(nonce.utf8), "Exact checkpoint acknowledgment")
            mark(stage)
        }
        XCUIDevice.shared.orientation = .portrait
        let donor = XCUIApplication(bundleIdentifier: "com.jin.orbitcourier")
        donor.launch()
        ready(donor.buttons["courier-export"], "donor")
        try signal("01-export", "start")
        tap(donor.buttons["courier-export"], "export")
        root(donor, "save")
        XCTAssertFalse(document(donor).firstMatch.exists, "Refuse overwrite")
        tap(named(donor.buttons, ["Save", "存储", "保存"]), "save")
        let saved = named(donor.staticTexts, ["saved"])
        XCTAssertTrue(saved.waitForExistence(timeout: 25), "Missing export callback")
        // Product selection and exact catalog bytes are checked separately.
        try signal("01-export", "end")

        let reader = XCUIApplication()
        XCUIDevice.shared.orientation = .portrait
        try signal("02-import", "start")
        reader.launch()
        let gate = reader.buttons["enter-library"]
        XCTAssertTrue(gate.waitForExistence(timeout: 60))
        mark("enter")
        reader.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.5)).tap()
        XCTAssertTrue(gate.waitForNonExistence(timeout: 95))
        XCTAssertEqual(reader.state, .runningForeground)
        ready(reader.buttons["volume-0"], "first-book", timeout: 60)
        tap(reader.buttons["personal-shelf"], "inventory")
        ready(reader.buttons["personal-close"], "inventory-open")
        let owned = reader.buttons["owned-OrbitHarbor"]
        let count = reader.staticTexts["owned-count"]
        let localButton = reader.buttons["collection-local"]
        ready(count, "initial-empty-count")
        XCTAssertTrue(count.label.contains("藏书 0 册"), "Expected fresh empty catalog")
        XCTAssertFalse(owned.exists)
        ready(localButton, "baseline-local")
        tap(localButton, "baseline-open")
        XCTAssertTrue(reader.buttons["personal-close"].waitForNonExistence(timeout: 15))
        guard readerRoot(reader, "baseline") else { XCTFail("baseline picker"); return }
        let baselineItem = document(reader).firstMatch
        XCTAssertEqual(document(reader).count, 1)
        tap(baselineItem, "baseline-pick")
        if !owned.waitForExistence(timeout: 3) && baselineItem.exists {
            let confirm = named(reader.buttons, ["Open", "打开", "Add", "添加", "Done", "完成"])
            ready(confirm, "baseline-confirm")
            XCTAssertNotEqual(confirm.identifier, "personal-close")
            tap(confirm, "baseline-confirm")
        }
        XCTAssertTrue(baselineItem.waitForNonExistence(timeout: 10))
        ready(owned, "baseline-owned", timeout: 60)
        ready(localButton, "baseline-return")
        ready(count, "baseline-count")
        let baselineCount = count.label
        XCTAssertTrue(baselineCount.contains("藏书 1 册"), "Expected exactly one imported book")
        try checkpoint("baseline")
        for attempt in 1...2 {
            ready(localButton, "cancel-local-\(attempt)")
            ready(owned, "catalog-preserved-before-\(attempt)")
            tap(localButton, "cancel-open-\(attempt)")
            XCTAssertTrue(reader.buttons["personal-close"].waitForNonExistence(timeout: 15))
            guard readerRoot(reader, "cancel-\(attempt)") else { return }
            let item = document(reader).firstMatch
            let fileWait = ProcessInfo.processInfo.systemUptime
            ready(item, "cancel-file-\(attempt)", timeout: 60)
            print("D09 picker file readiness", "cancel-\(attempt)", ProcessInfo.processInfo.systemUptime - fileWait)
            XCTAssertEqual(document(reader).count, 1)
            // Second round selects the file but never confirms Open.
            if attempt == 2 {
                tap(item, "cancel-select-without-open")
                let confirm = named(reader.buttons, ["Open", "打开", "Add", "添加", "Done", "完成"])
                ready(confirm, "cancel-confirm-visible", timeout: 35)
                XCTAssertNotEqual(confirm.identifier, "personal-close")
            }
            let labels = ["Cancel", "Close", "Dismiss", "取消", "关闭"]
            let dismiss = reader.buttons.matching(NSPredicate(
                format: "label IN %@ OR identifier IN %@", labels as NSArray, labels as NSArray))
            let close = dismiss.firstMatch
            if !close.waitForExistence(timeout: 35) {
                print("D09 cancellation hierarchy", String(reader.debugDescription.prefix(18_000)))
                XCTFail("cancel-control-inaccessible")
                return
            }
            XCTAssertEqual(dismiss.count, 1, "Ambiguous cancellation controls")
            tap(close, "cancel-press-\(attempt)")
            XCTAssertTrue(localButton.waitForExistence(timeout: 45), "Catalog did not return")
            XCTAssertTrue(item.waitForNonExistence(timeout: 10), "Picker stayed open")
            ready(count, "cancel-count-restored-\(attempt)")
            XCTAssertEqual(count.label, baselineCount)
            ready(owned, "catalog-preserved-after-\(attempt)")
            mark("cancel-return-\(attempt)")
            try checkpoint("cancel-\(attempt)")
        }
        // Give any unintended asynchronous enqueue time to surface before
        // the independent collector checks persisted storage.
        RunLoop.current.run(until: Date().addingTimeInterval(5))
        XCTAssertEqual(count.label, baselineCount)
        ready(owned, "catalog-preserved-final")
        try checkpoint("settled")
        mark("cancel-no-additional-import")
        try signal("02-import", "end")
    }
}
