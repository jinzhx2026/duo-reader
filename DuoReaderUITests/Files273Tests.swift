import XCTest

@MainActor final class Files273Tests: XCTestCase {
    func testProvider() throws {
        continueAfterFailure = false
        let app = XCUIApplication()
        func mark(_ name: String) { print("E06_MARK", name, Date().timeIntervalSince1970) }
        func tap(_ e: XCUIElement, _ stage: String) {
            XCTAssertTrue(e.waitForExistence(timeout: 45), stage)
            XCTAssertTrue(e.wait(for: \.isHittable, toEqual: true, timeout: 25), stage)
            mark(stage)
            e.tap()
        }
        let files = XCUIApplication(bundleIdentifier: "com.apple.DocumentsApp")
        let donor = NSPredicate(format: "label BEGINSWITH %@ OR identifier BEGINSWITH %@", "OrbitCourier", "OrbitCourier")
        let file = NSPredicate(format: "label BEGINSWITH %@ OR identifier BEGINSWITH %@", "OrbitHarbor", "OrbitHarbor")
        func inspect(_ root: XCUIApplication, _ stage: String) throws -> Bool {
            let tree = try root.snapshot()
            var words = [String]()
            func walk(_ n: any XCUIElementSnapshot) {
                words.append(n.label)
                if let v = n.value as? String { words.append(v) }
                if n.label.contains("OrbitHarbor") || n.label.contains("OrbitCourier") {
                    print("FILES synthetic", stage, n.label.prefix(90), n.frame, n.isEnabled)
                }
                for child in n.children { walk(child) }
            }
            walk(tree)
            let s = words.joined()
            print("FILES snapshot", stage, "root", s.contains("On My iPhone"), "provider", s.contains("OrbitCourier"), "file", s.contains("OrbitHarbor"))
            return s.contains("落潮时分，白鹭停在石桥尽头。") && s.contains("木船绕过浅滩，驶向灯塔。")
        }
        func openSource(_ root: XCUIApplication, _ stage: String) throws {
            let container = root.cells.matching(donor).firstMatch
            let item = root.cells.matching(file).firstMatch
            if !container.waitForExistence(timeout: 4) {
                let browse = root.buttons.matching(NSPredicate(format: "label IN %@", ["Browse","浏览"] as NSArray)).firstMatch
                if browse.waitForExistence(timeout: 3) && browse.isHittable { tap(browse, stage + "-browse") }
                if !container.waitForExistence(timeout: 4) {
                    let local = root.descendants(matching: .any).matching(NSPredicate(format: "label BEGINSWITH %@ OR label BEGINSWITH %@", "On My iPhone", "我的 iPhone")).firstMatch
                    if local.waitForExistence(timeout: 3) && local.isHittable { tap(local, stage + "-device") }
                }
            }
            _ = try inspect(root, stage + "-before")
            if !item.exists { tap(container, stage + "-folder") }
            let visible = item.waitForExistence(timeout: 12)
            _ = try inspect(root, stage + "-after")
            XCTAssertTrue(visible, "No OrbitHarbor file in " + stage)
            XCTAssertTrue(item.isEnabled)
            tap(item, stage + "-file")
        }
        mark("standalone")
        files.activate()
        XCTAssertTrue(files.wait(for: .runningForeground, timeout: 25))
        try openSource(files, "standalone")
        let firstLine = files.descendants(matching: .any).matching(NSPredicate(format: "label CONTAINS %@ OR value CONTAINS %@", "白鹭停在石桥", "白鹭停在石桥")).firstMatch
        _ = firstLine.waitForExistence(timeout: 10)
        guard try inspect(files, "preview") else { XCTFail("Standalone TXT preview not confirmed"); return }
        mark("standalone-text")
        app.launch()
        let gate = app.buttons["enter-library"]
        if gate.waitForExistence(timeout: 15) { tap(gate, "library") }
        tap(app.buttons["personal-shelf"], "inventory")
        tap(app.buttons["collection-local"], "local")
        try openSource(app, "importer")
        let owned = app.buttons["owned-OrbitHarbor"]
        let open = app.buttons.matching(NSPredicate(format: "label IN %@", ["Open","打开","添加","Add","Done"] as NSArray)).firstMatch
        if !owned.waitForExistence(timeout: 3) && open.exists && open.isHittable { tap(open, "confirm-selection") }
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
