import XCTest

/// Independent one-book digest-addressed synthetic local fixture; actual selected last-A archive and floor collapse.
@MainActor final class D04LastACollapseTests: XCTestCase {
    private let app = XCUIApplication()
    private var folder: URL!
    private let idA = "44104a459bf108e0e5584cca97e57bd4504d3cb144233d418986309e3ec3c47c"
    private let nameA = "星港深空观测与航行档案甲"
    private var manage: XCUIElement { app.buttons["personal-shelf"] }
    private var levels: XCUIElement { app.buttons["hall-levels"] }
    private var drawer: XCUIElement { app.buttons["library-categories"] }
    private func zone(_ i: Int) -> XCUIElement { app.buttons["zone-\(i)"] }
    private func tap(_ item: XCUIElement) throws {
        let ready = item.waitForExistence(timeout: 20) && item.wait(for: \.isHittable, toEqual: true, timeout: 12)
        _ = try XCTUnwrap(ready ? item : nil, "Not hittable: \(item.identifier)")
        item.tap()
    }
    private func lower(_ item: XCUIElement) throws {
        for _ in 0..<3 {
            if item.exists && item.isHittable { break }
            app.swipeUp()
        }
        try tap(item)
    }
    private func mark(_ stage: String) {
        print("D04_COLLAPSE_STAGE \(stage) \(Date().timeIntervalSince1970)")
        let shot = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        shot.name = "D04-collapse-" + stage
        shot.lifetime = .keepAlways
        add(shot)
    }
    private func openDrawer() throws {
        XCTAssertTrue(manage.waitForExistence(timeout: 25))
        if !zone(0).exists && drawer.exists { try tap(drawer) }
        XCTAssertTrue(zone(0).waitForExistence(timeout: 15))
    }
    private func verifyZone(_ i: Int, _ label: String, enabled: Bool, value: String) {
        let item = zone(i)
        XCTAssertTrue(item.waitForExistence(timeout: 15))
        let expected = XCTNSPredicateExpectation(predicate: NSPredicate(format: "label == %@ AND value == %@", label, value), object: item)
        XCTAssertEqual(XCTWaiter.wait(for: [expected], timeout: 20), .completed, "zone \(i): \(item.label) \(String(describing: item.value))")
        XCTAssertTrue(item.wait(for: \.isEnabled, toEqual: enabled, timeout: 12))
        if enabled { XCTAssertTrue(item.wait(for: \.isHittable, toEqual: true, timeout: 12)) }
    }
    private func verifyUpper(selected: Int?) throws {
        try openDrawer()
        verifyZone(0, nameA, enabled: true, value: selected == 0 ? "已到馆" : "前往")
        for i in 1...3 { verifyZone(i, "空位", enabled: false, value: "前往") }
        XCTAssertTrue(levels.waitForExistence(timeout: 15))
        if selected == 0 {
            let first = app.buttons["volume-0"]
            XCTAssertTrue(first.waitForExistence(timeout: 15))
            XCTAssertEqual(first.label, "Orbit1")
            XCTAssertTrue(first.wait(for: \.isHittable, toEqual: true, timeout: 12))
            XCTAssertFalse(app.buttons["volume-1"].exists)
        }
    }
    private func verifyRow(_ title: String, suffix: String) {
        let row = app.buttons["owned-" + title]
        XCTAssertTrue(row.waitForExistence(timeout: 15))
        let match = XCTNSPredicateExpectation(predicate: NSPredicate(format: "label ENDSWITH %@", suffix), object: row)
        XCTAssertEqual(XCTWaiter.wait(for: [match], timeout: 15), .completed, row.label)
    }
    private func count(_ expected: Int, trash: Int) {
        let total = app.staticTexts["owned-count"]
        XCTAssertTrue(total.waitForExistence(timeout: 15))
        let n = XCTNSPredicateExpectation(predicate: NSPredicate(format: "label CONTAINS %@", "藏书 \(expected) 册"), object: total)
        XCTAssertEqual(XCTWaiter.wait(for: [n], timeout: 15), .completed, total.label)
        let bin = app.buttons["collection-trash"]
        XCTAssertTrue(bin.waitForExistence(timeout: 15))
        let r = XCTNSPredicateExpectation(predicate: NSPredicate(format: "label == %@", "回收站 \(trash) 册"), object: bin)
        XCTAssertEqual(XCTWaiter.wait(for: [r], timeout: 15), .completed, bin.label)
    }
    private func archiveA() throws {
        try tap(app.buttons["batch-start"])
        let row = app.buttons["batch-item-" + idA]
        try tap(row)
        XCTAssertEqual(row.value as? String, "已选")
        try tap(app.buttons["batch-trash"])
        try tap(app.alerts.buttons["移除"])
    }
    private func closeInventory() throws {
        try tap(app.buttons["personal-close"])
        XCTAssertTrue(app.buttons["personal-close"].waitForNonExistence(timeout: 20))
    }
    private func query(_ text: String) throws {
        let field = app.textFields["levels-filter"]
        try tap(field)
        field.typeText(text + "\n")
        XCTAssertTrue(app.keyboards.firstMatch.waitForNonExistence(timeout: 12))
    }

    private func checkpoint(_ stage: String) throws {
        let nonce = UUID().uuidString
        let request = folder.appendingPathComponent(stage + ".request")
        let ack = folder.appendingPathComponent(stage + ".ack")
        XCTAssertFalse(FileManager.default.fileExists(atPath: request.path))
        XCTAssertFalse(FileManager.default.fileExists(atPath: ack.path))
        let epoch = Date().timeIntervalSince1970
        try JSONSerialization.data(withJSONObject: ["name": stage, "nonce": nonce, "time": String(epoch)], options: .sortedKeys).write(to: request, options: .atomic)
        let deadline = ProcessInfo.processInfo.systemUptime + 75
        while !FileManager.default.fileExists(atPath: ack.path) && ProcessInfo.processInfo.systemUptime < deadline {
            RunLoop.current.run(until: Date().addingTimeInterval(0.2))
        }
        guard FileManager.default.fileExists(atPath: ack.path) else { throw NSError(domain: "D04CollapseHostRequired", code: 1) }
        XCTAssertEqual(try String(contentsOf: ack, encoding: .utf8), nonce)
    }
    func testPhoneSelectedLastAArchiveClampsToUnfilteredGround() throws {
        continueAfterFailure = false
        XCUIDevice.shared.orientation = .portrait
        folder = FileManager.default.urls(for: .documentDirectory, in: .userDomainMask)[0]
            .appendingPathComponent("d04-collapse-" + UUID().uuidString, isDirectory: true)
        try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: false)
        app.launchArguments = ["-shelfAudit", "-fiveRackTest", "-d04LastAProof", "-emptyRecents"]
        defer { app.terminate() }
        app.launch()
        XCTAssertTrue(app.buttons["enter-library"].waitForExistence(timeout: 60))
        try tap(app.buttons["enter-library"])
        XCTAssertTrue(app.buttons["enter-library"].waitForNonExistence(timeout: 100))
        XCTAssertTrue(manage.waitForExistence(timeout: 45))

        try tap(levels)
        try query("2-A01")
        let book = app.buttons["level-book-2-A01"]
        XCTAssertTrue(book.waitForExistence(timeout: 15))
        XCTAssertTrue(book.label.contains("Orbit1") && book.label.contains("2-A01"))
        let rack = app.buttons["level-rack-4"]
        XCTAssertTrue(rack.waitForExistence(timeout: 15))
        XCTAssertTrue(rack.label.contains(nameA) && rack.label.contains("1 册"))
        try lower(rack)
        XCTAssertTrue(app.buttons["levels-close"].waitForNonExistence(timeout: 20))
        try verifyUpper(selected: 0)
        try checkpoint("a-selected")
        mark("a-selected")

        try tap(manage)
        count(1, trash: 0)
        verifyRow("Orbit1", suffix: nameA + "，2-A01")
        try archiveA()
        count(0, trash: 1)
        XCTAssertTrue(app.buttons["owned-Orbit1"].waitForNonExistence(timeout: 15))
        try checkpoint("a-archived")
        mark("a-archived")
        // No purge: A must remain recoverable, original bytes unchanged.
        try closeInventory()
        XCTAssertTrue(levels.waitForNonExistence(timeout: 20))
        try openDrawer()
        for (i,label) in ["文学","地理","天文","地图"].enumerated() {
            verifyZone(i, label, enabled: true, value: "前往")
        }
        for (i,title) in ["雾港来信","长河落日","夜行手记","纸上山河"].enumerated() {
            let card = app.buttons["volume-\(i)"]
            XCTAssertTrue(card.waitForExistence(timeout: 15))
            XCTAssertEqual(card.label, title)
        }
        XCTAssertFalse(app.buttons.matching(NSPredicate(format: "label == %@", "Orbit1")).firstMatch.exists)
        try checkpoint("ground-unfiltered")
        mark("ground-unfiltered")

        // Normal unchanged management roundtrip cannot reintroduce stale A.
        try tap(manage)
        count(0, trash: 1)
        try closeInventory()
        XCTAssertTrue(levels.waitForNonExistence(timeout: 20))
        try openDrawer()
        for (i,label) in ["文学","地理","天文","地图"].enumerated() {
            verifyZone(i, label, enabled: true, value: "前往")
        }
        try checkpoint("ground-retained")
        mark("ground-retained")
    }
}
