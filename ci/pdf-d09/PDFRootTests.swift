import XCTest

@MainActor
final class PDFRootTests: XCTestCase {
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
            #"^HarborMixed(\.pdf)?([,，\n].*)?$"#, #"^HarborMixed(\.pdf)?$"#))
    }
    private func pick(_ host: XCUIApplication, _ stage: String, returned: XCUIElement) {
        readerRoot(host, stage)
        let items = document(host)
        let item = items.firstMatch
        let fileWait = ProcessInfo.processInfo.systemUptime
        ready(item, stage + "-document", timeout: 60)
        print("D09 picker file readiness", stage, ProcessInfo.processInfo.systemUptime - fileWait)
        XCTAssertEqual(items.count, 1, "Duplicate file candidates")
        mark(stage + "-select")
        item.tap()
        let confirmDeadline = ProcessInfo.processInfo.systemUptime + 35
        let confirm = named(host.buttons, ["Open", "打开", "Add", "添加", "Done", "完成"])
        repeat {
            if returned.exists { break }
            if item.exists && confirm.exists && confirm.isHittable && confirm.isEnabled
                && confirm.identifier != "personal-close" {
                mark(stage + "-confirm")
                confirm.tap()
                break
            }
            RunLoop.current.run(until: Date().addingTimeInterval(0.25))
        } while ProcessInfo.processInfo.systemUptime < confirmDeadline
        XCTAssertTrue(returned.waitForExistence(timeout: 45), stage + "-no-return")
        XCTAssertTrue(item.waitForNonExistence(timeout: 10), stage + "-picker-still-open")
        mark(stage + "-returned")
    }

    private func page(_ app: XCUIApplication, _ number: Int) {
        let counter = app.staticTexts["pdf-page"]
        ready(counter, "pdf-page-counter", timeout: 60)
        let expected = "第 \(number) / 3 页"
        XCTAssertTrue(counter.wait(for: \.label, toEqual: expected, timeout: 12), "Wrong PDF page")
        mark("pdf-page-\(number)")
    }

    private func text(_ app: XCUIApplication, _ phrase: String) {
        let line = app.staticTexts.matching(NSPredicate(
            format: "identifier BEGINSWITH %@ AND label CONTAINS %@", "pdf-line-", phrase)).firstMatch
        ready(line, "pdf-reflow-phrase")
    }

    private func points(_ app: XCUIApplication, _ number: Int) {
        let deadline = ProcessInfo.processInfo.systemUptime + 8
        let size = app.staticTexts["pdf-size"]
        repeat {
            if size.exists && size.label == "\(number) 磅" {
                mark("pdf-size-\(number)")
                return
            }
            RunLoop.current.run(until: Date().addingTimeInterval(0.2))
        } while ProcessInfo.processInfo.systemUptime < deadline
        XCTFail("PDF point size not observed")
    }

    func testExportMixedAndReopen() throws {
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
        let owned = reader.buttons["owned-HarborMixed"]
        ready(reader.buttons["collection-local"], "local")
        XCTAssertFalse(owned.exists)
        tap(reader.buttons["collection-local"], "local")
        XCTAssertTrue(reader.buttons["personal-close"].waitForNonExistence(timeout: 15),
                      "Inventory sheet did not dismiss before document selection")
        mark("inventory-dismissed")
        pick(reader, "reader", returned: owned)
        ready(reader.buttons["collection-local"], "inventory-restored")
        mark("inventory-restored")
        tap(owned, "read")
        page(reader, 1)
        let reflow = reader.buttons["pdf-reflow"]
        let fixed = reader.buttons["pdf-fixed"]
        let only = reader.staticTexts["pdf-original-only"]
        ready(reflow, "page1-reflow-available")
        XCTAssertFalse(fixed.isEnabled, "New book should start in original mode")
        XCTAssertFalse(only.exists)
        XCTAssertFalse(reader.staticTexts["pdf-line-0"].exists)
        mark("pdf-original-page1")
        tap(reflow, "page1-reflow")
        XCTAssertTrue(fixed.wait(for: \.isEnabled, toEqual: true, timeout: 15))
        text(reader, "落潮时分")
        let size = reader.staticTexts["pdf-size"]
        ready(size, "pdf-size")
        points(reader, 20)
        let plus = reader.buttons["pdf-increase"]
        let minus = reader.buttons["pdf-decrease"]
        ready(minus, "pdf-decrease-available")
        XCTAssertEqual(plus.label, "增大字号")
        XCTAssertEqual(minus.label, "减小字号")
        tap(plus, "pdf-increase")
        points(reader, 22)

        tap(reader.buttons["pdf-next"], "pdf-next-page2")
        page(reader, 2)
        ready(only, "pdf-scan-original-only")
        XCTAssertTrue(only.label.contains("未进行 OCR"))
        XCTAssertFalse(reflow.isEnabled)
        XCTAssertTrue(reader.staticTexts["pdf-line-0"].waitForNonExistence(timeout: 10))
        XCTAssertTrue(size.waitForNonExistence(timeout: 10))
        XCTAssertFalse(plus.exists)
        XCTAssertFalse(minus.exists)
        mark("pdf-scan-page2")

        tap(reader.buttons["owned-close"], "pdf-close-page2")
        XCTAssertTrue(reader.buttons["pdf-next"].waitForNonExistence(timeout: 45))
        ready(reader.buttons["personal-shelf"], "pdf-shelf-return", timeout: 60)
        tap(reader.buttons["personal-shelf"], "pdf-reopen-inventory")
        ready(owned, "pdf-reopen-owned")
        tap(owned, "pdf-reopen")
        page(reader, 2)
        ready(only, "pdf-reopened-scan")
        XCTAssertFalse(reflow.isEnabled)
        mark("pdf-reopened-page2")

        tap(reader.buttons["pdf-next"], "pdf-next-page3")
        page(reader, 3)
        XCTAssertTrue(only.waitForNonExistence(timeout: 10))
        XCTAssertTrue(fixed.wait(for: \.isEnabled, toEqual: true, timeout: 15))
        XCTAssertFalse(reflow.isEnabled)
        text(reader, "三处记录合计")
        XCTAssertFalse(reader.staticTexts.matching(NSPredicate(format: "label CONTAINS %@", "落潮时分")).firstMatch.exists)
        points(reader, 22)
        mark("pdf-page3-reflow-preserved")

        tap(fixed, "pdf-explicit-original")
        XCTAssertTrue(reader.staticTexts["pdf-line-0"].waitForNonExistence(timeout: 10))
        ready(reflow, "pdf-page3-original")
        tap(reader.buttons["pdf-back"], "pdf-back-page2")
        page(reader, 2)
        ready(only, "pdf-page2-fixed")
        tap(reader.buttons["pdf-back"], "pdf-back-page1")
        page(reader, 1)
        ready(reflow, "pdf-page1-fixed")
        XCTAssertFalse(fixed.isEnabled)
        XCTAssertFalse(reader.staticTexts["pdf-line-0"].exists)
        mark("pdf-explicit-original-preserved")
        RunLoop.current.run(until: Date().addingTimeInterval(5))
        try signal("02-import", "end")
    }
}
