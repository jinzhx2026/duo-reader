import XCTest

final class CitationInvalidationTests: XCTestCase {
    @MainActor func testVisibleSuggestion() throws {
        continueAfterFailure = false
        let app = XCUIApplication()
        app.launchArguments = ["-storeProbe", "-f04Atlas", "-f04Invalid"]
        app.launch()

        func tap(_ id: String) {
            let control = app.buttons[id].firstMatch
            XCTAssertTrue(control.waitForExistence(timeout: 30), app.debugDescription)
            control.tap()
        }
        func expectPair() {
            for (side, sentence) in [("left", "番茄又称西红柿。"), ("right", "西红柿又称番茄。")] {
                let label = app.staticTexts["quote-" + side]
                XCTAssertTrue(label.waitForExistence(timeout: 12))
                XCTAssertEqual(label.label, sentence)
            }
        }
        func expectUnavailable() {
            let message = app.descendants(matching: .any)
                .matching(NSPredicate(format: "label CONTAINS %@", "无法核对两侧出处")).firstMatch
            XCTAssertTrue(message.waitForExistence(timeout: 15), app.debugDescription)
            XCTAssertFalse(app.staticTexts["citation-original"].exists)
            XCTAssertFalse(app.staticTexts["citation-book"].exists)
            XCTAssertFalse(app.staticTexts["quote-left"].exists || app.staticTexts["quote-right"].exists)
            XCTAssertFalse(app.buttons["source-left"].exists || app.buttons["source-right"].exists)
        }
        tap("library-atlas")
        tap("atlas-citations")
        tap("citation-pair")
        for (side, opposite, line) in [("left", "right", "番茄又称西红柿。"),
                                       ("right", "left", "西红柿又称番茄。")] {
            expectPair()
            // Only the opposite volume changes. The requested sentence is intact.
            tap("fixture-" + opposite)
            XCTAssertTrue(app.buttons["fixture-restore"].waitForExistence(timeout: 5))
            tap("source-" + side)
            expectUnavailable()
            tap("citation-back")
            XCTAssertTrue(app.navigationBars["建议依据"].waitForExistence(timeout: 10))
            expectUnavailable()
            tap("fixture-restore")
            XCTAssertTrue(app.buttons["fixture-" + opposite].waitForExistence(timeout: 5))
            expectUnavailable()
            tap("citation-back")
            tap("citation-pair")
            expectPair()
            tap("source-" + side)
            let original = app.staticTexts["citation-original"]
            XCTAssertTrue(original.waitForExistence(timeout: 12))
            XCTAssertEqual(original.label, line)
            tap("citation-back")
        }
        expectPair()
        tap("fixture-archive")
        expectUnavailable()
        tap("fixture-recover")
        expectPair()
        tap("citation-close")
        XCTAssertTrue(app.buttons["atlas-citations"].waitForExistence(timeout: 10))
        XCUIDevice.shared.press(.home)
        Thread.sleep(forTimeInterval: 5)
        app.terminate()
        app.launchArguments = ["-storeProbe", "-f04After"]
        app.launch()
        XCTAssertTrue(app.staticTexts["citation-unchanged"].waitForExistence(timeout: 25))
        app.terminate()
    }
}
