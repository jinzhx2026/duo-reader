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
}
