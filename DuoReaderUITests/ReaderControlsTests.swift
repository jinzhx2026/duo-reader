import XCTest

@MainActor
final class ReaderControlsTests: XCTestCase {
    func testControlsChangeReadingState() throws {
        let app = XCUIApplication()
        app.launchArguments = ["-nosplash", "-reader", "-paperAudit", "-hingeFeedback"]
        app.launch()
        let dot = app.buttons["controls"]
        XCTAssertTrue(dot.waitForExistence(timeout: 12))
        XCTAssertFalse(app.buttons["目录"].exists)
        func record(_ name: String, expected: String) {
            let value = dot.value as? String ?? ""
            let shot = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
            shot.name = "bookmark-\(name)"
            shot.lifetime = .keepAlways
            add(shot)
            let feedback = XCTAttachment(string: value)
            feedback.name = "bookmark-feedback-\(name)"
            feedback.lifetime = .keepAlways
            add(feedback)
            print("BOOKMARK \(name) \(value)")
            XCTAssertTrue(value.split(separator: " ").contains(Substring("anchor=\(expected)")), value)
        }
        func tap(_ name: String) throws {
            let button = app.buttons[name]
            // One tap only. Wait for the target to be placed before sending it.
            let ready = button.waitForExistence(timeout: 10) &&
                button.wait(for: \.isHittable, toEqual: true, timeout: 6)
            _ = try XCTUnwrap(ready ? button : nil, "Control unavailable: \(name)")
            button.tap()
        }
        dot.tap()
        try tap("目录")
        try tap("jump-3")
        XCTAssertTrue(app.staticTexts["page-3"].waitForExistence(timeout: 5))
        XCTAssertFalse(app.buttons["bookmark"].exists)
        if !app.buttons["reading-appearance"].exists { dot.tap() }
        try tap("reading-appearance")
        let font = app.buttons["desk-font"]
        XCTAssertTrue(font.waitForExistence(timeout: 10))
        let previous = font.value as? String
        try tap(font.isEnabled ? "desk-font" : "desk-smaller")
        XCTAssertNotEqual(font.value as? String, previous)
        let paper = app.buttons["desk-stock-薄荷"].isSelected ? "desk-stock-暖白" : "desk-stock-薄荷"
        try tap(paper)
        XCTAssertTrue(app.buttons[paper].isSelected)
        let brightness = app.sliders["亮度"]
        XCTAssertTrue(brightness.exists)
        let oldBrightness = brightness.normalizedSliderPosition
        brightness.adjust(toNormalizedSliderPosition: oldBrightness > 0.5 ? 0.25 : 0.75)
        XCTAssertNotEqual(brightness.normalizedSliderPosition, oldBrightness)
        try tap("appearance-done")
        XCTAssertTrue(app.staticTexts["page-3"].waitForExistence(timeout: 5))
        try tap("目录")
        let slider = app.sliders["阅读进度"]
        XCTAssertTrue(slider.waitForExistence(timeout: 10))
        slider.adjust(toNormalizedSliderPosition: 0)
        try tap("完成")
        XCTAssertTrue(app.staticTexts["page-1"].waitForExistence(timeout: 5))
        record("before", expected: "1")
        if !app.buttons["目录"].exists { dot.tap() }
        try tap("目录")
        try tap("jump-3")
        XCTAssertTrue(app.staticTexts["page-3"].waitForExistence(timeout: 5))
        XCTAssertFalse(app.buttons["bookmark"].exists)
        if !app.buttons["返回书架"].exists { dot.tap() }
        record("after", expected: "3")
        try tap("返回书架")
        XCTAssertTrue(app.buttons["飞出"].waitForExistence(timeout: 18))
    }
}
