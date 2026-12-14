import XCTest

@MainActor
final class ReaderControlsTests: XCTestCase {
    func testControlsChangeReadingState() throws {
        let app = XCUIApplication()
        app.launchArguments = ["-nosplash", "-reader", "-dockcollapsed"]
        app.launch()
        let dot = app.buttons["controls"]
        XCTAssertTrue(dot.waitForExistence(timeout: 12))
        XCTAssertFalse(app.buttons["目录"].exists)
        dot.tap()
        app.buttons["目录"].tap()
        app.buttons["jump-3"].tap()
        XCTAssertTrue(app.staticTexts["page-3"].waitForExistence(timeout: 5))
        app.buttons["bookmark"].tap()
        XCTAssertEqual(app.buttons["bookmark"].label, "移除书签")
        for label in ["字号", "纸色", "亮度"] {
            let button = app.buttons[label]
            let previous = button.value as? String
            button.tap()
            XCTAssertNotEqual(button.value as? String, previous, label)
            XCTAssertTrue(app.staticTexts["page-3"].exists)
        }
        app.buttons["进度"].tap()
        app.sliders["阅读进度"].adjust(toNormalizedSliderPosition: 0)
        app.buttons["完成"].tap()
        XCTAssertTrue(app.staticTexts["page-1"].waitForExistence(timeout: 5))
        app.buttons["目录"].tap()
        app.buttons["saved-3"].tap()
        XCTAssertTrue(app.staticTexts["page-3"].waitForExistence(timeout: 5))
        app.buttons["返回书架"].tap()
        XCTAssertTrue(app.buttons["飞出"].waitForExistence(timeout: 8))
    }
}
