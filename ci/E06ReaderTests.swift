import XCTest

@MainActor
final class E06ReaderTests: XCTestCase {
    func testEarlyBackground() {
        continueAfterFailure = false
        let app = XCUIApplication()
        let settings = XCUIApplication(bundleIdentifier: "com.apple.Preferences")
        settings.activate()
        app.launchArguments = ["-storeProbe", "-e06Seed", "-earlyBackground"]
        app.launch()
        let enter = app.buttons["early-enter"].firstMatch
        XCTAssertTrue(enter.waitForExistence(timeout: 35))
        XCTAssertTrue(enter.isHittable)
        enter.tap()
        XCTAssertTrue(settings.wait(for: .runningForeground, timeout: 12))
        XCTAssertTrue(app.wait(for: .runningBackground, timeout: 5) ||
                      app.wait(for: .runningBackgroundSuspended, timeout: 5))
        print("E06_MARK background", Date().timeIntervalSince1970)
        RunLoop.current.run(until: Date().addingTimeInterval(2))
        XCTAssertTrue(app.state == .runningBackground || app.state == .runningBackgroundSuspended)
        app.activate()
        XCTAssertTrue(app.wait(for: .runningForeground, timeout: 10))
        XCTAssertTrue(app.staticTexts["early-ok"].waitForExistence(timeout: 15))
        XCTAssertTrue(app.staticTexts["owned-ink-0"].exists)
        print("E06_MARK foreground-commit", Date().timeIntervalSince1970)
    }

    func testDwellRoundTrip() {
        continueAfterFailure = false
        let app = XCUIApplication()
        func mark(_ label: String) {
            print("E06_MARK", label, Date().timeIntervalSince1970)
        }
        func tap(_ id: String) {
            let button = app.buttons[id].firstMatch
            XCTAssertTrue(button.waitForExistence(timeout: 35), id)
            XCTAssertTrue(button.wait(for: \.isEnabled, toEqual: true, timeout: 20), id)
            XCTAssertTrue(button.wait(for: \.isHittable, toEqual: true, timeout: 20), id)
            XCTAssertFalse(button.frame.isEmpty || button.frame.isInfinite, id)
            XCTAssertTrue(app.frame.intersects(button.frame), id)
            button.tap()
            mark("tap-" + id)
        }
        func visible(_ id: String) -> XCUIElement {
            let item = app.staticTexts[id].firstMatch
            XCTAssertTrue(item.waitForExistence(timeout: 35), id)
            if id == "owned-ink-0" {
                for index in 0...3 {
                    let line = app.staticTexts["owned-ink-\(index)"].firstMatch
                    if line.exists { print("E06 geometry", index, line.frame, line.isHittable) }
                }
            }
            XCTAssertTrue(item.wait(for: \.isHittable, toEqual: true, timeout: 10), id)
            return item
        }
        let third = "__THIRD__"
        // Salience varies with extracted subjects. Only one literal sentence from page 3.
        let quotes = __WIDE__ ? [
            "第三段的灯塔指向南岸码头，守塔人翻开蓝色航海日志，逐一核对潮汐表上的记号。",
            "等到晨雾散去，他才看清两艘渔船正沿防波堤驶入港湾。"
        ] : [third]
        XCTAssertEqual(quotes.joined(), third)
        func verified() {
            for page in [1, 3] {
                XCTAssertTrue(app.buttons["source-\(page)"].waitForExistence(timeout: 20))
            }
            let matches = quotes.filter { app.staticTexts[$0].exists }
            XCTAssertEqual(matches.count, 1)
            if let exact = matches.first {
                XCTAssertEqual(app.staticTexts[exact].firstMatch.label, exact)
                print("E06 exact sentence", quotes.firstIndex(of: exact) ?? -1)
            }
            XCTAssertFalse(app.buttons["source-4"].exists)
            XCTAssertFalse(app.buttons["source-2"].exists)
            XCTAssertFalse(app.staticTexts["topic-unavailable"].exists)
        }
        func swap(_ operation: String) {
            tap("atlas-我的笔记")
            tap("e06-" + operation)
            _ = visible("e06-done-" + operation)
            tap("atlas-要点")
        }

        app.launchArguments = ["-storeProbe", "-e06Seed"]
        app.launch()
        let first = visible("owned-ink-0")
        let second = visible("owned-ink-1")
        let target = visible("owned-ink-2")
        XCTAssertEqual(target.label, third)
        RunLoop.current.run(until: Date().addingTimeInterval(3))
        let scroll = app.scrollViews.containing(.staticText, identifier: "owned-ink-2").firstMatch
        XCTAssertTrue(scroll.exists)
        let bounds = scroll.frame
        let margin = app.buttons["owned-tools"].firstMatch
        XCTAssertTrue(margin.waitForExistence(timeout: 10))
        print("E06 before", bounds, first.frame, target.frame, margin.value as? String ?? "missing")
        func measurement() -> (anchor: String, inset: CGFloat, stack: CGFloat, line: CGFloat) {
            let fields = (margin.value as? String ?? "").components(separatedBy: "|")
            guard fields.count == 5, let inset = Double(fields[1]), let stack = Double(fields[2]),
                  let line = Double(fields[3]) else {
                XCTFail("Missing reader geometry")
                return ("", -1, -1, -1)
            }
            return (fields[0], CGFloat(inset), CGFloat(stack), CGFloat(line))
        }
        func settled() -> Bool {
            (margin.value as? String)?.hasSuffix("|settled") == true
        }
        XCTAssertFalse(settled())
        let initial = measurement()
        XCTAssertEqual(initial.anchor, "anchor-0")
        XCTAssertGreaterThanOrEqual(initial.inset, 0)
        XCTAssertGreaterThan(initial.line, initial.stack)
        // At the first anchor, the padded stack starts at the visible content edge.
        // Convert global SwiftUI layout to screen coordinates via the first text.
        let visibleTop = first.frame.minY - (initial.line - initial.stack)
        print("E06 effective top", visibleTop, "scroll inset", initial.inset, "bounds", bounds)
        XCTAssertEqual(visibleTop, bounds.minY + initial.inset, accuracy: 1)
        XCTAssertTrue(bounds.contains(target.frame))
        let lower = second.frame.maxY
        let upper = target.frame.minY
        XCTAssertLessThan(lower, upper)
        XCTAssertTrue(bounds.contains(second.frame))
        // 51063778680: a slow 168 pt drag translated the content 158 pt.
        // Aim halfway across the measured whitespace, never into either line.
        let translationLoss: CGFloat = 168 - 158
        let wide = __WIDE__
        // Clear all of paragraph two and retain at least two measured short rows of three.
        let minimum = lower - visibleTop
        let maximum = target.frame.maxY - visibleTop - 2 * second.frame.height
        if wide {
            print("E06 wide displacement interval", minimum, maximum)
            XCTAssertLessThan(minimum, 118.667, "INVALID input: transit row too tall")
            XCTAssertGreaterThan(maximum, 148, "INVALID input: target too short")
        }
        let distance: CGFloat = wide ? 158 : (lower + upper) / 2 - visibleTop + translationLoss
        print("E06 gap", lower, upper, "margin", (upper - lower) / 2, "loss", translationLoss)
        print("E06 top delta", target.frame.minY - visibleTop, "drag", distance)
        XCTAssertLessThan(distance, bounds.height * 0.70)
        XCTAssertGreaterThan(distance, 0)
        // Geometry is used only for the scroll gesture. The reader must report
        // all three anchors in order, even when the middle task is cancelled.
        let start = scroll.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.70))
        print("E06 gesture begin", ProcessInfo.processInfo.systemUptime)
        mark("drag-begin")
        start.press(forDuration: 0.05, thenDragTo: start.withOffset(CGVector(dx: 0, dy: -distance)),
                    withVelocity: .slow, thenHoldForDuration: 0.25)
        mark("drag-end")
        print("E06 gesture returned", ProcessInfo.processInfo.systemUptime, margin.value as? String ?? "missing")
        let deadline = ProcessInfo.processInfo.systemUptime + 1.4
        while !settled() && ProcessInfo.processInfo.systemUptime < deadline {
            RunLoop.current.run(until: Date().addingTimeInterval(0.05))
        }
        func checkAnchor() {
            print("E06 observed", ProcessInfo.processInfo.systemUptime, margin.value as? String ?? "missing")
            XCTAssertTrue(settled(), "Expected a user interaction followed by idle")
            let current = measurement()
            let top = scroll.frame.minY + current.inset
            print("E06 after", scroll.frame, target.frame, target.frame.minY - top, current)
            XCTAssertEqual(top, visibleTop, accuracy: 1)
            for i in 1...3 {
                let line = app.staticTexts["owned-ink-\(i)"].firstMatch
                if line.exists { print("E06 settled AX", ProcessInfo.processInfo.systemUptime, i, line.frame) }
            }
            mark("anchor-check")
            if wide {
                let travel = upper - target.frame.minY
                print("E06 wide travel", travel, "visible height", target.frame.intersection(CGRect(x: bounds.minX, y: top, width: bounds.width, height: bounds.maxY - top)).height)
                XCTAssertTrue(travel > minimum && travel < maximum, "INVALID input: outside measured reading interval")
                XCTAssertTrue(target.isHittable)
                XCTAssertEqual(target.label, third)
            }
            XCTAssertEqual(current.anchor, "anchor-2")
            XCTAssertTrue(scroll.frame.intersects(target.frame))
            let offset = target.frame.minY - top
            if !wide {
                XCTAssertGreaterThan(offset, 0)
                XCTAssertLessThan(offset, upper - lower)
            }
        }
        checkAnchor()
        RunLoop.current.run(until: Date().addingTimeInterval(3))
        checkAnchor()
        tap("owned-tools")
        tap("owned-close")
        _ = visible("e06-closed")
        let board = XCUIApplication(bundleIdentifier: "com.apple.springboard")
        let settings = XCUIApplication(bundleIdentifier: "com.apple.Preferences")
        func status(_ tag: String) {
            print("E06 system", tag, ProcessInfo.processInfo.systemUptime,
                  "app", app.state.rawValue, "board", board.state.rawValue,
                  "settings", settings.state.rawValue)
        }
        func backgrounded() -> Bool {
            let state = app.state
            return state == .runningBackground || state == .runningBackgroundSuspended
        }
        status("before-home")
        XCTAssertEqual(app.state, .runningForeground)
        XCUIDevice.shared.press(.home)
        mark("home")
        status("after-home")
        if !backgrounded() && !app.wait(for: .runningBackground, timeout: 5) && !backgrounded() {
            status("home-not-confirmed")
            guard app.state == .runningForeground else { return XCTFail("Unexpected state after Home") }
            settings.activate()
            mark("settings")
            status("settings-activated")
            XCTAssertTrue(settings.wait(for: .runningForeground, timeout: 8))
        }
        XCTAssertTrue(backgrounded() || app.wait(for: .runningBackground, timeout: 5) ||
                      app.wait(for: .runningBackgroundSuspended, timeout: 8))
        status("before-terminate")
        guard backgrounded() else { return XCTFail("Refusing foreground termination") }
        app.terminate()
        XCTAssertTrue(app.wait(for: .notRunning, timeout: 10))

        app.launchArguments = ["-storeProbe", "-e06Reopen"]
        app.launch()
        XCTAssertTrue(app.wait(for: .runningForeground, timeout: 20))
        status("reopened")
        mark("reopened")
        if app.buttons["enter-library"].waitForExistence(timeout: 4) { tap("enter-library") }
        tap("library-atlas")
        tap("atlas-要点")
        verified()
        swap("replace")
        XCTAssertTrue(app.staticTexts.matching(identifier: "topic-unavailable").element(boundBy: 1)
            .waitForExistence(timeout: 20))
        for page in 1...3 {
            XCTAssertFalse(app.buttons["source-\(page)"].exists)
            XCTAssertFalse(app.buttons["write-\(page)"].exists)
        }
        XCTAssertFalse(app.staticTexts[third].exists)
        for quote in quotes { XCTAssertFalse(app.staticTexts[quote].exists) }
        swap("restore")
        verified()
        tap("source-3")
        XCTAssertEqual(visible("owned-ink-2").label, third)
        XCTAssertTrue(app.buttons["owned-tools"].waitForExistence(timeout: 10))
        XCTAssertFalse(app.buttons["owned-close"].exists)
        mark("source-verified")
    }
}
