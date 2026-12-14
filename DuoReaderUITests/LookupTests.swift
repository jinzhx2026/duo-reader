import XCTest

@MainActor
final class LookupTests: XCTestCase {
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
