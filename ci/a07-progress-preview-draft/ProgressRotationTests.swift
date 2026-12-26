import UIKit
import XCTest

/// Fresh disposable iPhone, actual library and original page reader.
/// No synthetic display, defaults injection, or direct app callback.
@MainActor final class ProgressRotationTests: XCTestCase {
    func testRealPhoneScrubRotationCancelConfirmAndReopen() throws {
        continueAfterFailure = false
        let app = XCUIApplication()
        app.launchArguments = ["-nosplash", "-hingeFeedback"]
        let device = XCUIDevice.shared
        device.orientation = .portrait
        defer { app.terminate(); device.orientation = .portrait }
        let dot = app.buttons["controls"]
        let slider = app.sliders["阅读进度"]
        func tap(_ element: XCUIElement) {
            XCTAssertTrue(element.waitForExistence(timeout: 20))
            XCTAssertTrue(element.wait(for: \.isHittable, toEqual: true, timeout: 10))
            element.tap()
        }
        func openBook() {
            app.launch()
            tap(app.buttons["volume-2"])
            XCTAssertTrue(dot.waitForExistence(timeout: 40))
        }
        func verify(_ page: Int, landscape: Bool) {
            XCTAssertTrue(dot.waitForExistence(timeout: 20))
            let predicate = NSPredicate { _, _ in
                let feedback = dot.value as? String ?? ""
                return (app.frame.width > app.frame.height) == landscape &&
                    feedback.contains("axis=none") && feedback.contains("anchor=\(page) pages=\(page)") &&
                    !feedback.contains("source=fixture") && !feedback.contains("source=phoneFixture")
            }
            let ready = XCTNSPredicateExpectation(predicate: predicate, object: nil)
            XCTAssertEqual(XCTWaiter.wait(for: [ready], timeout: 20), .completed)
            XCTAssertTrue(app.staticTexts["page-\(page)"].waitForExistence(timeout: 10))
        }
        func tools(_ name: String) {
            if !app.buttons[name].exists { tap(dot) }
            tap(app.buttons[name])
        }
        func scrub() {
            tools("目录")
            XCTAssertTrue(slider.waitForExistence(timeout: 12))
            slider.adjust(toNormalizedSliderPosition: 1)
            XCTAssertTrue(app.staticTexts["第 12 / 12 页"].waitForExistence(timeout: 8))
        }
        func atlas(_ count: Int) {
            tools("星图")
            let scope = app.staticTexts["atlas-scope"]
            XCTAssertTrue(scope.waitForExistence(timeout: 15))
            XCTAssertTrue(scope.label.contains("已翻阅 \(count) 页"), scope.label)
            tap(app.buttons["atlas-close"])
            XCTAssertTrue(scope.waitForNonExistence(timeout: 12))
        }
        openBook()
        verify(1, landscape: false)
        scrub()
        tap(app.buttons["取消"])
        XCTAssertTrue(slider.waitForNonExistence(timeout: 12))
        verify(1, landscape: false)
        scrub()
        device.orientation = .landscapeLeft
        XCTAssertTrue(slider.waitForNonExistence(timeout: 20))
        verify(1, landscape: true)
        scrub()
        device.orientation = .portrait
        XCTAssertTrue(slider.waitForNonExistence(timeout: 20))
        verify(1, landscape: false)
        atlas(1)
        scrub()
        tap(app.buttons["完成"])
        XCTAssertTrue(slider.waitForNonExistence(timeout: 12))
        verify(12, landscape: false)
        atlas(2)
        app.terminate()
        openBook()
        verify(12, landscape: false)
        atlas(2)
    }
}
