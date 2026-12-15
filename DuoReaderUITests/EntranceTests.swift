import XCTest

@MainActor
final class EntranceTests: XCTestCase {
    func testTitleScreenStartsEntrance() {
        let app = XCUIApplication()
        app.launch()
        let entry = app.buttons["enter-library"]
        guard entry.waitForExistence(timeout: 15) else {
            XCTFail("Entry unavailable at launch, state=\(app.state.rawValue)")
            return
        }
        XCTAssertFalse(app.textFields["book-query"].exists)
        entry.tap()
        XCTAssertTrue(entry.waitForNonExistence(timeout: 50))
        // Wait for the real UIKit frames. XCTest can report isHittable
        // false while the RealityView behind the controls keeps moving.
        // Inject a screen touch once, then require the app's response.
        let search = app.textFields["book-query"]
        let submit = app.buttons["飞出"]
        let deadline = Date().addingTimeInterval(35)
        while Date() < deadline {
            if search.exists && submit.exists {
                let rect = search.frame
                let button = submit.frame
                let window = app.frame
                if !rect.isEmpty && !button.isEmpty && window.contains(rect) && window.contains(button) &&
                    rect.midX.isFinite && rect.midY.isFinite && button.midX.isFinite && button.midY.isFinite {
                    let scene = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
                    scene.name = "entered-library"
                    scene.lifetime = .keepAlways
                    add(scene)
                    let center = CGVector(dx: button.midX - window.minX, dy: button.midY - window.minY)
                    app.coordinate(withNormalizedOffset: .zero).withOffset(center).tap()
                    let result = app.staticTexts["search-result"]
                    guard result.waitForExistence(timeout: 10) else {
                        XCTFail("The first lookup did not accept a tap after the entrance")
                        return
                    }
                    XCTAssertEqual(result.label, "请输入书名或作者")
                    let response = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
                    response.name = "first-lookup"
                    response.lifetime = .keepAlways
                    add(response)
                    return
                }
            }
            Thread.sleep(forTimeInterval: 0.25)
        }
        XCTFail("Library did not place the search controls in the window after entry")
    }
}
