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
        // During the gate transition XCTest can see the field in an
        // unplaced window. A hit test on that null frame raises an error.
        let search = app.textFields["book-query"]
        let submit = app.buttons["飞出"]
        let deadline = Date().addingTimeInterval(35)
        while Date() < deadline {
            if search.exists && submit.exists {
                let rect = search.frame
                let button = submit.frame
                if !rect.isEmpty && !button.isEmpty && rect.midX.isFinite && button.midX.isFinite &&
                    submit.isHittable && search.isHittable &&
                    rect.midY.isFinite && button.midY.isFinite && app.frame.intersects(rect) && app.frame.intersects(button) {
                    let scene = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
                    scene.name = "entered-library"
                    scene.lifetime = .keepAlways
                    add(scene)
                    submit.tap()
                    let result = app.staticTexts["search-result"]
                    guard result.waitForExistence(timeout: 10) else {
                        XCTFail("The first lookup did not accept a tap after the entrance")
                        return
                    }
                    XCTAssertEqual(result.label, "请输入书名或作者")
                    return
                }
            }
            Thread.sleep(forTimeInterval: 0.25)
        }
        XCTFail("Library did not become interactive after tapping the title screen")
    }
}
