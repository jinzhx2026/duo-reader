import XCTest

/// Ordinary OS viewport only. Original optical paper-edge acceptance remains
/// independent from AX and geometry telemetry.
@MainActor
final class A01StandardPaperUITests: XCTestCase {
    private let app = XCUIApplication()
    private func ready(_ id: String) throws -> XCUIElement {
        let button = app.buttons[id]
        let ok = button.waitForExistence(timeout: 45) &&
            button.wait(for: \.isHittable, toEqual: true, timeout: 20)
        return try XCTUnwrap(ok && button.isEnabled ? button : nil, "Unavailable: \(id)")
    }
    private func tap(_ id: String) throws { try ready(id).tap() }
    private func rect(_ r: CGRect) -> [Double] {
        [Double(r.minX), Double(r.minY), Double(r.width), Double(r.height)]
    }
    private func orientation(_ landscape: Bool) {
        XCUIDevice.shared.orientation = landscape ? .landscapeLeft : .portrait
        let deadline = ProcessInfo.processInfo.systemUptime + 35
        while ProcessInfo.processInfo.systemUptime < deadline {
            let frame = app.frame
            if !frame.isEmpty && (frame.width > frame.height) == landscape { return }
            RunLoop.current.run(until: Date().addingTimeInterval(0.2))
        }
        XCTFail("Real app orientation did not settle")
    }
    private func capture(_ mode: String, landscape: Bool) throws {
        let stage = mode + (landscape ? "-landscape" : "-portrait")
        let marginID = ["fixed":"controls","flow":"flow-restore","owned":"owned-tools"][mode]!
        let absent = ["listen-now","page-note","目录","reading-appearance","星图","flow-shelf","flow-pins",
                      "flow-original","flow-next","flow-previous","flow-settings","flow-focus","owned-close",
                      "lamp-close","compare-atlas","compare-notes","resume-spread","library-categories"]
        print("A01_BEGIN",stage,Date().timeIntervalSince1970)
        let margin = try ready(marginID)
        var ink: [XCUIElement] = []
        if mode == "fixed" {
            let page = app.staticTexts["page-1"]
            XCTAssertTrue(page.waitForExistence(timeout: 25))
            XCTAssertFalse(app.staticTexts["page-2"].exists)
            ink = app.staticTexts.matching(NSPredicate(format: "identifier MATCHES %@", "^ink-0-[0-9]+$")).allElementsBoundByIndex
            XCTAssertGreaterThanOrEqual(ink.count, 2)
            XCTAssertTrue(ink.contains { $0.label == "信封上是她自己的字。收信的地址却是一座早已停用的灯塔。" })
        } else if mode == "flow" {
            XCTAssertTrue(app.staticTexts["page-1"].waitForExistence(timeout: 30))
            XCTAssertFalse(app.staticTexts["page-2"].exists)
            XCTAssertFalse(app.staticTexts["flow-position"].exists)
            XCTAssertTrue((margin.value as? String ?? "").contains("book=reader.sample.mist"))
            XCTAssertTrue((margin.value as? String ?? "").contains("offset=0"))
        } else {
            let first = app.staticTexts["owned-ink-0"]
            XCTAssertTrue(first.waitForExistence(timeout: 45))
            XCTAssertTrue(first.label.contains("树叶落在小路上"))
            XCTAssertNotNil(first.label.range(of: "^第[0-9]{4}号信箱旁边", options: .regularExpression))
            XCTAssertEqual(margin.value as? String, "远方的钟声")
            ink = [first]
        }
        // Require settled live paper and absence of all actual persistent
        // toolbar controls. Never expose hidden hint/Canvas AX to fake ink.
        let settle = ProcessInfo.processInfo.systemUptime + (mode == "fixed" && !landscape ? 4.7 : 2)
        while ProcessInfo.processInfo.systemUptime < settle {
            XCTAssertEqual(app.state, .runningForeground)
            XCTAssertTrue(margin.exists && margin.isHittable)
            XCTAssertTrue(absent.allSatisfy { !app.buttons[$0].exists })
            XCTAssertEqual(app.frame.width > app.frame.height,landscape)
            RunLoop.current.run(until: Date().addingTimeInterval(0.2))
        }
        let window = app.frame
        XCTAssertTrue(window.insetBy(dx: -1, dy: -1).contains(margin.frame))
        var rows: [[String: Any]] = []
        for item in ink {
            let frame = item.frame
            XCTAssertTrue(!frame.isEmpty && window.insetBy(dx: -1, dy: -1).contains(frame))
            XCTAssertFalse(frame.intersects(margin.frame))
            rows.append(["id":item.identifier,"frame":rect(frame)])
        }
        let payload: [String: Any] = ["stage":stage,"epoch":Date().timeIntervalSince1970,
                                      "window":rect(window),"margin":rect(margin.frame),
                                      "ink":rows,"toolsAbsent":true]
        let data = try JSONSerialization.data(withJSONObject: payload, options: [.sortedKeys])
        print("A01_SNAPSHOT",String(decoding:data,as:UTF8.self))
        let shot = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        shot.name = "A01-" + stage
        shot.lifetime = .keepAlways
        add(shot)
        print("A01_END",stage,Date().timeIntervalSince1970)
    }
    func testPhoneStandardViewportThreePaperModes() throws {
        continueAfterFailure = false
        XCUIDevice.shared.orientation = .portrait
        defer { XCUIDevice.shared.orientation = .portrait }
        app.launchArguments = ["-shelfAudit","-hingeFeedback","-shelfFlow","-collectionFixture","-a01StandardPaperAudit"]
        app.launch()
        try tap("enter-library")
        XCTAssertTrue(app.buttons["enter-library"].waitForNonExistence(timeout: 100))
        let volume = try ready("volume-0")
        XCTAssertEqual(volume.label,"雾港来信")
        volume.tap()
        try capture("fixed",landscape:false)
        orientation(true)
        try capture("fixed",landscape:true)
        try tap("controls")
        try tap("目录")
        try tap("flow-start")
        try capture("flow",landscape:true)
        orientation(false)
        try capture("flow",landscape:false)
        try tap("flow-restore")
        try tap("flow-shelf")
        XCTAssertTrue(app.buttons["personal-shelf"].waitForExistence(timeout:60))
        try tap("personal-shelf")
        // Established visible local fixture import; NOT system Files ingress.
        try tap("import-fixture")
        let count = app.staticTexts["owned-count"]
        let loaded = XCTNSPredicateExpectation(predicate:NSPredicate(format:"label CONTAINS %@","藏书 2 册"),object:count)
        XCTAssertEqual(XCTWaiter.wait(for:[loaded],timeout:60),.completed)
        let owned = app.buttons["owned-远方的钟声"]
        for _ in 0..<4 {
            if owned.waitForExistence(timeout:3) && owned.isHittable { break }
            app.swipeUp()
        }
        try tap("owned-远方的钟声")
        try capture("owned",landscape:false)
        orientation(true)
        try capture("owned",landscape:true)
    }
}
