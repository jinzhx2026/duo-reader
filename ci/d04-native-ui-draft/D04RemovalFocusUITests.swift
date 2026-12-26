import XCTest
#if HAS_XCUI_HINGE
import XCUIAutomation
#endif

/// Existing isolated -twinProof real catalog and two local synthetic TXT
/// originals; every mutation after launch uses actual visible application UI.
@MainActor final class D04RemovalFocusUITests: XCTestCase {
    private let app = XCUIApplication()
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
        print("D04_UI_STAGE \(stage) \(Date().timeIntervalSince1970)")
        let shot = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        shot.name = "D04-" + stage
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
    private func archive(_ n: Int) throws {
        try tap(app.buttons["batch-start"])
        let id = String(repeating: "0", count: 63) + String(n)
        let row = app.buttons["batch-item-" + id]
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
    private func run(removeSelected: Bool) throws {
        continueAfterFailure = false
        app.launchArguments = ["-shelfAudit", "-hingeFeedback", "-fiveRackTest", "-twinProof", "-emptyRecents"]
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
        let selected = removeSelected ? 1 : 0
        let tile = app.buttons["level-rack-\(4 + selected)"]
        XCTAssertTrue(tile.waitForExistence(timeout: 15))
        XCTAssertTrue(tile.label.contains(removeSelected ? nameB : nameA) && tile.label.contains("1 册"))
        try lower(tile)
        XCTAssertTrue(app.buttons["levels-close"].waitForNonExistence(timeout: 20))
        try openDrawer()
        verifyZone(0, nameA, enabled: true, value: selected == 0 ? "已到馆" : "前往")
        verifyZone(1, nameB, enabled: true, value: selected == 1 ? "已到馆" : "前往")
        XCTAssertEqual(app.buttons["volume-\(selected)"].label, removeSelected ? "Orbit2" : "Orbit1")
        mark("two-racks-selected-\(selected)")

        try tap(manage)
        count(2, trash: 0)
        verifyRow("Orbit1", suffix: nameA + "，2-A01")
        verifyRow("Orbit2", suffix: nameB + "，2-B01")
        try archive(2)
        count(1, trash: 1)
        XCTAssertTrue(app.buttons["owned-Orbit2"].waitForNonExistence(timeout: 15))
        verifyRow("Orbit1", suffix: nameA + "，2-A01")
        mark("last-B-archived")
        try closeInventory()
        // Old producer steered B even if A was selected. Combined35 suppresses
        // that; the separate consumer patch also clears a pre-existing B filter.
        try verifyUpper(selected: removeSelected ? nil : 0)
        mark("one-rack-no-B-steering")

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
        mark("directory-A-only")
        // Two independent collapse histories: existing producer case starts
        // unfiltered; new consumer case retains A until A itself disappears.
        try lower(app.buttons[removeSelected ? "level-rack-4" : "floor-1"])
        XCTAssertTrue(app.buttons["levels-close"].waitForNonExistence(timeout: 20))
        try verifyUpper(selected: removeSelected ? 0 : nil)
        try tap(manage)
        count(1, trash: 1)
        try archive(1)
        count(0, trash: 2)
        XCTAssertTrue(app.buttons["owned-Orbit1"].waitForNonExistence(timeout: 15))
        mark("last-A-archived")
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
        XCTAssertFalse(app.buttons.matching(NSPredicate(format: "label IN %@", ["Orbit1", "Orbit2"])).firstMatch.exists)
        mark("ground-unfiltered-four-racks")
    }
    func testPhoneRemoveLastBFromSurvivingA() throws {
        defer { app.terminate() }
        try run(removeSelected: false)
    }
    func testPhoneRemoveSelectedRackAndCollapse() throws {
        defer { app.terminate() }
        try run(removeSelected: true)
    }
    func testDuoCoverRemoveSelectedRackAndCollapse() throws {
        #if HAS_XCUI_HINGE
        let h = try XCTUnwrap(XCUIDevice.shared.hinge)
        let saved = h.angle
        defer { app.terminate(); h.angle = saved }
        h.angle = 0
        XCTAssertEqual(h.angle, 0, accuracy: 0.05)
        try run(removeSelected: true)
        XCTAssertEqual(h.angle, 0, accuracy: 0.05)
        #else
        XCTFail("XCUIHinge required")
        #endif
    }
}
