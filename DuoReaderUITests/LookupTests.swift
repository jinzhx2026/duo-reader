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
            let shot = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
            shot.name = name
            shot.lifetime = .keepAlways
            add(shot)
        }
        pilot.tap()
        XCTAssertEqual(pilot.label, "暂停环游")
    }

    func testSelectedBookReturnsToShelf() {
        let app = XCUIApplication()
        app.launchArguments = ["-nosplash"]
        app.launch()
        let book = app.buttons["volume-2"]
        guard book.waitForExistence(timeout: 25) else {
            XCTFail("No shelf selection available")
            return
        }
        XCTAssertEqual(book.label, "夜行手记")
        book.tap()
        let dot = app.buttons["controls"]
        guard dot.waitForExistence(timeout: 20) else {
            XCTFail("Reading did not start after taking the book")
            return
        }
        XCTAssertFalse(app.buttons["返回书架"].exists)
        XCTAssertFalse(app.buttons["目录"].exists)
        XCTAssertTrue(app.staticTexts["《夜行手记》·苏蔓青"].exists)
        let page = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        page.name = "reading-after-flight"
        page.lifetime = .keepAlways
        add(page)
        dot.tap()
        app.buttons["返回书架"].tap()
        XCTAssertTrue(book.waitForExistence(timeout: 18))
        XCTAssertTrue(dot.waitForNonExistence(timeout: 6))
        let shelf = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        shelf.name = "shelf-after-return"
        shelf.lifetime = .keepAlways
        add(shelf)
        app.buttons["飞出"].tap()
        XCTAssertEqual(app.staticTexts["search-result"].label, "请输入书名或作者")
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
