import XCTest

final class AtlasDisplayTests: XCTestCase {
    @MainActor func testManualGroups() {
        continueAfterFailure = false
        let app = XCUIApplication()
        func tap(_ id: String) {
            let control = app.buttons[id].firstMatch
            XCTAssertTrue(control.waitForExistence(timeout: 30), app.debugDescription)
            XCTAssertTrue(control.wait(for: \.isHittable, toEqual: true, timeout: 15), app.debugDescription)
            print("F04 tapping \(id)")
            control.tap()
        }
        func choose(_ text: String) {
            let alert = app.alerts.firstMatch
            XCTAssertTrue(alert.waitForExistence(timeout: 10))
            alert.buttons[text].tap()
            XCTAssertTrue(alert.waitForNonExistence(timeout: 10))
        }
        func closeToShelf() {
            tap("citation-close")
            tap("atlas-close")
            let atlas = app.buttons["library-atlas"].firstMatch
            XCTAssertTrue(atlas.waitForExistence(timeout: 30))
            XCTAssertTrue(atlas.wait(for: \.isHittable, toEqual: true, timeout: 20))
            XCUIDevice.shared.press(.home)
            XCTAssertTrue(app.wait(for: .runningBackground, timeout: 15) || app.state == .runningBackgroundSuspended)
            app.terminate()
            XCTAssertTrue(app.wait(for: .notRunning, timeout: 15))
        }
        func open(_ seed: Bool) {
            app.launchArguments = ["-storeProbe", "-f04Atlas", "-f04Groups", seed ? "-f04Invalid" : "-f04ResumeDecision"]
            app.launch()
            XCTAssertTrue(app.wait(for: .runningForeground, timeout: 25))
            let button = app.buttons["library-atlas"].firstMatch
            XCTAssertTrue(button.waitForExistence(timeout: 35))
            let ready = NSPredicate { _, _ in
                let frame = button.frame
                print("F04 atlas geometry \(frame) window=\(app.frame) state=\(app.state.rawValue)")
                return !frame.isEmpty && app.frame.contains(CGPoint(x: frame.midX, y: frame.midY))
            }
            XCTAssertEqual(XCTWaiter.wait(for: [XCTNSPredicateExpectation(predicate: ready, object: button)], timeout: 20), .completed)
            tap("library-atlas")
            tap("atlas-citations")
        }
        func select(_ index: Int) {
            print("F04 selecting pair \(index)")
            let row = app.buttons.matching(identifier: "citation-pair").element(boundBy: index)
            XCTAssertTrue(row.waitForExistence(timeout: 20))
            XCTAssertTrue(row.wait(for: \.isHittable, toEqual: true, timeout: 10))
            row.tap()
        }
        func expect(_ id: String) {
            XCTAssertTrue(app.buttons[id].waitForExistence(timeout: 15), app.debugDescription)
        }
        func verifyGroups(_ index: Int) {
            expect("group-undo")
            let first = app.staticTexts["manual-group-0"]
            XCTAssertTrue(first.waitForExistence(timeout: 15), app.debugDescription)
            let title = ["同组 · 番茄 / 西红柿", "同组 · 光合作用 / Photosynthesis", "分组 1 · 苹果"][index]
            XCTAssertEqual(first.label, title)
            let second = app.staticTexts["manual-group-1"]
            if index == 2 {
                if !second.exists { app.swipeUp() }
                XCTAssertTrue(second.waitForExistence(timeout: 10))
                XCTAssertEqual(second.label, "分组 2 · 苹果")
                if !app.buttons["group-undo"].isHittable { app.swipeDown() }
            } else {
                XCTAssertFalse(second.exists)
            }
        }
        open(true)
        for i in 0...2 {
            select(i)
            expect("decision-confirm")
            XCTAssertFalse(app.buttons["group-apply"].exists)
            tap("decision-confirm")
            choose("确认建议")
            expect("group-apply")
            XCTAssertTrue(app.staticTexts["manual-group-0"].waitForNonExistence(timeout: 10))
            if i == 0 {
                tap("group-apply")
                choose("取消")
                expect("group-apply")
            }
            tap("group-apply")
            choose(i == 2 ? "分开显示" : "归并显示")
            verifyGroups(i)
            tap("citation-back")
        }
        closeToShelf()

        open(false)
        for i in 0...2 {
            select(i)
            verifyGroups(i)
            if i == 0 {
                tap("group-undo")
                choose("取消")
                verifyGroups(i)
            }
            tap("group-undo")
            choose("撤销分组")
            expect("group-apply")
            expect("decision-revoke")
            XCTAssertTrue(app.staticTexts["manual-group-0"].waitForNonExistence(timeout: 10))
            tap("citation-back")
        }
        closeToShelf()
        open(false)
        for i in 0...2 {
            select(i)
            expect("group-apply")
            expect("decision-revoke")
            XCTAssertFalse(app.buttons["group-undo"].exists)
            tap("citation-back")
        }
        closeToShelf()
        app.launchArguments = ["-storeProbe", "-f04After"]
        app.launch()
        XCTAssertTrue(app.staticTexts["citation-unchanged"].waitForExistence(timeout: 25))
        app.terminate()
    }
}
