import XCTest

@MainActor
final class EntranceTests: XCTestCase {
    func testLogoStartsEntrance() {
        let app = XCUIApplication()
        app.launch()
        let logo = app.buttons["enter-library"]
        XCTAssertTrue(logo.waitForExistence(timeout: 15))
        let capture = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        capture.name = "launch-logo"
        capture.lifetime = .keepAlways
        add(capture)
        logo.tap()
        XCTAssertTrue(logo.waitForNonExistence(timeout: 6))
        let search = app.textFields["book-query"]
        let usable = NSPredicate(format: "exists == true AND hittable == true")
        expectation(for: usable, evaluatedWith: search)
        waitForExpectations(timeout: 15)
    }
}
