import XCTest

@MainActor
final class FilesRootTests: XCTestCase {
    private let local = ["On My iPhone", "我的 iPhone", "我的iPhone"]
    private func mark(_ stage: String) {
        print("D09", stage, Date().timeIntervalSince1970)
    }
    private func named(_ query: XCUIElementQuery, _ labels: [String]) -> XCUIElement {
        query.matching(NSPredicate(format: "label IN %@", labels as NSArray)).firstMatch
    }
    private func ready(_ item: XCUIElement, _ stage: String, timeout: TimeInterval = 25) {
        XCTAssertTrue(item.waitForExistence(timeout: timeout), stage)
        XCTAssertTrue(item.wait(for: \.isHittable, toEqual: true, timeout: 15), stage)
        XCTAssertTrue(item.isEnabled, stage)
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
    // The remote Files sheet can draw white before its navigation controls
    // enter the accessibility tree. Wait for those exact controls, not a
    // fixed sleep, and never infer selection/return from the loading state.
    private func readerRoot(_ host: XCUIApplication, _ stage: String) {
        let began = ProcessInfo.processInfo.systemUptime
        var deadline = began + 80
        var phase = "initial-load"
        var browsed = false
        var enteredLocation = false
        let location = host.cells.matching(NSPredicate(
            format: "label BEGINSWITH %@ OR label BEGINSWITH %@ OR label BEGINSWITH %@",
            local[0], local[1], local[2])).firstMatch
        let locationButton = named(host.buttons, local)
        let browse = named(host.buttons, ["Browse", "浏览"])
        let tab = named(host.tabBars.buttons, ["Browse", "浏览"])
        func actionable(_ element: XCUIElement) -> Bool {
            element.exists && element.isHittable && element.isEnabled
        }
        repeat {
            if atRoot(host, timeout: 0) {
                print("D09 picker root readiness", stage, ProcessInfo.processInfo.systemUptime - began)
                mark(stage + "-root")
                return
            }
            if !enteredLocation && actionable(location) {
                mark(stage + "-device")
                location.tap()
                enteredLocation = true
                phase = "location-transition"
                deadline = ProcessInfo.processInfo.systemUptime + 40
            } else if !enteredLocation && actionable(locationButton) {
                mark(stage + "-location")
                locationButton.tap()
                enteredLocation = true
                phase = "location-transition"
                deadline = ProcessInfo.processInfo.systemUptime + 40
            } else if !browsed && !enteredLocation {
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
        } while ProcessInfo.processInfo.systemUptime < deadline
        print("D09 picker hierarchy", stage, String(host.debugDescription.prefix(18_000)))
        print("D09 picker timeout", stage, phase, ProcessInfo.processInfo.systemUptime - began)
        XCTFail(stage + "-system-picker root not ready: " + phase)
    }

    private func document(_ host: XCUIApplication) -> XCUIElementQuery {
        // Exact basename, optional hidden extension and VoiceOver metadata.
        host.cells.matching(NSPredicate(format: "label MATCHES %@ OR identifier MATCHES %@",
            #"^OrbitHarbor(\.txt)?([,，\n].*)?$"#, #"^OrbitHarbor(\.txt)?$"#))
    }
    func testExportCancelTwice() throws {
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
        let emptyCount = count.label
        XCTAssertTrue(emptyCount.contains("藏书 0 册"), "Expected fresh empty catalog")
        for attempt in 1...2 {
            ready(localButton, "cancel-local-\(attempt)")
            XCTAssertFalse(owned.exists)
            tap(localButton, "cancel-open-\(attempt)")
            XCTAssertTrue(reader.buttons["personal-close"].waitForNonExistence(timeout: 15))
            readerRoot(reader, "cancel-\(attempt)")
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
                XCTAssertFalse(owned.exists)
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
            XCTAssertEqual(count.label, emptyCount)
            XCTAssertFalse(owned.exists)
            mark("cancel-return-\(attempt)")
        }
        // Give any unintended asynchronous enqueue time to surface before
        // the independent collector checks persisted storage.
        RunLoop.current.run(until: Date().addingTimeInterval(5))
        XCTAssertEqual(count.label, emptyCount)
        XCTAssertFalse(owned.exists)
        mark("cancel-no-import")
        try signal("02-import", "end")
    }
}
