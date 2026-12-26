import XCTest

/// Real normal library/settings/sample-reader/Atlas UI; never requests inference.
@MainActor final class LocalInsightConsentUITests: XCTestCase {
    private let app = XCUIApplication()
    private var folder: URL!
    private let disabled = "设备端归纳未启用，可在读者服务台的「书馆」中开启。"
    private let unavailable = Set(["当前设备模型暂不支持中文。", "请先在系统设置中开启 Apple 智能。",
                                   "设备模型尚未就绪，请稍后再试。", "此设备暂时无法使用 Apple 智能。",
                                   "设备端归纳需要支持 Apple 智能的系统。"])
    private let excerpts = [
        "雾从港口漫进来的时候，灯塔的光一圈一圈扫过水面。": "雾港来信",
        "灯塔背后的山坡挡住了镇上的灯。": "夜行手记"
    ]
    private func ready(_ item: XCUIElement, timeout: TimeInterval = 20) throws {
        let ok = item.waitForExistence(timeout: timeout) && item.wait(for: \.isHittable, toEqual: true, timeout: 15)
        _ = try XCTUnwrap(ok ? item : nil, "Not hittable: \(item.identifier)")
    }
    private func waitValue(_ item: XCUIElement, _ value: String, timeout: TimeInterval) {
        let check = XCTNSPredicateExpectation(predicate: NSPredicate(format: "value == %@", value), object: item)
        XCTAssertEqual(XCTWaiter.wait(for: [check], timeout: timeout), .completed, item.identifier)
    }
    private func tap(_ id: String, timeout: TimeInterval = 20) throws {
        let item = app.buttons[id]
        try ready(item, timeout: timeout)
        item.tap()
    }
    private func launchNormal() throws {
        app.launchArguments = []
        app.launch()
        XCTAssertEqual(app.state, .runningForeground)
        try tap("enter-library", timeout: 60)
        XCTAssertTrue(app.buttons["enter-library"].waitForNonExistence(timeout: 95))
        try ready(app.buttons["library-settings"], timeout: 60)
    }
    private func coldLaunch() throws {
        app.terminate()
        XCTAssertTrue(app.wait(for: .notRunning, timeout: 15))
        try launchNormal()
    }
    private func desk(expected: Bool, change: Bool = false) throws {
        try tap("library-settings")
        XCTAssertTrue(app.staticTexts["desk-title"].waitForExistence(timeout: 15))
        XCTAssertEqual(app.staticTexts["desk-title"].label, "读者服务台")
        let item = app.buttons["desk-insights"]
        // This is the actual custom Button, not an XCTest toggle or defaults injection.
        try ready(item)
        XCTAssertEqual(item.label, "允许设备端归纳")
        let before = expected ? "开启" : "关闭"
        waitValue(item, before, timeout: 8)
        if change {
            try tap("desk-insights")
            let after = expected ? "关闭" : "开启"
            waitValue(item, after, timeout: 8)
        }
        try tap("appearance-done")
        XCTAssertTrue(item.waitForNonExistence(timeout: 12))
        try ready(app.buttons["library-settings"])
    }
    private func visit(_ index: Int, title: String) throws {
        let zone = app.buttons["zone-\(index)"]
        if !zone.exists || !zone.isHittable { try tap("library-categories") }
        try ready(zone)
        // A selected gallery already says 已到馆; don't toggle it away.
        if zone.value as? String != "已到馆" { zone.tap() }
        waitValue(zone, "已到馆", timeout: 25)
        let volume = app.buttons["volume-\(index)"]
        try ready(volume, timeout: 60)
        XCTAssertEqual(volume.label, title)
        volume.tap()
        XCTAssertTrue(app.staticTexts["page-1"].waitForExistence(timeout: 45))
        XCTAssertFalse(app.staticTexts["page-2"].exists)
        try tap("controls", timeout: 30)
        try tap("返回书架")
        XCTAssertTrue(app.staticTexts["page-1"].waitForNonExistence(timeout: 60))
        try ready(app.buttons["library-atlas"], timeout: 60)
    }
    private func card(expected: Bool) throws -> String {
        try tap("library-atlas")
        try tap("topic-index")
        let topic = app.buttons["tree-entry-灯塔"]
        if !topic.exists || !topic.isHittable {
            let field = app.searchFields.firstMatch
            try ready(field)
            field.tap(); field.typeText("灯塔\n")
        }
        try ready(topic)
        XCTAssertTrue(topic.label.contains("灯塔"))
        topic.tap()
        XCTAssertTrue(app.staticTexts["selected-topic"].waitForExistence(timeout: 12))
        XCTAssertEqual(app.staticTexts["selected-topic"].label, "灯塔")
        XCTAssertTrue(app.staticTexts["跨书"].exists)
        try tap("pair-sources")
        try ready(app.buttons["end-pair"])
        try tap("atlas-card")
        try ready(app.buttons["atlas-card-close"])
        var seen = Set<String>()
        for mark in ["甲", "乙"] {
            let line = app.staticTexts["atlas-source-" + mark]
            XCTAssertTrue(line.waitForExistence(timeout: 10))
            let quote = line.label
            let title = try XCTUnwrap(excerpts[quote], "Unexpected literal source")
            XCTAssertTrue(seen.insert(title).inserted)
            XCTAssertTrue(app.staticTexts.matching(NSPredicate(format: "label BEGINSWITH %@", mark + " · 《" + title + "》")).firstMatch.exists)
        }
        XCTAssertEqual(seen, Set(excerpts.values))
        XCTAssertFalse(app.staticTexts["atlas-local-source-unavailable"].exists)
        let blocked = app.staticTexts["atlas-local-unavailable"]
        let action = app.buttons["atlas-summarize"]
        // Observe actual device readiness passively. Never tap the comparison action,
        // open system settings, enable Apple Intelligence, or request an asset/model.
        let exists = expected ? (blocked.waitForExistence(timeout: 3) || action.waitForExistence(timeout: 10))
                             : blocked.waitForExistence(timeout: 12)
        XCTAssertTrue(exists)
        XCTAssertFalse(blocked.exists && action.exists)
        var mode: String
        if !expected {
            XCTAssertEqual(blocked.label, disabled)
            XCTAssertFalse(action.exists)
            mode = "disabled"
        } else if blocked.exists {
            XCTAssertTrue(unavailable.contains(blocked.label), blocked.label)
            XCTAssertFalse(action.exists)
            mode = "unavailable"
        } else {
            XCTAssertEqual(action.label, "用 Apple 智能归纳")
            XCTAssertTrue(action.isEnabled)
            mode = "available-idle"
        }
        // Reveal the actual control/status by ordinary scrolling if needed.
        let item = blocked.exists ? blocked : action
        for _ in 0..<3 where !item.isHittable { app.swipeUp() }
        XCTAssertTrue(item.isHittable, "Status not on screen")
        XCTAssertFalse(app.staticTexts.matching(NSPredicate(format: "label BEGINSWITH %@", "设备端归纳\n")).firstMatch.exists)
        XCTAssertFalse(app.activityIndicators.firstMatch.exists)
        return mode
    }
    private func closeCard() throws {
        try tap("atlas-card-close")
        XCTAssertTrue(app.buttons["atlas-card-close"].waitForNonExistence(timeout: 10))
        try tap("end-pair")
        try tap("atlas-close")
        XCTAssertTrue(app.buttons["atlas-close"].waitForNonExistence(timeout: 15))
        try ready(app.buttons["library-settings"])
    }
    private func checkpoint(_ stage: String, mode: String) throws {
        // Runner-only coordination; no product preference, record, or model writes.
        let nonce = UUID().uuidString
        let req = folder.appendingPathComponent(stage + ".request")
        let ack = folder.appendingPathComponent(stage + ".ack")
        XCTAssertFalse(FileManager.default.fileExists(atPath: req.path))
        XCTAssertFalse(FileManager.default.fileExists(atPath: ack.path))
        let epoch = Date().timeIntervalSince1970
        try JSONSerialization.data(withJSONObject: ["name": stage, "nonce": nonce, "time": String(epoch), "mode": mode],
                                   options: .sortedKeys).write(to: req, options: .atomic)
        let end = ProcessInfo.processInfo.systemUptime + 75
        while !FileManager.default.fileExists(atPath: ack.path) && ProcessInfo.processInfo.systemUptime < end {
            RunLoop.current.run(until: Date().addingTimeInterval(0.2))
        }
        guard FileManager.default.fileExists(atPath: ack.path) else { throw NSError(domain: "E07NativeHostRequired", code: 1) }
        XCTAssertEqual(try String(contentsOf: ack, encoding: .utf8), nonce)
    }
    func testNormalConsentRevocationWithoutInference() throws {
        continueAfterFailure = false
        XCUIDevice.shared.orientation = .portrait
        folder = FileManager.default.urls(for: .documentDirectory, in: .userDomainMask)[0]
            .appendingPathComponent("e07-consent-" + UUID().uuidString, isDirectory: true)
        try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: false)
        try launchNormal()
        try desk(expected: false)
        try checkpoint("initial-off", mode: "desk")
        try visit(2, title: "夜行手记")
        try visit(0, title: "雾港来信")
        try checkpoint("pair-off", mode: card(expected: false))
        try closeCard()
        try desk(expected: false, change: true)
        try checkpoint("pair-on", mode: card(expected: true))
        try closeCard()
        try coldLaunch()
        try desk(expected: true)
        try checkpoint("cold-on", mode: card(expected: true))
        try closeCard()
        try desk(expected: true, change: true)
        try checkpoint("pair-revoked", mode: card(expected: false))
        try closeCard()
        try desk(expected: false, change: true)
        try checkpoint("pair-reenabled", mode: card(expected: true))
        try closeCard()
        try desk(expected: true, change: true)
        try coldLaunch()
        try desk(expected: false)
        try checkpoint("final-cold-off", mode: card(expected: false))
        try closeCard()
        app.terminate()
        XCTAssertTrue(app.wait(for: .notRunning, timeout: 15))
    }
}
