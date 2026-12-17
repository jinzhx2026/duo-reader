import XCTest

@MainActor
final class TurnVideoTests: XCTestCase {
    func testCoverTurns() { exercise(spread: false) }
    func testSpreadTurns() { exercise(spread: true) }

    private func exercise(spread: Bool) {
        let app = XCUIApplication()
        app.launchArguments = ["-nosplash", "-reader", "-hingeFeedback", "-turnAudit"]
        if spread { app.launchArguments += ["-folioLab"] }
        app.launch()
        let dot = app.buttons["controls"]
        guard dot.waitForExistence(timeout: 30) else { XCTFail("Reader missing"); return }
        func check(_ expected: String) {
            let deadline = Date().addingTimeInterval(8)
            var state = ""
            repeat {
                RunLoop.current.run(until: Date().addingTimeInterval(0.25))
                state = dot.value as? String ?? ""
                let fields = Set(state.split(separator: " ").map(String.init))
                if fields.contains("pages=" + expected) && fields.contains(spread ? "source=fixture" : "source=api") {
                    print("TURN VIDEO \(state)")
                    return
                }
            } while Date() < deadline
            XCTFail("Expected \(expected), got \(state)")
        }
        func drag(_ start: CGFloat, _ end: CGFloat, _ height: CGFloat, _ expected: String) {
            let a = app.coordinate(withNormalizedOffset: CGVector(dx: start, dy: height))
            let b = app.coordinate(withNormalizedOffset: CGVector(dx: end, dy: height))
            a.press(forDuration: 0.15, thenDragTo: b, withVelocity: .slow, thenHoldForDuration: 0.48)
            RunLoop.current.run(until: Date().addingTimeInterval(0.65))
            check(expected)
        }
        let upper: CGFloat = spread ? 0.28 : 0.15
        let lower: CGFloat = spread ? 0.61 : 0.84
        check(spread ? "1,2" : "1")
        RunLoop.current.run(until: Date().addingTimeInterval(1))
        // Start on visible paper, clear of the Duo system toolbar.
        let right: CGFloat = spread ? 0.92 : 0.76
        drag(right, 0.12, lower, spread ? "3,4" : "2")
        drag(right, right - 0.11, upper, spread ? "3,4" : "2")
        drag(right, 0.12, upper, spread ? "5,6" : "3")
        drag(0.08, 0.88, lower, spread ? "3,4" : "2")
        drag(0.08, 0.88, upper, spread ? "1,2" : "1")
        // Release immediately at speed. No hold and no post-drag sleep
        // between these two gestures. XCTest may still wait for app idle.
        func flick(_ a: CGFloat, _ b: CGFloat) {
            let from = app.coordinate(withNormalizedOffset: CGVector(dx: a, dy: lower))
            let to = app.coordinate(withNormalizedOffset: CGVector(dx: b, dy: lower))
            from.press(forDuration: 0.06, thenDragTo: to, withVelocity: .fast, thenHoldForDuration: 0)
        }
        flick(right, 0.20)
        flick(right, 0.20)
        check(spread ? "5,6" : "3")
        flick(0.08, 0.80)
        check(spread ? "3,4" : "2")
        RunLoop.current.run(until: Date().addingTimeInterval(1))
    }
}
