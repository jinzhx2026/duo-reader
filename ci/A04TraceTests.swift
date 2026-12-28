import XCTest

@MainActor
final class A04TraceTests: XCTestCase {
    func testOneEPUBEntry() { exercise(entries: 1) }

    func testEPUBReentryInSameProcess() { exercise(entries: 2) }

    private func exercise(entries: Int) {
        continueAfterFailure = false
        let app = XCUIApplication()
        app.launchArguments = ["-storeProbe", "-audioEPUB"]
        app.launch()
        func tap(_ id: String) {
            let b = app.buttons[id].firstMatch
            XCTAssertTrue(b.waitForExistence(timeout: 45), id)
            XCTAssertTrue(b.wait(for: \.isHittable, toEqual: true, timeout: 20), id)
            b.tap()
        }
        let ink = app.staticTexts["owned-ink-2"].firstMatch
        XCTAssertTrue(ink.waitForExistence(timeout: 75))
        XCTAssertTrue(ink.frame.intersects(app.frame))
        let original = ink.label
        XCTAssertFalse(original.isEmpty)
        var results: [XCTWaiter.Result] = []
        for entry in 1...entries {
            XCTAssertTrue(ink.frame.intersects(app.frame))
            tap("owned-tools")
            tap("listen-now")
            let line = app.staticTexts["lamp-line"].firstMatch
            XCTAssertTrue(line.waitForExistence(timeout: 30))
            XCTAssertTrue(line.label == original)
            let position = app.staticTexts["lamp-position"].firstMatch
            XCTAssertTrue(position.waitForExistence(timeout: 10))
            XCTAssertTrue((position.value as? String)?.hasPrefix("第 3 页，") == true)
            let play = app.buttons["lamp-play"].firstMatch
            XCTAssertTrue(play.waitForExistence(timeout: 20))
            let observed = XCTNSPredicateExpectation(predicate: NSPredicate(
                format: "value CONTAINS %@ OR label == %@", "已跟读", "语音已中断，点击播放继续"), object: position)
            let result = XCTWaiter.wait(for: [observed], timeout: 330)
            let reset = position.wait(for: \.label, toEqual: "语音已中断，点击播放继续", timeout: 6)
            let stuck = play.label == "暂停"
            print("CANCEL_UI reset=\(reset) stuck=\(stuck)")
            XCTAssertEqual(line.label, original)
            XCTAssertTrue((position.value as? String)?.hasPrefix("第 3 页，") == true)
            XCTAssertEqual(play.label, "朗读")
            if reset && play.label == "朗读" {
                tap("lamp-play")
                XCTAssertTrue(play.wait(for: \.label, toEqual: "暂停", timeout: 12))
                RunLoop.current.run(until: Date().addingTimeInterval(6))
                XCTAssertEqual(line.label, original)
            }
            tap("lamp-close")
            XCTAssertTrue(ink.waitForExistence(timeout: 15))
            XCTAssertTrue(ink.label == original)
            results.append(result)
            RunLoop.current.run(until: Date().addingTimeInterval(2))
            XCTAssertTrue(reset && !stuck, "Current cancellation must reset playback")
        }
        // Allow a post-close checkpoint on the diagnostic writer only.
        RunLoop.current.run(until: Date().addingTimeInterval(2))
        if entries == 2 {
            XCTAssertEqual(results, [.completed, .completed], "Both entries must show follow-along")
        }
    }
}
