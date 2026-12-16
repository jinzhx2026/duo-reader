import XCTest

@MainActor
final class LookupTests: XCTestCase {
    func testRotateHallByHand() {
        let app = XCUIApplication()
        app.launchArguments = ["-nosplash"]
        app.launch()
        let pilot = app.buttons["archive-rotation"]
        guard pilot.waitForExistence(timeout: 30) else {
            XCTFail("No library rotation control")
            return
        }
        let gestures = [(0.77, 0.45, 0.21, 0.45, "hall-turn"),
                        (0.45, 0.72, 0.45, 0.23, "hall-tilt")]
        for (x, y, endX, endY, name) in gestures {
            let start = app.coordinate(withNormalizedOffset: CGVector(dx: x, dy: y))
            let end = app.coordinate(withNormalizedOffset: CGVector(dx: endX, dy: endY))
            start.press(forDuration: 0.12, thenDragTo: end)
            XCTAssertEqual(pilot.label, "旋转图书馆")
            print("SHELF \(name) \(Date().timeIntervalSince1970)")
        }
        pilot.tap()
        XCTAssertEqual(pilot.label, "暂停环游")
    }

    func testSelectedBookReturnsToShelf() {
        selectAndReturn(rotatingFirst: false)
    }

    func testSelectAfterRotation() {
        selectAndReturn(rotatingFirst: true)
    }

    private func selectAndReturn(rotatingFirst: Bool) {
        let app = XCUIApplication()
        app.launchArguments = ["-nosplash", "-shelfAudit", "-hingeFeedback"]
        app.launch()
        func mark(_ name: String) {
            print("SHELF \(name) \(Date().timeIntervalSince1970)")
        }
        let book = app.buttons["volume-2"]
        guard book.waitForExistence(timeout: 25) else {
            XCTFail("No shelf selection available")
            return
        }
        XCTAssertEqual(book.label, "夜行手记")
        mark("library-ready")
        if rotatingFirst {
            let pilot = app.buttons["archive-rotation"]
            let start = app.coordinate(withNormalizedOffset: CGVector(dx: 0.77, dy: 0.45))
            let end = app.coordinate(withNormalizedOffset: CGVector(dx: 0.21, dy: 0.45))
            start.press(forDuration: 0.12, thenDragTo: end)
            XCTAssertEqual(pilot.label, "旋转图书馆")
            mark("library-turned")
        }
        print("SHELF tap \(Date().timeIntervalSince1970)")
        book.tap()
        let dot = app.buttons["controls"]
        guard dot.waitForExistence(timeout: 20) else {
            XCTFail("Reading did not start after taking the book")
            return
        }
        XCTAssertFalse(app.buttons["返回书架"].exists)
        XCTAssertFalse(app.buttons["目录"].exists)
        XCTAssertTrue(app.staticTexts["《夜行手记》·苏蔓青"].exists)
        mark("reading-after-flight")
        let feedback = dot.value as? String ?? ""
        let hinge = XCTAttachment(string: feedback)
        hinge.name = "feedback-flight"
        hinge.lifetime = .keepAlways
        add(hinge)
        print("SHELF feedback \(feedback)")
        XCTAssertTrue(feedback.contains("source=api"))
        XCTAssertTrue(feedback.contains("mode=book"))
        mark("reading-confirmed")
        dot.tap()
        // Compare a mid-book return with the rotated path at page one.
        if !rotatingFirst {
            app.buttons["目录"].tap()
            let target = app.buttons["jump-7"]
            let row = app.buttons["jump-3"]
            XCTAssertTrue(row.waitForExistence(timeout: 6))
            if !target.isHittable { row.swipeUp() }
            guard target.waitForExistence(timeout: 6) else {
                XCTFail("Page 7 missing from contents")
                return
            }
            target.tap()
            XCTAssertTrue(target.waitForNonExistence(timeout: 6))
            if !app.buttons["返回书架"].exists { dot.tap() }
        }
        let beforeClose = dot.value as? String ?? ""
        print("SHELF before-close \(beforeClose)")
        XCTAssertTrue(beforeClose.contains(rotatingFirst ? "anchor=1 pages=1" : "anchor=7 pages=7"))
        RunLoop.current.run(until: Date().addingTimeInterval(0.8))
        app.buttons["返回书架"].tap()
        XCTAssertTrue(book.waitForExistence(timeout: 18))
        XCTAssertTrue(dot.waitForNonExistence(timeout: 6))
        mark("shelf-after-return")
        let submit = app.buttons["飞出"]
        let result = app.staticTexts["search-result"]
        XCTAssertTrue(app.textFields["book-query"].isHittable)
        XCTAssertTrue(submit.isHittable)
        XCTAssertFalse(result.exists)
        mark("shelf-before-tap")
        submit.tap()
        XCTAssertTrue(result.waitForExistence(timeout: 5))
        XCTAssertEqual(result.label, "请输入书名或作者")
        mark("shelf-search-result")
        // Re-select without relaunching. Check the same title and reading anchor.
        RunLoop.current.run(until: Date().addingTimeInterval(1))
        book.tap()
        guard dot.waitForExistence(timeout: 20) else {
            XCTFail("Could not reopen after returning the book")
            return
        }
        XCTAssertTrue(app.staticTexts["《夜行手记》·苏蔓青"].exists)
        let anchor = beforeClose.split(separator: " ").first { $0.hasPrefix("anchor=") }
        XCTAssertNotNil(anchor)
        let resumed = dot.value as? String ?? ""
        XCTAssertEqual(resumed.split(separator: " ").first { $0.hasPrefix("anchor=") }, anchor)
        print("SHELF reopened \(resumed)")
        RunLoop.current.run(until: Date().addingTimeInterval(1))
    }

    func testSearchMissStaysOnShelf() {
        let app = XCUIApplication()
        app.launchArguments = ["-nosplash"]
        app.launch()
        let field = app.textFields["book-query"]
        XCTAssertTrue(field.waitForExistence(timeout: 15))
        app.buttons["飞出"].tap()
        XCTAssertEqual(app.staticTexts["search-result"].label, "请输入书名或作者")
        field.tap()
        field.typeText("unknown-title")
        app.buttons["飞出"].tap()
        XCTAssertEqual(app.staticTexts["search-result"].label, "没有找到这本书")
        XCTAssertTrue(field.exists)
    }
}
