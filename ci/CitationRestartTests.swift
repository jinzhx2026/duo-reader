import XCTest

final class CitationRestartTests: XCTestCase {
    @MainActor func testReadingEvidence() throws {
        continueAfterFailure = false
        let app = XCUIApplication()
        for phase in ["-f04Seed", "-f04Verify"] {
            app.launchArguments = ["-storeProbe", phase]
            app.launch()
            let first = app.staticTexts["owned-ink-0"]
            XCTAssertTrue(first.waitForExistence(timeout: 45), app.debugDescription)
            XCTAssertEqual(first.label, "番茄又称西红柿。")
            let second = app.staticTexts["owned-ink-1"]
            XCTAssertTrue(second.waitForExistence(timeout: 10))
            // Allow VolumeText's real dwell task to save paragraph zero.
            Thread.sleep(forTimeInterval: 3)
            second.doubleTap()
            let editor = app.textViews["note-text"]
            XCTAssertTrue(editor.waitForExistence(timeout: 12))
            if phase == "-f04Seed" {
                editor.tap()
                editor.typeText("2048")
                app.buttons["note-save"].tap()
                XCTAssertTrue(editor.waitForNonExistence(timeout: 12))
                XCUIDevice.shared.press(.home)
                Thread.sleep(forTimeInterval: 7)
            } else {
                XCTAssertEqual(editor.value as? String, "2048")
            }
            app.terminate()
        }
        app.launchArguments = ["-storeProbe", "-f04Atlas"]
        app.launch()
        func tap(_ name: String) {
            let button = app.buttons[name].firstMatch
            XCTAssertTrue(button.waitForExistence(timeout: 35), app.debugDescription)
            button.tap()
        }
        tap("library-atlas")
        tap("atlas-citations")
        tap("citation-pair")
        for (side, title, line) in [("left", "菜园", "番茄又称西红柿。"), ("right", "词典", "西红柿又称番茄。")] {
            let quote = app.staticTexts["quote-" + side]
            XCTAssertTrue(quote.waitForExistence(timeout: 15))
            XCTAssertEqual(quote.label, line)
            tap("source-" + side)
            let original = app.staticTexts["citation-original"]
            XCTAssertTrue(original.waitForExistence(timeout: 15))
            XCTAssertEqual(original.label, line)
            XCTAssertEqual(app.staticTexts["citation-book"].label, "《" + title + "》")
            Thread.sleep(forTimeInterval: 1)
            tap("citation-back")
        }
        XCTAssertTrue(app.staticTexts["quote-left"].waitForExistence(timeout: 15))
        tap("citation-close")
        XCTAssertTrue(app.buttons["atlas-citations"].waitForExistence(timeout: 10))
        app.terminate()
        app.launchArguments = ["-storeProbe", "-f04After"]
        app.launch()
        XCTAssertTrue(app.staticTexts["citation-unchanged"].waitForExistence(timeout: 25))
        app.terminate()
    }
}
