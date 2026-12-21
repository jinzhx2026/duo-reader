import XCTest

final class CitationDecisionTests: XCTestCase {
    @MainActor func testChoices() {
        continueAfterFailure = false
        let app = XCUIApplication()
        func tap(_ id: String) {
            let button = app.buttons[id].firstMatch
            XCTAssertTrue(button.waitForExistence(timeout: 35), app.debugDescription)
            button.tap()
        }
        func expect(_ confirmed: Bool) {
            let id = confirmed ? "decision-revoke" : "decision-confirm"
            XCTAssertTrue(app.buttons[id].waitForExistence(timeout: 20), app.debugDescription)
            XCTAssertFalse(app.buttons[confirmed ? "decision-confirm" : "decision-revoke"].exists)
        }
        func choose(_ label: String) {
            let alert = app.alerts.firstMatch
            XCTAssertTrue(alert.waitForExistence(timeout: 10))
            alert.buttons[label].tap()
            XCTAssertTrue(alert.waitForNonExistence(timeout: 10))
        }
        func open(seed: Bool, confirmed: Bool) {
            app.launchArguments = ["-storeProbe", "-f04Atlas", seed ? "-f04Invalid" : "-f04ResumeDecision"]
            app.launch()
            tap("library-atlas")
            tap("atlas-citations")
            tap("citation-pair")
            expect(confirmed)
        }
        func blocked() {
            let error = app.descendants(matching: .any)
                .matching(NSPredicate(format: "label CONTAINS %@", "无法核对两侧出处")).firstMatch
            XCTAssertTrue(error.waitForExistence(timeout: 20), app.debugDescription)
            XCTAssertFalse(app.buttons["decision-confirm"].exists || app.buttons["decision-revoke"].exists)
        }
        open(seed: true, confirmed: false)
        tap("decision-confirm")
        choose("取消")
        expect(false)
        tap("fixture-right")
        tap("decision-confirm")
        choose("确认建议")
        blocked()
        tap("fixture-restore")
        tap("citation-back")
        tap("citation-pair")
        expect(false)
        tap("decision-confirm")
        choose("确认建议")
        expect(true)
        app.terminate()

        open(seed: false, confirmed: true)
        tap("fixture-archive")
        blocked()
        tap("fixture-recover")
        expect(true)
        tap("decision-revoke")
        choose("取消")
        expect(true)
        tap("decision-revoke")
        choose("撤销确认")
        expect(false)
        app.terminate()

        open(seed: false, confirmed: false)
        tap("fixture-archive")
        blocked()
        tap("fixture-recover")
        expect(false)
        tap("citation-close")
        XCTAssertTrue(app.buttons["atlas-citations"].waitForExistence(timeout: 15))
        app.terminate()
        app.launchArguments = ["-storeProbe", "-f04After"]
        app.launch()
        XCTAssertTrue(app.staticTexts["citation-unchanged"].waitForExistence(timeout: 25))
        app.terminate()
    }
}
