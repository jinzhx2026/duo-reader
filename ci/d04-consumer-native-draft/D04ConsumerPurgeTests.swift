import XCTest

/// Independent digest-addressed synthetic local fixture; actual ordinary phone archive, purge and selected-rack UI.
@MainActor final class D04ConsumerPurgeTests: XCTestCase {
    private let app = XCUIApplication()
    private var folder: URL!
    private let idB = "3ad2ea417d5a037745515e7d28e92aaea64e12f8077c945c5545f11fa59bb2ef"
    private let nameA = "星港深空观测与航行档案甲"
    private let nameB = "星港深空观测与航行档案乙"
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
        print("D04_CONSUMER_STAGE \(stage) \(Date().timeIntervalSince1970)")
        let shot = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        shot.name = "D04-consumer-" + stage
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
    private func archiveB() throws {
        try tap(app.buttons["batch-start"])
        let row = app.buttons["batch-item-" + idB]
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
        guard FileManager.default.fileExists(atPath: ack.path) else { throw NSError(domain: "D04ConsumerHostRequired", code: 1) }
        XCTAssertEqual(try String(contentsOf: ack, encoding: .utf8), nonce)
    }
    private func purgeBFromNestedRecycle() throws {
        try tap(app.buttons["collection-trash"])
        XCTAssertTrue(app.staticTexts["回收站"].waitForExistence(timeout: 15))
        XCTAssertTrue(app.staticTexts["Orbit2"].waitForExistence(timeout: 15))
        XCTAssertTrue(app.buttons["restore-" + idB].waitForExistence(timeout: 15))
        let delete = app.buttons["永久删除"]
        XCTAssertEqual(app.buttons.matching(identifier: "永久删除").count, 1)
        try tap(delete)
        let warning = app.alerts["永久删除本机副本？"]
        XCTAssertTrue(warning.waitForExistence(timeout: 15))
        XCTAssertTrue(warning.staticTexts.matching(NSPredicate(format: "label CONTAINS %@", "《Orbit2》")).firstMatch.exists)
        try tap(warning.buttons["永久删除"])
        XCTAssertTrue(app.buttons["restore-" + idB].waitForNonExistence(timeout: 20))
        XCTAssertTrue(app.staticTexts["回收站为空"].waitForExistence(timeout: 20))
        XCTAssertTrue(app.staticTexts["已永久删除《Orbit2》的本机副本"].waitForExistence(timeout: 15))
        try checkpoint("b-purged")
        mark("b-purged")
        try tap(app.buttons["collection-back"])
        count(1, trash: 0)
        verifyRow("Orbit1", suffix: nameA + "，2-A01")
        XCTAssertFalse(app.buttons["owned-Orbit2"].exists)
    }
    func testPhoneSelectedBArchivePurgeClearsAndRetainsA() throws {
        continueAfterFailure = false
        XCUIDevice.shared.orientation = .portrait
        folder = FileManager.default.urls(for: .documentDirectory, in: .userDomainMask)[0]
            .appendingPathComponent("d04-consumer-" + UUID().uuidString, isDirectory: true)
        try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: false)
        app.launchArguments = ["-shelfAudit", "-fiveRackTest", "-d04PurgeProof", "-emptyRecents"]
        defer { app.terminate() }
        app.launch()
        XCTAssertTrue(app.buttons["enter-library"].waitForExistence(timeout: 60))
        try tap(app.buttons["enter-library"])
        XCTAssertTrue(app.buttons["enter-library"].waitForNonExistence(timeout: 100))
        XCTAssertTrue(manage.waitForExistence(timeout: 45))
        try tap(levels)
        try query("Orbit")
        for (code,title) in [("2-A01","Orbit1"),("2-B01","Orbit2")] {
            let hit = app.buttons["level-book-" + code]
            XCTAssertTrue(hit.waitForExistence(timeout: 15))
            XCTAssertTrue(hit.label.contains(title) && hit.label.contains(code), hit.label)
        }
        let b = app.buttons["level-rack-5"]
        XCTAssertTrue(b.waitForExistence(timeout: 15))
        XCTAssertTrue(b.label.contains(nameB) && b.label.contains("1 册"))
        try lower(b)
        XCTAssertTrue(app.buttons["levels-close"].waitForNonExistence(timeout: 20))
        try openDrawer()
        verifyZone(0, nameA, enabled: true, value: "前往")
        verifyZone(1, nameB, enabled: true, value: "已到馆")
        XCTAssertEqual(app.buttons["volume-1"].label, "Orbit2")
        try checkpoint("b-selected")
        mark("b-selected")
        try tap(manage)
        count(2, trash: 0)
        verifyRow("Orbit1", suffix: nameA + "，2-A01")
        verifyRow("Orbit2", suffix: nameB + "，2-B01")
        try archiveB()
        count(1, trash: 1)
        XCTAssertTrue(app.buttons["owned-Orbit2"].waitForNonExistence(timeout: 15))
        verifyRow("Orbit1", suffix: nameA + "，2-A01")
        try checkpoint("b-archived")
        mark("b-archived")
        // Do not dismiss outer management between archive and nested purge.
        try purgeBFromNestedRecycle()
        try closeInventory()
        try verifyUpper(selected: nil)
        try checkpoint("b-cleared")
        mark("b-cleared")
        try tap(levels)
        XCTAssertTrue(app.staticTexts["当前第 2 层 · 共 2 层"].waitForExistence(timeout: 15))
        XCTAssertFalse(app.buttons["上楼"].isEnabled)
        try query("2-B01")
        XCTAssertTrue(app.staticTexts["没有匹配的书架"].waitForExistence(timeout: 15))
        XCTAssertFalse(app.buttons["level-book-2-B01"].exists || app.buttons["level-rack-5"].exists)
        try tap(app.buttons["清空筛选"])
        try query("2-A01")
        let survivor = app.buttons["level-book-2-A01"]
        XCTAssertTrue(survivor.waitForExistence(timeout: 15))
        XCTAssertTrue(survivor.label.contains("Orbit1") && survivor.label.contains("2-A01"))
        try lower(app.buttons["level-rack-4"])
        XCTAssertTrue(app.buttons["levels-close"].waitForNonExistence(timeout: 20))
        try verifyUpper(selected: 0)
        // Unchanged management round trip must preserve explicit valid A selection.
        try tap(manage)
        count(1, trash: 0)
        verifyRow("Orbit1", suffix: nameA + "，2-A01")
        try closeInventory()
        try verifyUpper(selected: 0)
        try checkpoint("a-retained")
        mark("a-retained")
    }
}
