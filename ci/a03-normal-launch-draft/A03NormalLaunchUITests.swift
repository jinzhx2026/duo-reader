import XCTest

/// Actual normal sample-book UI and native geometry. No viewport/reader/reset flags.
@MainActor final class A03NormalLaunchUITests: XCTestCase {
    func testNormalFixedContinuousAnchorRoundTrip() throws {
        continueAfterFailure = false
        let app = XCUIApplication()
        app.launchArguments = []
        XCUIDevice.shared.orientation = .portrait
        let folder = FileManager.default.urls(for: .documentDirectory, in: .userDomainMask)[0]
            .appendingPathComponent("a03-normal-" + UUID().uuidString, isDirectory: true)
        try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: false)
        func now() -> Double { Date().timeIntervalSince1970 }
        func signal(_ name: String) throws {
            let request = folder.appendingPathComponent(name + ".json")
            let ack = folder.appendingPathComponent(name + ".ack")
            XCTAssertFalse(FileManager.default.fileExists(atPath: request.path))
            try JSONSerialization.data(withJSONObject: ["phase": name, "epoch": now()], options: [.sortedKeys]).write(to: request, options: .atomic)
            let limit = ProcessInfo.processInfo.systemUptime + 55
            while !FileManager.default.fileExists(atPath: ack.path) {
                guard ProcessInfo.processInfo.systemUptime < limit else { throw NSError(domain: "A03NormalHostACK", code: 1) }
                RunLoop.current.run(until: Date().addingTimeInterval(0.1))
            }
            print("A03_NORMAL_ACK", name, now())
        }
        func ready(_ name: String, disabled: Bool = false) -> XCUIElement {
            let item = app.buttons[name]
            XCTAssertTrue(item.waitForExistence(timeout: 35), name)
            if disabled { XCTAssertFalse(item.isEnabled, name) }
            else {
                XCTAssertTrue(item.wait(for: \.isHittable, toEqual: true, timeout: 20), name)
                XCTAssertTrue(item.isEnabled, name)
            }
            return item
        }
        func tap(_ name: String) { ready(name).tap(); print("A03_NORMAL_TAP", name, now()) }
        func mark(_ name: String) { print("A03_NORMAL_UI", name, now()) }
        func geometry(_ ids: [String], disabled: Set<String> = []) {
            let bounds = app.frame
            var frames: [CGRect] = []
            for name in ids {
                let frame = ready(name, disabled: disabled.contains(name)).frame
                XCTAssertTrue(bounds.insetBy(dx: -1, dy: -1).contains(frame), name)
                XCTAssertGreaterThanOrEqual(min(frame.width, frame.height), 43.9, name)
                XCTAssertTrue(frames.allSatisfy { $0.insetBy(dx: 0.5, dy: 0.5).intersection(frame.insetBy(dx: 0.5, dy: 0.5)).isNull }, name)
                frames.append(frame)
            }
        }
        let fixed = ["返回书架", "listen-now", "page-note", "目录", "reading-appearance", "星图", "controls"]
        let flow = ["flow-shelf", "listen-now", "flow-pins", "flow-original", "flow-previous", "flow-next", "flow-settings", "flow-focus"]
        let ink = "雾港的最后一班渡船刚走，栈桥上只剩下替人看行李的老陈。"
        func fixedAnchor() {
            XCTAssertTrue(app.staticTexts["page-2"].waitForExistence(timeout: 35))
            XCTAssertFalse(app.staticTexts["page-1"].exists)
            let p = app.staticTexts.matching(identifier: "ink-1-0")
            XCTAssertTrue(p.firstMatch.waitForExistence(timeout: 20))
            XCTAssertEqual(p.count, 1)
            XCTAssertEqual(p.firstMatch.label, ink)
            XCTAssertEqual(ready("controls").value as? String, "第 2 页")
        }
        func flowAnchor() -> String {
            let p = app.staticTexts["flow-position"]
            XCTAssertTrue(p.waitForExistence(timeout: 35))
            let v = p.value as? String ?? ""
            XCTAssertTrue(v.hasPrefix("第 ") && v.contains(" 页，共 ") && v.hasSuffix(" 页"), v)
            return v
        }

        // Recorder is already running before the real default app launch.
        try signal("record-start")
        app.launch()
        let entry = ready("enter-library")
        entry.tap(); mark("normal-enter")
        XCTAssertTrue(entry.waitForNonExistence(timeout: 95), "actual entrance did not finish")
        XCTAssertEqual(app.state, .runningForeground)
        XCTAssertEqual(app.frame.width, 402, accuracy: 2)
        XCTAssertEqual(app.frame.height, 874, accuracy: 2)
        let card = ready("volume-0")
        XCTAssertEqual(card.label, "雾港来信")
        card.tap(); mark("normal-book")
        XCTAssertTrue(ready("controls").exists)
        XCTAssertTrue(app.staticTexts["page-1"].waitForExistence(timeout: 30))
        tap("controls"); tap("目录"); tap("jump-2")
        XCTAssertTrue(app.buttons["jump-2"].waitForNonExistence(timeout: 20))
        fixedAnchor()
        if app.buttons["listen-now"].exists { tap("controls") }
        XCTAssertTrue(app.buttons["listen-now"].waitForNonExistence(timeout: 20))
        fixedAnchor(); geometry(["controls"]); try signal("fixed-before")
        tap("controls"); geometry(fixed); fixedAnchor(); mark("fixed-open")
        tap("controls"); XCTAssertTrue(app.buttons["listen-now"].waitForNonExistence(timeout: 20))
        fixedAnchor(); geometry(["controls"]); try signal("fixed-after")
        tap("controls"); tap("目录"); tap("flow-start")
        XCTAssertTrue(app.buttons["flow-restore"].waitForExistence(timeout: 40))
        geometry(["flow-restore"]); tap("flow-restore")
        let prior = flowAnchor()
        let previous = app.buttons["flow-previous"], next = app.buttons["flow-next"]
        XCTAssertTrue(previous.waitForExistence(timeout: 20))
        XCTAssertTrue(next.waitForExistence(timeout: 20))
        var disabled = Set<String>()
        if !previous.isEnabled { disabled.insert("flow-previous") }
        if !next.isEnabled { disabled.insert("flow-next") }
        geometry(flow, disabled: disabled); try signal("flow-before")
        tap("flow-focus")
        XCTAssertTrue(app.staticTexts["flow-position"].waitForNonExistence(timeout: 20))
        XCTAssertFalse(app.buttons["flow-original"].exists)
        geometry(["flow-restore"]); mark("flow-hidden")
        tap("flow-restore"); geometry(flow, disabled: disabled)
        XCTAssertEqual(flowAnchor(), prior); try signal("flow-after")
        tap("flow-original")
        XCTAssertTrue(app.buttons["flow-restore"].waitForNonExistence(timeout: 30))
        fixedAnchor(); geometry(["controls"]); try signal("fixed-returned")
        mark("normal-final")
        try signal("record-end")
    }
}
