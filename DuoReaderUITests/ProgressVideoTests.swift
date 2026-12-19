import XCTest

@MainActor
final class ProgressVideoTests: XCTestCase {
    func testScrubAndRelaunch() {
        let app = XCUIApplication()
        // Keep the real library, persistence, page renderer and hinge listener.
        app.launchArguments = ["-nosplash", "-hingeFeedback"]
        let dot = app.buttons["controls"]
        func openBook() {
            app.launch()
            let volume = app.buttons["volume-2"]
            XCTAssertTrue(volume.waitForExistence(timeout: 60))
            volume.tap()
            XCTAssertTrue(dot.waitForExistence(timeout: 40))
        }
        func verify(_ page: Int) {
            let footer = app.staticTexts["page-\(page)"]
            XCTAssertTrue(footer.waitForExistence(timeout: 10))
            let state = dot.value as? String ?? ""
            print("PROGRESS VIDEO \(state)")
            XCTAssertTrue(state.contains("source=api") && state.contains("status=closed"))
            XCTAssertTrue(state.contains("anchor=\(page) pages=\(page)"))
        }
        func scrub(_ confirmation: String) {
            app.buttons["目录"].tap()
            let slider = app.sliders["阅读进度"]
            XCTAssertTrue(slider.waitForExistence(timeout: 8))
            slider.adjust(toNormalizedSliderPosition: 1)
            XCTAssertTrue(app.staticTexts["第 12 / 12 页"].waitForExistence(timeout: 6))
            app.buttons[confirmation].tap()
            XCTAssertTrue(slider.waitForNonExistence(timeout: 8))
        }
        func verifyAtlas(_ count: Int) {
            if !app.buttons["星图"].exists { dot.tap() }
            app.buttons["星图"].tap()
            let scope = app.staticTexts["atlas-scope"]
            XCTAssertTrue(scope.waitForExistence(timeout: 10))
            print("PROGRESS ATLAS \(scope.label)")
            XCTAssertTrue(scope.label.contains("已翻阅 \(count) 页"))
            app.buttons["atlas-close"].tap()
            XCTAssertTrue(scope.waitForNonExistence(timeout: 8))
        }
        openBook()
        verify(1)
        dot.tap()
        scrub("取消")
        verify(1)
        verifyAtlas(1)
        scrub("完成")
        verify(12)
        verifyAtlas(2)
        app.terminate()
        openBook()
        verify(12)
        dot.tap()
        verifyAtlas(2)
    }
}
