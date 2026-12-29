import XCTest
#if HAS_XCUI_HINGE
import XCUIAutomation
#endif

// Dormant alternate D02 UI regression. Uses only existing synthetic ninth-floor
// navigation fixture; never imports, edits, archives, deletes or opens a reader.
// This test proves UI target/cue/floor, not a directly observed live storage key.
@MainActor
final class D02HallBookResultUITests: XCTestCase {
    private let app = XCUIApplication()
    private let code = "9-A01"
    private let title = "九层定位校验册"
    private let upperRack = "技术 · 29"
    private var levels: XCUIElement { app.buttons["hall-levels"] }
    private var close: XCUIElement { app.buttons["levels-close"] }
    private var zone: XCUIElement { app.buttons["zone-0"] }
    private var menu: XCUIElement { app.buttons["library-categories"] }
    private var filter: XCUIElement { app.textFields["levels-filter"] }

    private func tap(_ item: XCUIElement) throws {
        let present = item.waitForExistence(timeout: 20)
        let ready = present && item.wait(for: \.isHittable, toEqual: true, timeout: 12)
        _ = try XCTUnwrap(ready && item.isEnabled ? item : nil, "Not enabled/hittable: \(item)")
        item.tap()
    }

    private func start() throws {
        continueAfterFailure = false
        app.launchArguments = ["-shelfAudit", "-hingeFeedback", "-ninthFloorTest"]
        app.launch()
        let gate = app.buttons["enter-library"]
        XCTAssertTrue(gate.waitForExistence(timeout: 60))
        try tap(gate)
        XCTAssertTrue(gate.waitForNonExistence(timeout: 100))
        XCTAssertTrue(levels.waitForExistence(timeout: 45))
    }

    private func openLevels(_ current: Int) throws {
        try tap(levels)
        XCTAssertTrue(app.staticTexts["当前第 \(current) 层 · 共 9 层"].waitForExistence(timeout: 12))
        XCTAssertEqual(app.buttons["上楼"].isEnabled, current < 9)
        XCTAssertEqual(app.buttons["下楼"].isEnabled, current > 1)
    }

    private func ensureZone() throws {
        if !zone.exists && menu.exists { try tap(menu) }
        XCTAssertTrue(zone.waitForExistence(timeout: 15))
    }

    private func findResult() throws -> XCUIElement {
        try tap(filter)
        filter.typeText("9-a01")
        let result = app.buttons["level-book-" + code]
        XCTAssertTrue(result.waitForExistence(timeout: 16))
        XCTAssertEqual(result.label, "定位 " + title + "，目录测试，" + code)
        XCTAssertFalse(app.buttons["level-book-9-B01"].exists)
        XCTAssertFalse(app.buttons["floor-0"].exists)
        let rack = app.buttons["level-rack-32"]
        XCTAssertTrue(rack.waitForExistence(timeout: 12))
        XCTAssertEqual(rack.label, "A 架，" + upperRack + "，藏书 1 册")
        return result
    }

    // The original Label has no dedicated AX identifier and expires after
    // 2.3 seconds. Check exact label immediately, not a coordinate or substitute.
    // If the real AX framework does not expose it, leave the failure explicit.
    private func cue(_ expected: String) {
        let label = app.descendants(matching: .any)
            .matching(NSPredicate(format: "label == %@", expected)).firstMatch
        XCTAssertTrue(label.waitForExistence(timeout: 2), "Missing exact navigation cue: \(expected)")
        XCTAssertEqual(label.label, expected)
    }

    private func locateResult() throws {
        let result = try findResult()
        // Critical difference from stock DrawerTests: tap the BOOK ROW itself,
        // never the rack tile. There is no coordinate fallback.
        try tap(result)
        cue(code + " · " + upperRack + " · " + title)
        XCTAssertTrue(close.waitForNonExistence(timeout: 15))
        try verifyTopSelection()
    }

    private func verifyTopSelection() throws {
        try ensureZone()
        XCTAssertEqual(zone.label, upperRack)
        let arrived = XCTNSPredicateExpectation(predicate: NSPredicate(format: "value == %@", "已到馆"), object: zone)
        XCTAssertEqual(XCTWaiter.wait(for: [arrived], timeout: 25), .completed)
        XCTAssertTrue(zone.isHittable)
        let first = app.buttons["volume-0"]
        XCTAssertTrue(first.waitForExistence(timeout: 15))
        XCTAssertTrue(first.wait(for: \.isHittable, toEqual: true, timeout: 12))
        XCTAssertEqual(first.label, title)
        XCTAssertFalse(app.buttons["volume-1"].exists)
        for i in 1...3 {
            let empty = app.buttons["zone-\(i)"]
            XCTAssertTrue(empty.exists && !empty.isEnabled)
            XCTAssertEqual(empty.label, "空位")
        }
    }

    private func reopenAndClose(_ current: Int) throws {
        try openLevels(current)
        try tap(close)
        XCTAssertTrue(close.waitForNonExistence(timeout: 15))
    }

    private func downAndWholeFloorHeader() throws {
        try openLevels(9)
        try tap(app.buttons["下楼"])
        cue("第 8 层 · 全层")
        XCTAssertTrue(close.waitForNonExistence(timeout: 15))
        try ensureZone()
        XCTAssertEqual(zone.label, "技术 · 25")
        XCTAssertEqual(zone.value as? String, "前往")
        try openLevels(8)
        _ = try findResult()
        // Direct header takes the whole floor, not a selected category.
        try tap(app.buttons["floor-8"])
        cue("第 9 层 · 全层")
        XCTAssertTrue(close.waitForNonExistence(timeout: 15))
        try ensureZone()
        XCTAssertEqual(zone.label, upperRack)
        XCTAssertEqual(zone.value as? String, "前往")
        try openLevels(9)
        try locateResult()
        try reopenAndClose(9)
        try verifyTopSelection()
    }

    func testPhoneHallBookResult() throws {
        try start()
        try openLevels(1)
        try locateResult()
        try reopenAndClose(9)
        try verifyTopSelection()
        try downAndWholeFloorHeader()
    }

    func testDuoHallBookResult() throws {
        #if HAS_XCUI_HINGE
        let hinge = try XCTUnwrap(XCUIDevice.shared.hinge)
        let original = hinge.angle
        defer { hinge.angle = original }
        hinge.angle = 0
        try start()
        try openLevels(1)
        try locateResult()
        let cover = app.frame.size
        XCTAssertLessThan(min(cover.width, cover.height), 550)
        for angle in [CGFloat.pi / 2, CGFloat.pi, 0] {
            hinge.angle = angle
            let deadline = Date().addingTimeInterval(12)
            while (app.frame.size == cover) != (angle == 0) && Date() < deadline {
                Thread.sleep(forTimeInterval: 0.2)
            }
            XCTAssertEqual(hinge.angle, angle, accuracy: 0.05)
            XCTAssertEqual(app.frame.size == cover, angle == 0)
            XCTAssertEqual(min(app.frame.width, app.frame.height) > 550, angle != 0)
            try verifyTopSelection()
            try reopenAndClose(9)
            try verifyTopSelection()
        }
        try downAndWholeFloorHeader()
        #else
        XCTFail("Native XCUIHinge required; no layout-lab substitute")
        #endif
    }
}
