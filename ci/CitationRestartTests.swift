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
    }
}
