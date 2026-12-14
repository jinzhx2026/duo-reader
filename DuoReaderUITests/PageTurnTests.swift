import XCTest
#if HAS_XCUI_HINGE
import XCUIAutomation
#endif

@MainActor
final class PageTurnTests: XCTestCase {
    func testLiveTurns() throws {
        #if targetEnvironment(simulator)
        #if HAS_XCUI_HINGE
        let hinge = try XCTUnwrap(XCUIDevice.shared.hinge)
        let initial = hinge.angle
        defer { hinge.angle = initial }
        let modes = [false, true]
        #else
        let modes = [false]
        #endif
        for spread in modes {
            #if HAS_XCUI_HINGE
            hinge.angle = spread ? .pi : 0
            #endif
            let app = XCUIApplication()
            app.launchArguments = ["-nosplash", "-reader"]
            app.launch()
            XCTAssertTrue(app.staticTexts["page-1"].waitForExistence(timeout: 12))
            XCTAssertEqual(app.staticTexts["page-2"].exists, spread)
            if !spread {
                let dot = app.buttons["controls"]
                XCTAssertTrue(dot.waitForExistence(timeout: 8))
                XCTAssertEqual(dot.frame.midX, app.windows.firstMatch.frame.midX, accuracy: 2,
                               "Paper is constrained to the camera safe area")
            }
            for height: CGFloat in [0.16, 0.84] {
                let left = app.coordinate(withNormalizedOffset: CGVector(dx: 0.08, dy: height))
                let right = app.coordinate(withNormalizedOffset: CGVector(dx: 0.92, dy: height))
                right.press(forDuration: 0.15, thenDragTo: left)
                // The page underneath can be visible mid-turn. Check again after settling.
                let target = app.staticTexts[spread ? "page-3" : "page-2"]
                XCTAssertTrue(target.waitForExistence(timeout: 5))
                Thread.sleep(forTimeInterval: 0.6)
                XCTAssertTrue(target.exists)
                XCTAssertFalse(app.staticTexts["page-1"].exists)
                let capture = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
                capture.name = "turn-\(spread ? "spread" : "cover")-\(height < 0.5 ? "top" : "bottom")"
                capture.lifetime = .keepAlways
                add(capture)
                left.press(forDuration: 0.15, thenDragTo: right)
                XCTAssertTrue(app.staticTexts["page-1"].waitForExistence(timeout: 5))
                Thread.sleep(forTimeInterval: 0.6)
                XCTAssertFalse(target.exists)
                XCTAssertTrue(app.staticTexts["page-1"].exists)
            }
            app.terminate()
        }
        #else
        throw XCTSkip("Hinge actuation is simulator-only")
        #endif
    }
}
