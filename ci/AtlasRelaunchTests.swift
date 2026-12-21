import XCTest

final class AtlasRelaunchTests: XCTestCase {
    @MainActor func testBothExits() {
        continueAfterFailure = false
        let app = XCUIApplication()

        func log(_ phase: String, _ message: String) {
            print("F04-XC \(Date().timeIntervalSince1970) \(phase) state=\(app.state.rawValue) \(message)")
        }
        func tap(_ id: String, _ phase: String) {
            let button = app.buttons[id].firstMatch
            XCTAssertTrue(button.waitForExistence(timeout: 35), app.debugDescription)
            if id == "library-atlas" {
                let frame = button.frame
                let window = app.frame
                log(phase, "shelf candidates=\(app.buttons.matching(identifier: id).count) frame=\(frame) window=\(window) enabled=\(button.isEnabled)")
                XCTAssertTrue(button.isEnabled)
                XCTAssertFalse(frame.isEmpty)
                XCTAssertTrue(window.contains(CGPoint(x: frame.midX, y: frame.midY)))
            }
            let hit = button.wait(for: \.isHittable, toEqual: true, timeout: 20)
            log(phase, "\(id) hittable=\(hit)")
            XCTAssertTrue(hit, app.debugDescription)
            button.tap()
            log(phase, "\(id) tapped")
        }
        func launch(_ phase: String) {
            XCTAssertTrue(app.wait(for: .notRunning, timeout: 20))
            app.launchEnvironment["ATLAS_ARM"] = phase
            app.launchArguments = ["-storeProbe", "-f04Atlas", "-f04Groups",
                                   phase == "seed" ? "-f04Invalid" : "-f04ResumeDecision"]
            log(phase, "launch")
            app.launch()
            XCTAssertTrue(app.wait(for: .runningForeground, timeout: 35))
            log(phase, "foreground")
            tap("library-atlas", phase)
            XCTAssertTrue(app.buttons["atlas-citations"].waitForExistence(timeout: 30))
            log(phase, "atlas-reached")
            tap("atlas-citations", phase)
            let row = app.buttons["citation-pair"].firstMatch
            XCTAssertTrue(row.waitForExistence(timeout: 30))
            XCTAssertTrue(row.wait(for: \.isHittable, toEqual: true, timeout: 15))
            log(phase, "suggestions-reached")
        }
        launch("seed")
        tap("citation-close", "clean-exit")
        tap("atlas-close", "clean-exit")
        XCTAssertTrue(app.buttons["library-atlas"].wait(for: \.isHittable, toEqual: true, timeout: 25))
        XCUIDevice.shared.press(.home)
        XCTAssertTrue(app.wait(for: .runningBackground, timeout: 15) || app.state == .runningBackgroundSuspended)
        log("clean-exit", "terminate")
        app.terminate()

        launch("after-clean")
        // Kill in the foreground with the sheet still present. No dismiss,
        // home event, coordinate tap, sleep or process recovery in this arm.
        XCTAssertEqual(app.state, .runningForeground)
        XCTAssertTrue(app.buttons["citation-close"].exists)
        log("direct-exit", "terminate-with-visible-sheet")
        app.terminate()

        launch("after-direct")
        log("after-direct", "both-paths-complete")
        app.terminate()
    }
}
