import XCTest

@MainActor
final class ReadingModeVideoTests: XCTestCase {
    func testOpenCompareAndResume() throws {
        let app = XCUIApplication()
        app.launchArguments = ["-nosplash", "-reader", "-openingLab", "-folioLab", "-hingeFeedback", "-studySample"]
        app.launch()
        let dot = app.buttons["controls"]
        let first = app.staticTexts["page-1"]
        let second = app.staticTexts["page-2"]
        guard dot.waitForExistence(timeout: 35) else { XCTFail("No reader after opening"); return }

        func verify(_ mode: String, _ pages: String) {
            let state = dot.value as? String ?? ""
            print("FOLIO VIDEO \(state)")
            let fields = Set(state.split(separator: " ").map(String.init))
            for token in ["source=fixture", "anchor=2", "pages=" + pages, "mode=" + mode] {
                XCTAssertTrue(fields.contains(token), state)
            }
            XCTAssertTrue(second.exists)
            XCTAssertEqual(first.exists, mode == "book")
            if mode == "book" {
                XCTAssertLessThan(first.frame.maxX, second.frame.minX)
            } else {
                XCTAssertGreaterThan(second.frame.midX, app.frame.midX)
                XCTAssertLessThan(app.buttons["atlas-close"].frame.midX, app.frame.midX)
            }
            RunLoop.current.run(until: Date().addingTimeInterval(0.8))
        }
        verify("book", "1,2")
        for mode in ["notes", "atlas"] {
            dot.tap()
            app.buttons["compare-" + mode].tap()
            let close = app.buttons["atlas-close"]
            guard close.waitForExistence(timeout: 8) else { XCTFail("Missing partner pane"); return }
            verify(mode, "2")
            close.tap()
            XCTAssertTrue(first.waitForExistence(timeout: 8))
            verify("book", "1,2")
        }
    }
    func testSwitchDuringComparisonAndScrub() {
        continueAfterFailure = false
        let app = XCUIApplication()
        app.launchArguments = ["-nosplash", "-reader", "-folioLab", "-switchLab", "-hingeFeedback", "-studySample"]
        app.launch()
        let dot = app.buttons["controls"]
        let next = app.buttons["next-pose"]
        let partner = app.buttons["atlas-close"]
        let slider = app.sliders["阅读进度"]
        XCTAssertTrue(dot.waitForExistence(timeout: 45))

        func verify(_ posture: String, _ axis: String, _ mode: String, _ anchor: Int, _ pages: String) {
            let expected = ["source=fixture", "status=" + posture, "axis=" + axis,
                            "mode=" + mode, "anchor=\(anchor)", "pages=" + pages]
            let limit = Date().addingTimeInterval(10)
            var state = ""
            repeat {
                RunLoop.current.run(until: Date().addingTimeInterval(0.25))
                state = dot.value as? String ?? ""
                let fields = Set(state.components(separatedBy: " "))
                if fields.isSuperset(of: expected) { break }
            } while Date() < limit
            print("SWITCH VIDEO \(state)")
            XCTAssertTrue(Set(state.components(separatedBy: " ")).isSuperset(of: expected), state)
            XCTAssertTrue(app.staticTexts["page-\(anchor)"].exists)
            XCTAssertEqual(partner.exists, mode != "book")
            RunLoop.current.run(until: Date().addingTimeInterval(0.45))
        }
        func scrub() {
            dot.tap()
            app.buttons["进度"].tap()
            XCTAssertTrue(slider.waitForExistence(timeout: 8))
            slider.adjust(toNormalizedSliderPosition: 1)
            XCTAssertTrue(app.staticTexts["第 12 / 12 页"].waitForExistence(timeout: 8))
        }
        for mode in ["atlas", "notes"] {
            verify("open", "vertical", "book", 2, "1,2")
            dot.tap()
            app.buttons["compare-" + mode].tap()
            verify("open", "vertical", mode, 2, "2")
            next.tap()
            verify("partial", "vertical", mode, 2, "2")
            next.tap()
            verify("open", "vertical", mode, 2, "2")
            next.tap()
            verify("partial", "horizontal", mode, 2, "2")
            next.tap()
            verify("closed", "none", "book", 2, "2")
            next.tap()
        }
        verify("open", "vertical", "book", 2, "1,2")
        for closed in [true, false] {
            scrub()
            app.buttons["switch-sheet"].tap()
            XCTAssertTrue(slider.waitForNonExistence(timeout: 10))
            if closed { verify("closed", "none", "book", 2, "2") }
            else { verify("open", "vertical", "book", 2, "1,2") }
        }
        scrub()
        app.buttons["完成"].tap()
        XCTAssertTrue(slider.waitForNonExistence(timeout: 10))
        verify("open", "vertical", "book", 12, "11,12")
        for _ in 0..<4 { next.tap() }
        verify("closed", "none", "book", 12, "12")
        next.tap()
        verify("open", "vertical", "book", 12, "11,12")
    }
}
