import XCTest

/// Native ordinary-phone paper gestures. This test observes committed pages
/// only; a separate read-only host replay must establish request intent.
@MainActor
final class B08LandingImpactUITests: XCTestCase {
    private let app = XCUIApplication()
    private var controls: XCUIElement { app.buttons["controls"] }
    private func tap(_ item: XCUIElement) throws {
        let ready = item.waitForExistence(timeout: 30) && item.wait(for: \.isHittable, toEqual: true, timeout: 15)
        _ = try XCTUnwrap(ready ? item : nil, "Not hittable: \(item.identifier)")
        item.tap()
    }
    private func stablePage(_ expected: Int) throws {
        let deadline = ProcessInfo.processInfo.systemUptime + 20
        var started: TimeInterval?
        while ProcessInfo.processInfo.systemUptime < deadline {
            let status = (controls.value as? String ?? "").split(separator: " ")
            let ids = app.staticTexts.matching(NSPredicate(format: "identifier MATCHES %@", "^page-[0-9]+$")).allElementsBoundByIndex.map(\.identifier)
            let matches = controls.exists && status.contains("mode=book")
                && status.contains(Substring("anchor=\(expected)"))
                && status.contains(Substring("pages=\(expected)"))
                && ids == ["page-\(expected)"]
            if matches {
                if started == nil { started = ProcessInfo.processInfo.systemUptime }
                // Stability covers the exact original spring duration without
                // substituting a timer for an observed page/anchor condition.
                if ProcessInfo.processInfo.systemUptime - (started ?? 0) >= 0.7 { return }
            } else { started = nil }
            RunLoop.current.run(until: Date().addingTimeInterval(0.1))
        }
        XCTFail("Expected stable page \(expected); actual \(String(describing: controls.value))")
    }
    private func mark(_ phase: String, _ stage: String, _ page: Int) {
        print("B08_UI", phase, stage, page, Date().timeIntervalSince1970)
        if phase == "end" {
            let screenshot = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
            screenshot.name = "B08-" + stage
            screenshot.lifetime = .keepAlways
            add(screenshot)
        }
    }
    private func deskQuiet(_ enabled: Bool, change: Bool) throws {
        try tap(app.buttons["library-settings"])
        XCTAssertTrue(app.staticTexts["desk-title"].waitForExistence(timeout: 15))
        try tap(app.buttons["desk-书馆"])
        let quiet = app.buttons["desk-quiet"]
        XCTAssertTrue(quiet.waitForExistence(timeout: 15))
        let initial = enabled ? "关闭" : "开启"
        let target = enabled ? "开启" : "关闭"
        if change {
            XCTAssertEqual(quiet.value as? String, initial)
            try tap(quiet)
        }
        let correct = XCTNSPredicateExpectation(predicate: NSPredicate(format: "value == %@", target), object: quiet)
        XCTAssertEqual(XCTWaiter.wait(for: [correct], timeout: 12), .completed)
        try tap(app.buttons["appearance-done"])
        XCTAssertTrue(quiet.waitForNonExistence(timeout: 15))
        print("B08_QUIET", target, Date().timeIntervalSince1970)
    }
    private func openPaper() throws {
        let volume = app.buttons["volume-0"]
        XCTAssertTrue(volume.waitForExistence(timeout: 60))
        XCTAssertEqual(volume.label, "雾港来信")
        try tap(volume)
        XCTAssertTrue(controls.waitForExistence(timeout: 60))
        try stablePage(1)
        XCTAssertFalse(app.buttons["listen-now"].exists)
    }
    private func returnToHall() throws {
        if !app.buttons["返回书架"].exists { try tap(controls) }
        try tap(app.buttons["返回书架"])
        XCTAssertTrue(controls.waitForNonExistence(timeout: 25))
        XCTAssertTrue(app.buttons["volume-0"].waitForExistence(timeout: 60))
    }
    private func drag(_ stage: String, from start: CGFloat, to end: CGFloat, y: CGFloat,
                      fast: Bool, before: Int, after: Int) throws {
        try stablePage(before)
        XCTAssertFalse(app.buttons["listen-now"].exists)
        let a = app.coordinate(withNormalizedOffset: CGVector(dx: start, dy: y))
        let b = app.coordinate(withNormalizedOffset: CGVector(dx: end, dy: y))
        mark("begin",stage,before)
        if fast {
            a.press(forDuration: 0.06, thenDragTo: b, withVelocity: .fast, thenHoldForDuration: 0)
        } else {
            a.press(forDuration: 0.15, thenDragTo: b, withVelocity: .slow, thenHoldForDuration: 1.1)
        }
        try stablePage(after)
        mark("end",stage,after)
    }

    func testPhonePaperLandingRequestIntentAndQuiet() throws {
        continueAfterFailure = false
        XCUIDevice.shared.orientation = .portrait
        app.launchArguments = ["-shelfAudit", "-hingeFeedback", "-b08ImpactAudit"]
        app.launch()
        let entry = app.buttons["enter-library"]
        XCTAssertTrue(entry.waitForExistence(timeout: 60))
        try tap(entry)
        XCTAssertTrue(entry.waitForNonExistence(timeout: 100))
        XCTAssertTrue(app.frame.height > app.frame.width)
        try deskQuiet(false, change: false)
        try openPaper()

        // Actual edge/cross positions and speed requests never stand in for
        // observed release velocity/grip. Host replay measures them separately.
        try drag("boundary", from: 0.12, to: 0.80, y: 0.50, fast: false, before: 1, after: 1)
        try drag("cancel", from: 0.76, to: 0.65, y: 0.50, fast: false, before: 1, after: 1)
        try drag("corner-slow-forward", from: 0.76, to: 0.12, y: 0.16, fast: false, before: 1, after: 2)
        try drag("center-slow-backward", from: 0.12, to: 0.80, y: 0.50, fast: false, before: 2, after: 1)
        try drag("center-slow-forward", from: 0.76, to: 0.12, y: 0.50, fast: false, before: 1, after: 2)
        try drag("center-fast-backward", from: 0.12, to: 0.80, y: 0.50, fast: true, before: 2, after: 1)
        try drag("center-fast-forward", from: 0.76, to: 0.12, y: 0.50, fast: true, before: 1, after: 2)
        try drag("reset-backward", from: 0.12, to: 0.80, y: 0.50, fast: false, before: 2, after: 1)
        try returnToHall()
        try deskQuiet(true, change: true)
        try openPaper()
        try drag("quiet-forward", from: 0.76, to: 0.12, y: 0.50, fast: true, before: 1, after: 2)
        // Restore the real disposable-app setting, no hidden defaults write.
        try returnToHall()
        try deskQuiet(false, change: true)
    }
}
