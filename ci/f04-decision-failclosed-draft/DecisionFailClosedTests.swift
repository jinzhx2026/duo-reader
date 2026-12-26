import XCTest

final class DecisionFailClosedTests: XCTestCase {
    @MainActor private func tap(_ app: XCUIApplication, _ id: String) {
        let button = app.buttons[id].firstMatch
        XCTAssertTrue(button.waitForExistence(timeout: 30), app.debugDescription)
        XCTAssertTrue(button.wait(for: \.isHittable, toEqual: true, timeout: 15), app.debugDescription)
        button.tap()
    }
    @MainActor private func choose(_ app: XCUIApplication, _ title: String) {
        let alert = app.alerts.firstMatch
        XCTAssertTrue(alert.waitForExistence(timeout: 10))
        alert.buttons[title].tap()
        XCTAssertTrue(alert.waitForNonExistence(timeout: 10))
    }
    @MainActor private func launch(_ app: XCUIApplication, seed: Bool, fault: Bool) {
        app.launchArguments = ["-storeProbe", "-f04Atlas", "-f04Groups", seed ? "-f04Invalid" : "-f04ResumeDecision"] + (fault ? ["-f04DecisionFault"] : [])
        app.launch(); XCTAssertTrue(app.wait(for: .runningForeground, timeout: 25))
        let button = app.buttons["library-atlas"].firstMatch
        XCTAssertTrue(button.waitForExistence(timeout: 35))
        let valid = NSPredicate { _, _ in
            let f = button.frame
            print("F04 restart atlas geometry \(f) window=\(app.frame) state=\(app.state.rawValue)")
            return !f.isEmpty && app.frame.contains(CGPoint(x: f.midX, y: f.midY))
        }
        XCTAssertEqual(XCTWaiter.wait(for: [XCTNSPredicateExpectation(predicate: valid, object: button)], timeout: 20), .completed)
        tap(app, "library-atlas"); tap(app, "atlas-citations")
    }
    @MainActor private func selectAlias(_ app: XCUIApplication) {
        // Real suggestion control; exact relation label, never list index fallback.
        let rows = app.buttons.matching(identifier: "citation-pair").matching(NSPredicate(format: "label CONTAINS %@", "可能是同义词"))
        let row = rows.firstMatch
        XCTAssertTrue(row.waitForExistence(timeout: 20), app.debugDescription)
        XCTAssertEqual(rows.count, 1, app.debugDescription)
        XCTAssertTrue(row.wait(for: \.isHittable, toEqual: true, timeout: 10)); row.tap()
    }
    @MainActor func testUnreadableDecisionHidesManualGroup() {
        continueAfterFailure = false
        let app=XCUIApplication(); launch(app, seed: true, fault: true); selectAlias(app)
        tap(app,"decision-confirm");choose(app,"确认建议")
        tap(app,"group-apply");choose(app,"归并显示")
        for fault in ["fixture-decision-malformed", "fixture-decision-duplicate"] {
            let group = app.staticTexts["manual-group-0"]
            XCTAssertTrue(group.waitForExistence(timeout:15)); tap(app,fault)
            // Actual product undo, explicit alert, then the real failing store read.
            tap(app,"group-undo");choose(app,"撤销分组")
            XCTAssertTrue(app.staticTexts["无法保存本机确认记录。请重新打开建议核对。"].waitForExistence(timeout:15),app.debugDescription)
            XCTAssertTrue(group.waitForNonExistence(timeout:10));XCTAssertFalse(app.buttons["group-undo"].exists)
            XCTAssertFalse(app.buttons["decision-revoke"].exists)
            // Exact damaged bytes must still exist; test-only restore asserts this.
            tap(app,"fixture-decision-restore");tap(app,"citation-back");selectAlias(app)
            XCTAssertTrue(group.waitForExistence(timeout:15));XCTAssertTrue(app.buttons["group-undo"].exists)
        }
        tap(app,"group-undo");choose(app,"撤销分组")
        XCTAssertTrue(app.buttons["group-apply"].waitForExistence(timeout:15));XCTAssertTrue(app.buttons["decision-revoke"].exists)
        app.terminate()
    }
    @MainActor func testInterruptedSuggestionSheetReopen() {
        continueAfterFailure = false
        let app=XCUIApplication();launch(app,seed:true,fault:false); selectAlias(app)
        tap(app,"decision-confirm");choose(app,"确认建议");tap(app,"group-apply");choose(app,"归并显示")
        XCTAssertTrue(app.staticTexts["manual-group-0"].waitForExistence(timeout:15))
        tap(app,"citation-back")
        // #410 exact interrupted path: kill directly with suggestion list open;
        // no finish, atlas-close, home/background, coordinate or state bypass.
        XCTAssertTrue(app.buttons.matching(identifier:"citation-pair").firstMatch.waitForExistence(timeout:15))
        app.terminate();XCTAssertTrue(app.wait(for:.notRunning,timeout:15))
        launch(app,seed:false,fault:false);selectAlias(app)
        XCTAssertTrue(app.staticTexts["manual-group-0"].waitForExistence(timeout:15));XCTAssertTrue(app.buttons["group-undo"].exists)
        tap(app,"group-undo");choose(app,"撤销分组")
        XCTAssertTrue(app.buttons["group-apply"].waitForExistence(timeout:15));XCTAssertTrue(app.buttons["decision-revoke"].exists)
        app.terminate()
    }
}
