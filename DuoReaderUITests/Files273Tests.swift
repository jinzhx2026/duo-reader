import XCTest

@MainActor final class Files273Tests: XCTestCase {
    func testProvider() {
        continueAfterFailure = false
        let app = XCUIApplication()
        func mark(_ name: String) { print("E06_MARK", name, Date().timeIntervalSince1970) }
        func tap(_ e: XCUIElement, _ stage: String) {
            XCTAssertTrue(e.waitForExistence(timeout: 45), stage)
            XCTAssertTrue(e.wait(for: \.isHittable, toEqual: true, timeout: 25), stage)
            mark(stage)
            e.tap()
        }
        app.launch()
        let gate = app.buttons["enter-library"]
        if gate.waitForExistence(timeout: 15) { tap(gate, "library") }
        tap(app.buttons["personal-shelf"], "inventory")
        tap(app.buttons["collection-local"], "local")
        let roots = [app, XCUIApplication(bundleIdentifier: "com.apple.DocumentManagerUICore.Service"), XCUIApplication(bundleIdentifier: "com.apple.DocumentsApp")]
        func find(_ predicate: NSPredicate) -> XCUIElement? {
            for root in roots where root == app || root.state == .runningForeground {
                let q = root.descendants(matching: .any).matching(predicate)
                for e in q.allElementsBoundByIndex where e.isHittable { return e }
            }
            return nil
        }
        let file = NSPredicate(format: "label BEGINSWITH %@ OR identifier BEGINSWITH %@", "OrbitHarbor", "OrbitHarbor")
        let donor = NSPredicate(format: "label BEGINSWITH %@ OR identifier BEGINSWITH %@", "OrbitCourier", "OrbitCourier")
        let device = NSPredicate(format: "label BEGINSWITH %@ OR label BEGINSWITH %@", "On My iPhone", "我的 iPhone")
        let browse = NSPredicate(format: "label IN %@", ["Browse", "浏览"] as NSArray)
        var selected = false
        var folder = false
        for _ in 0..<7 {
            RunLoop.current.run(until: Date().addingTimeInterval(1))
            if let item = find(file) {
                mark("provider-visible")
                tap(item, "choose-file")
                selected = true
                break
            }
            if !folder, let e = find(donor) {
                print("FILES container", e.elementType.rawValue, e.frame, e.isHittable, e.isEnabled)
                mark("folder-double-tap")
                e.doubleTap()
                let nav = app.navigationBars["OrbitCourier"].firstMatch
                let entered = nav.waitForExistence(timeout: 5)
                print("FILES navigation", entered, "container remains", app.cells["OrbitCourier, Container"].exists)
                if entered { mark("folder-title") }
                folder = true // attempted once, success still requires file selection
                continue
            }
            if !folder, let e = find(device) { tap(e, "local-device"); continue }
            if !folder, let e = find(browse) { tap(e, "browse"); continue }
            for node in app.cells.allElementsBoundByIndex {
                print("FILES AX", node.label.hasPrefix("OrbitCourier"), node.label.contains("OrbitHarbor"), node.isHittable, node.isEnabled, node.frame)
            }
            print("FILES picker counts", app.cells.count, app.searchFields.count, app.buttons.count)
        }
        XCTAssertTrue(selected, "No accessible synthetic file in system picker")
        let owned = app.buttons["owned-OrbitHarbor"]
        if !owned.waitForExistence(timeout: 3), let open = find(NSPredicate(format: "label IN %@", ["Open","打开","添加","Add","Done"] as NSArray)) {
            tap(open, "confirm-selection")
        }
        tap(owned, "owned-book")
        let first = app.staticTexts["owned-ink-0"]
        XCTAssertTrue(first.waitForExistence(timeout: 45))
        XCTAssertEqual(first.label, "落潮时分，白鹭停在石桥尽头。")
        XCTAssertTrue(first.isHittable)
        mark("original")
        tap(app.buttons["owned-tools"], "reading-tools")
        let listen = app.buttons["listen-now"]
        XCTAssertTrue(listen.waitForExistence(timeout: 10))
        XCTAssertTrue(listen.isEnabled && listen.isHittable)
        mark("listen-entry")
    }
}
