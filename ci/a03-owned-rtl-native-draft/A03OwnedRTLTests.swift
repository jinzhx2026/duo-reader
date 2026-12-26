import XCTest

@MainActor
final class A03OwnedRTLTests: XCTestCase {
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
    private func hasNavigationTitle(_ host: XCUIApplication, _ labels: [String]) -> Bool {
        let bars = host.navigationBars
        let title = bars.matching(NSPredicate(format: "identifier IN %@ OR label IN %@",
                                               labels as NSArray, labels as NSArray)).firstMatch
        return title.exists || named(bars.staticTexts, labels).exists
    }

    // The actual 27.3 Duo remote Files modal can draw before its controls
    // enter the accessibility tree. Poll actionable semantic controls, not a
    // fixed delay or a coordinate. Do not treat Recents or Browse location
    // text as the real local root, and never infer a document selection.
    private func readerRoot(_ host: XCUIApplication, _ stage: String) -> Bool {
        let began = ProcessInfo.processInfo.systemUptime
        let hardDeadline = began + 225
        var deadline = began + 80
        var phase = "initial-load"
        var browsed = false
        var enteredLocation = false
        var beganFileWait = false
        var lastLocalTitle = false
        var lastForeignTitle = false
        var lastFileExists = false
        var lastLocationExists = false

        let items = document(host)
        let item = items.firstMatch
        let location = host.cells.matching(NSPredicate(
            format: "label BEGINSWITH %@ OR label BEGINSWITH %@ OR label BEGINSWITH %@",
            local[0], local[1], local[2])).firstMatch
        let locationButton = named(host.buttons, local)
        let browseLabels = ["Browse", "浏览"]
        let foreignLabels = browseLabels + ["Recents", "最近项目", "Shared", "共享"]
        let browse = named(host.buttons, browseLabels)
        let tab = named(host.tabBars.buttons, browseLabels)

        func actionable(_ element: XCUIElement) -> Bool {
            element.exists && element.isHittable && element.isEnabled
        }
        func withinDeadline() -> Bool {
            ProcessInfo.processInfo.systemUptime < min(deadline, hardDeadline)
        }

        while withinDeadline() {
            let localNavigation = hasNavigationTitle(host, local)
            let foreignNavigation = hasNavigationTitle(host, foreignLabels)
            let locationExists = location.exists || locationButton.exists
            // Static-text fallback is allowed only if no foreign navigation
            // title or location-row/control exists, and still requires the
            // exact unique actionable OrbitHarbor file below. A standalone
            // "On My iPhone" location row is never evidence of the root.
            let localStatic = named(host.staticTexts, local).exists
            let localTitle = !foreignNavigation &&
                (localNavigation || (localStatic && !locationExists))
            let fileExists = localTitle && item.exists
            lastLocalTitle = localTitle
            lastForeignTitle = foreignNavigation
            lastFileExists = fileExists
            lastLocationExists = locationExists
            if fileExists {
                let matches = items.count
                guard matches == 1 else {
                    print("D09 picker hierarchy", stage, String(host.debugDescription.prefix(18_000)))
                    XCTFail(stage + "-duplicate-document: " + String(matches))
                    return false
                }
                if actionable(item) && withinDeadline() {
                    print("D09 picker root and exact file readiness", stage, phase,
                          ProcessInfo.processInfo.systemUptime - began)
                    mark(stage + "-root")
                    return true
                }
            }
            guard withinDeadline() else { break }

            // A real local navigation title grants one bounded file-loading
            // phase. Never navigate away from that title while it settles.
            if localNavigation && !foreignNavigation && !beganFileWait {
                beganFileWait = true
                phase = "local-file"
                deadline = ProcessInfo.processInfo.systemUptime + 60
                mark(stage + "-local-title")
            }

            // At most one actual location tap and one actual Browse tap.
            // Never use the generic descendants fallback for navigation.
            let mayNavigate = !localTitle
            if mayNavigate && !enteredLocation && actionable(location) && withinDeadline() {
                mark(stage + "-device")
                location.tap()
                enteredLocation = true
                phase = "location-transition"
                deadline = ProcessInfo.processInfo.systemUptime + 40
            } else if mayNavigate && !enteredLocation && actionable(locationButton) && withinDeadline() {
                mark(stage + "-location")
                locationButton.tap()
                enteredLocation = true
                phase = "location-transition"
                deadline = ProcessInfo.processInfo.systemUptime + 40
            } else if mayNavigate && !browsed && !enteredLocation {
                if actionable(tab) && withinDeadline() {
                    mark(stage + "-browse-tab")
                    tab.tap()
                    browsed = true
                    phase = "browse-transition"
                    deadline = ProcessInfo.processInfo.systemUptime + 45
                } else if actionable(browse) && withinDeadline() {
                    mark(stage + "-browse")
                    browse.tap()
                    browsed = true
                    phase = "browse-transition"
                    deadline = ProcessInfo.processInfo.systemUptime + 45
                }
            }
            if withinDeadline() {
                RunLoop.current.run(until: Date().addingTimeInterval(0.25))
            }
        }
        print("D09 picker hierarchy", stage, String(host.debugDescription.prefix(18_000)))
        print("D09 picker timeout", stage, phase, ProcessInfo.processInfo.systemUptime - began,
              "local-title", lastLocalTitle, "foreign-navigation", lastForeignTitle,
              "location-row", lastLocationExists, "exact-file", lastFileExists,
              "browsed", browsed, "entered-location", enteredLocation)
        XCTFail(stage + "-system-picker exact file not ready: " + phase)
        return false
    }

    // Donor export is intentionally different from import readiness: an
    // empty local directory is valid only with actual Save and root evidence.
    private func saveRoot(_ host: XCUIApplication) -> Bool {
        let began = ProcessInfo.processInfo.systemUptime
        let hard = began + 190
        var deadline = began + 80
        var browsed = false
        var enteredLocation = false
        var localWait = false
        let foreign = ["Browse", "浏览", "Recents", "最近项目", "Shared", "共享"]
        let empty = ["On My iPhone is Empty", "“我的 iPhone”为空", "我的 iPhone 为空"]
        let location = host.cells.matching(NSPredicate(
            format: "label BEGINSWITH %@ OR label BEGINSWITH %@ OR label BEGINSWITH %@",
            local[0], local[1], local[2])).firstMatch
        let locationButton = named(host.buttons, local)
        let tab = named(host.tabBars.buttons, ["Browse", "浏览"])
        let browse = named(host.buttons, ["Browse", "浏览"])
        let save = named(host.buttons, ["Save", "存储", "保存"])
        func active(_ item: XCUIElement) -> Bool {
            item.exists && item.isHittable && item.isEnabled
        }
        while ProcessInfo.processInfo.systemUptime < min(hard, deadline) {
            let localNav = hasNavigationTitle(host, local)
            let foreignNav = hasNavigationTitle(host, foreign)
            let locationHere = location.exists || locationButton.exists
            // A location row named On My iPhone is NOT a local root.
            // The genuine empty-state text is a separate fallback for export.
            let localTitle = !foreignNav &&
                (localNav || (named(host.staticTexts, empty).exists && !locationHere))
            if localTitle && active(save) {
                guard !document(host).firstMatch.exists else {
                    XCTFail("save-root refusal: existing exact source")
                    return false
                }
                mark("save-root")
                return true
            }
            if localTitle && !localWait {
                localWait = true
                deadline = ProcessInfo.processInfo.systemUptime + 45
            }
            if !localTitle && !enteredLocation && active(location) {
                tap(location, "save-device")
                enteredLocation = true
                deadline = ProcessInfo.processInfo.systemUptime + 40
            } else if !localTitle && !enteredLocation && active(locationButton) {
                tap(locationButton, "save-location")
                enteredLocation = true
                deadline = ProcessInfo.processInfo.systemUptime + 40
            } else if !localTitle && !browsed && !enteredLocation {
                if active(tab) {
                    tap(tab, "save-browse-tab")
                    browsed = true
                    deadline = ProcessInfo.processInfo.systemUptime + 45
                } else if active(browse) {
                    tap(browse, "save-browse")
                    browsed = true
                    deadline = ProcessInfo.processInfo.systemUptime + 45
                }
            }
            RunLoop.current.run(until: Date().addingTimeInterval(0.25))
        }
        print("D09 save-root hierarchy", String(host.debugDescription.prefix(18000)))
        XCTFail("save-root actionable empty/local export directory not ready")
        return false
    }

    private func document(_ host: XCUIApplication) -> XCUIElementQuery {
        // Exact basename, optional hidden extension and VoiceOver metadata.
        host.cells.matching(NSPredicate(format: "label MATCHES %@ OR identifier MATCHES %@",
            #"^OrbitHarbor(\.txt)?([,，\n].*)?$"#, #"^OrbitHarbor(\.txt)?$"#))
    }
    private func pick(_ host: XCUIApplication, _ stage: String, returned: XCUIElement) {
        guard readerRoot(host, stage) else { return }
        let items = document(host)
        let item = items.firstMatch
        ready(item, stage + "-document")
        XCTAssertEqual(items.count, 1, "Duplicate file candidates")
        mark(stage + "-select")
        item.tap()
        if !returned.waitForExistence(timeout: 3) && item.exists {
            let confirm = named(host.buttons, ["Open", "打开", "Add", "添加", "Done", "完成"])
            if confirm.exists && confirm.isHittable && confirm.identifier != "personal-close" {
                tap(confirm, stage + "-confirm")
            }
        }
        XCTAssertTrue(returned.waitForExistence(timeout: 45), stage + "-no-return")
        XCTAssertTrue(item.waitForNonExistence(timeout: 10), stage + "-picker-still-open")
        mark(stage + "-returned")
    }

    // Reads actual element frames and ordinary actionable AX controls only.
    // Explicit unscaled synthetic viewport; not a real safe-area or hinge claim.
    private func uniqueButton(_ app: XCUIApplication, _ id: String) -> XCUIElement {
        let matches = app.buttons.matching(NSPredicate(format: "identifier == %@ OR label == %@", id, id))
        let item = matches.firstMatch
        ready(item, "owned-rtl-control-" + id, timeout: 45)
        XCTAssertEqual(matches.count, 1, "ambiguous actual owned control")
        return item
    }
    private func ownedViewport(_ app: XCUIApplication) -> CGRect {
        let left = app.staticTexts["a03-owned-fixture-left"]
        let right = app.staticTexts["a03-owned-fixture-right"]
        XCTAssertTrue(left.waitForExistence(timeout: 60))
        XCTAssertTrue(right.waitForExistence(timeout: 20))
        XCTAssertFalse(app.staticTexts["a03-owned-host-too-small"].exists)
        XCTAssertEqual(app.staticTexts["a03-owned-fixture-direction"].label, "RTL synthetic")
        XCTAssertEqual(right.frame.midX - left.frame.midX, 380, accuracy: 1)
        XCTAssertEqual(left.frame.midY, right.frame.midY, accuracy: 1)
        let view = CGRect(x: left.frame.midX - 10, y: left.frame.midY + 10, width: 400, height: 360)
        XCTAssertTrue(app.frame.insetBy(dx: -1, dy: -1).contains(view))
        mark("owned-rtl-viewport")
        return view
    }
    private func contained(_ frame: CGRect, _ view: CGRect, _ id: String) {
        XCTAssertFalse(frame.isEmpty)
        XCTAssertTrue(view.insetBy(dx: -1, dy: -1).contains(frame))
        XCTAssertGreaterThanOrEqual(frame.width, 43.9, id)
        XCTAssertGreaterThanOrEqual(frame.height, 43.9, id)
        XCTAssertGreaterThanOrEqual(frame.minX, view.minX + 129, id)
        XCTAssertLessThanOrEqual(frame.maxX, view.minX + 401, id)
        print("A03_OWNED_AX", id, frame, view)
    }
    private func margin(_ app: XCUIApplication, _ view: CGRect) -> XCUIElement {
        let item = uniqueButton(app, "owned-tools")
        XCTAssertEqual(item.value as? String, "OrbitHarbor")
        contained(item.frame, view, "owned-tools")
        XCTAssertEqual(item.frame.width, 88, accuracy: 1)
        XCTAssertEqual(item.frame.height, 44, accuracy: 1)
        XCTAssertEqual(item.frame.midX, view.minX + 265, accuracy: 2)
        mark("owned-rtl-margin")
        return item
    }
    private func tools(_ app: XCUIApplication, _ view: CGRect) {
        XCTAssertTrue(app.buttons["owned-tools"].waitForNonExistence(timeout: 15))
        let ids = ["owned-close", "listen-now", "owned-reading-appearance", "收起"]
        var union = CGRect.null
        var seen: [CGRect] = []
        for id in ids {
            let frame = uniqueButton(app, id).frame
            contained(frame, view, id)
            XCTAssertFalse(seen.contains { $0.insetBy(dx: 0.5, dy: 0.5).intersects(frame.insetBy(dx: 0.5, dy: 0.5)) })
            seen.append(frame); union = union.union(frame)
        }
        XCTAssertEqual(union.midX, view.minX + 265, accuracy: 2)
        mark("owned-rtl-tool-union")
    }
    private func originals(_ app: XCUIApplication, _ view: CGRect) -> (String, CGRect) {
        let expected = ["落潮时分，白鹭停在石桥尽头。", "木船绕过浅滩，驶向灯塔。"]
        for (i, text) in expected.enumerated() {
            let item = app.staticTexts["owned-ink-\(i)"]
            ready(item, "owned-rtl-original-\(i)")
            XCTAssertEqual(item.label, text)
            XCTAssertTrue(view.insetBy(dx: -1, dy: -1).contains(item.frame))
        }
        let first = app.staticTexts["owned-ink-0"]
        print("A03_OWNED_ANCHOR", first.label, first.frame, view)
        mark("owned-rtl-original-visible")
        return (first.label, first.frame)
    }
    private func returnShelf(_ app: XCUIApplication) -> XCUIElement {
        // One actual shelf-stage budget; no coordinate or hit-point bypass.
        let limit = ProcessInfo.processInfo.systemUptime + 60
        func remaining() -> TimeInterval { max(0, limit - ProcessInfo.processInfo.systemUptime) }
        XCTAssertTrue(app.buttons["owned-close"].waitForNonExistence(timeout: remaining()))
        XCTAssertTrue(app.staticTexts["owned-ink-0"].waitForNonExistence(timeout: remaining()))
        XCTAssertTrue(app.staticTexts["a03-owned-fixture-direction"].waitForNonExistence(timeout: remaining()))
        for id in ["hall-levels", "library-settings", "personal-shelf"] {
            let match = app.buttons.matching(identifier: id)
            XCTAssertTrue(match.firstMatch.waitForExistence(timeout: remaining()), id)
            XCTAssertEqual(match.count, 1)
            XCTAssertTrue(match.firstMatch.wait(for: \.isEnabled, toEqual: true, timeout: remaining()), id)
        }
        XCTAssertFalse(app.buttons["personal-close"].exists)
        let shelf = app.buttons["personal-shelf"]
        XCTAssertTrue(shelf.wait(for: \.isHittable, toEqual: true, timeout: remaining()))
        XCTAssertTrue(app.frame.contains(shelf.frame))
        XCTAssertGreaterThan(remaining(), 0)
        mark("owned-rtl-return-stage")
        return shelf
    }

    func testActualFilesOwnedRTLToolbar() throws {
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
        guard saveRoot(donor) else { return }
        XCTAssertFalse(document(donor).firstMatch.exists, "Refuse overwrite")
        tap(named(donor.buttons, ["Save", "存储", "保存"]), "save")
        let saved = named(donor.staticTexts, ["saved"])
        XCTAssertTrue(saved.waitForExistence(timeout: 25), "Missing export callback")
        // Product selection and exact catalog bytes are checked separately.
        try signal("01-export", "end")

        let reader = XCUIApplication()
        XCUIDevice.shared.orientation = .portrait
        try signal("02-import", "start")
        reader.launchArguments = ["-a03OwnedRTLFixture"]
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
        ready(reader.buttons["collection-local"], "local")
        XCTAssertFalse(owned.exists)
        tap(reader.buttons["collection-local"], "local")
        XCTAssertTrue(reader.buttons["personal-close"].waitForNonExistence(timeout: 15),
                      "Inventory sheet did not dismiss before document selection")
        mark("inventory-dismissed")
        pick(reader, "reader", returned: owned)
        ready(reader.buttons["collection-local"], "inventory-restored")
        mark("inventory-restored")
        // Only the actual owned reader receives the labelled synthetic geometry.
        // Keep the ordinary portrait recording unchanged throughout;
        // the explicit 400pt host fit must pass or fail closed.
        tap(owned, "owned-rtl-read")
        let view = ownedViewport(reader)
        let first = originals(reader, view)
        let collapsed = margin(reader, view)
        collapsed.tap()
        mark("owned-rtl-expanded")
        tools(reader, view)
        XCTAssertEqual(reader.staticTexts["owned-ink-0"].label, first.0)
        uniqueButton(reader, "收起").tap()
        mark("owned-rtl-collapsed")
        _ = margin(reader, view)
        let again = originals(reader, view)
        XCTAssertEqual(again.0, first.0)
        XCTAssertEqual(again.1.minY, first.1.minY, accuracy: 2, "visible anchor changed on reveal/collapse")
        margin(reader, view).tap()
        tools(reader, view)
        uniqueButton(reader, "owned-close").tap()
        mark("owned-rtl-close")
        let back = returnShelf(reader)
        back.tap()
        ready(reader.buttons["personal-close"], "owned-rtl-inventory")
        mark("owned-rtl-inventory")
        tap(uniqueButton(reader, "owned-OrbitHarbor"), "owned-rtl-reopen")
        let reopenedView = ownedViewport(reader)
        XCTAssertEqual(reopenedView.width, view.width, accuracy: 1)
        XCTAssertEqual(reopenedView.height, view.height, accuracy: 1)
        let restored = originals(reader, reopenedView)
        XCTAssertEqual(restored.0, first.0)
        XCTAssertEqual(restored.1.minY - reopenedView.minY, first.1.minY - view.minY, accuracy: 2,
                       "visible first source anchor not restored; no scroll performed")
        _ = margin(reader, reopenedView)
        mark("owned-rtl-reopened-original")
        try signal("02-import", "end")
    }
}
