import XCTest

/// Actual ordinary-phone first-use paper hint lifecycle. The hint is
/// intentionally AX-hidden. Observe native view lifecycle separately and
/// inspect unaltered recordings for optical visibility/no recurrence.
@MainActor
final class A02FirstHintUITests: XCTestCase {
    private let app = XCUIApplication()
    private var controls: XCUIElement { app.buttons["controls"] }
    private func tap(_ item: XCUIElement) throws {
        let ready = item.waitForExistence(timeout: 30) && item.wait(for: \.isHittable, toEqual: true, timeout: 15)
        _ = try XCTUnwrap(ready ? item : nil, "Not hittable: \(item.identifier)")
        item.tap()
    }
    private func mark(_ phase: String, _ stage: String) {
        print("A02_UI", phase, stage, Date().timeIntervalSince1970)
    }
    private func shot(_ name: String) {
        let image = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        image.name = "A02-" + name
        image.lifetime = .keepAlways
        add(image)
    }
    private func hall() throws {
        let gate = app.buttons["enter-library"]
        XCTAssertTrue(gate.waitForExistence(timeout: 60))
        try tap(gate)
        XCTAssertTrue(gate.waitForNonExistence(timeout: 100))
        XCTAssertTrue(app.frame.height > app.frame.width)
        XCTAssertTrue(app.buttons["volume-0"].waitForExistence(timeout: 60))
    }
    private func paperReady() -> Bool {
        guard controls.exists, controls.isHittable,
              controls.label == "展开阅读工具", !app.buttons["listen-now"].exists,
              !app.buttons["目录"].exists else { return false }
        let status = (controls.value as? String ?? "").split(separator: " ")
        let pages = app.staticTexts.matching(NSPredicate(format: "identifier MATCHES %@", "^page-[0-9]+$")).allElementsBoundByIndex.map(\.identifier)
        return status.contains("mode=book") && status.contains("anchor=1") &&
            status.contains("pages=1") && pages == ["page-1"]
    }
    private func openAndObserve(_ stage: String) throws {
        let book = app.buttons["volume-0"]
        XCTAssertTrue(book.waitForExistence(timeout: 60))
        XCTAssertEqual(book.label, "雾港来信")
        mark("begin", stage)
        try tap(book)
        let deadline = ProcessInfo.processInfo.systemUptime + 75
        var stable: TimeInterval?
        var middle = false
        while ProcessInfo.processInfo.systemUptime < deadline {
            if paperReady() {
                if stable == nil {
                    stable = ProcessInfo.processInfo.systemUptime
                    shot(stage + "-paper-start")
                }
                let elapsed = ProcessInfo.processInfo.systemUptime - (stable ?? 0)
                if !middle && elapsed >= 1.1 {
                    middle = true
                    shot(stage + "-timed-mid")
                }
                if elapsed >= 4.7 {
                    // Stable paper for the full source hint interval; an
                    // AX-hidden hint cannot be judged by these AX checks.
                    shot(stage + "-paper-end")
                    mark("end", stage)
                    return
                }
            } else {
                stable = nil
                middle = false
            }
            RunLoop.current.run(until: Date().addingTimeInterval(0.1))
        }
        XCTFail("Untouched paper did not remain stable for the real hint interval")
    }
    private func footerReturn(_ stage: String) throws {
        mark("begin", stage)
        try tap(controls)
        XCTAssertTrue(app.buttons["listen-now"].waitForExistence(timeout: 15))
        XCTAssertTrue(app.buttons["目录"].waitForExistence(timeout: 15))
        XCTAssertEqual(controls.label, "收起控件")
        try tap(app.buttons["返回书架"])
        XCTAssertTrue(controls.waitForNonExistence(timeout: 30))
        XCTAssertTrue(app.buttons["volume-0"].waitForExistence(timeout: 60))
        mark("end", stage)
    }

    func testPhoneFirstHintNoWarmOrColdRecurrence() throws {
        continueAfterFailure = false
        XCUIDevice.shared.orientation = .portrait
        app.launchArguments = ["-shelfAudit", "-hingeFeedback", "-a02FirstHintAudit"]
        app.launch()
        try hall()
        try openAndObserve("first-paper")
        try footerReturn("first-footer")
        try openAndObserve("warm-paper")
        try footerReturn("warm-footer")
        app.terminate()
        XCTAssertTrue(app.wait(for: .notRunning, timeout: 15))
        print("A02_COLD_TERMINATED", Date().timeIntervalSince1970)
        app.launch()
        XCTAssertEqual(app.state, .runningForeground)
        print("A02_COLD_RELAUNCHED", Date().timeIntervalSince1970)
        try hall()
        try openAndObserve("cold-paper")
    }
}
