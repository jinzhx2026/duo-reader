import XCTest

/// Actual ordinary-phone B10: no OS preference injection or seeded reader state.
/// Both cover policy arms require host ACK of genuine OS=false and exact anchor.
@MainActor
final class B10QuietCoverUITests: XCTestCase {
    private let app = XCUIApplication()
    private var controls: XCUIElement { app.buttons["controls"] }
    private func tap(_ item: XCUIElement) throws {
        let ready = item.waitForExistence(timeout: 30) && item.wait(for: \.isHittable, toEqual: true, timeout: 15)
        _ = try XCTUnwrap(ready ? item : nil, "Not hittable: \(item.identifier)")
        item.tap()
    }
    private func stablePage(_ expected: Int) throws {
        let deadline = ProcessInfo.processInfo.systemUptime + 20
        var started: TimeInterval?
        while ProcessInfo.processInfo.systemUptime < deadline {
            let status = (controls.value as? String ?? "").split(separator: " ")
            let ids = app.staticTexts.matching(NSPredicate(format: "identifier MATCHES %@", "^page-[0-9]+$")).allElementsBoundByIndex.map(\.identifier)
            let matches = controls.exists && status.contains("mode=book")
                && status.contains(Substring("anchor=\(expected)"))
                && status.contains(Substring("pages=\(expected)"))
                && ids == ["page-\(expected)"]
            if matches {
                if started == nil { started = ProcessInfo.processInfo.systemUptime }
                // Stability covers the exact original spring duration without
                // substituting a timer for an observed page/anchor condition.
                if ProcessInfo.processInfo.systemUptime - (started ?? 0) >= 0.7 { return }
            } else { started = nil }
            RunLoop.current.run(until: Date().addingTimeInterval(0.1))
        }
        XCTFail("Expected stable page \(expected); actual \(String(describing: controls.value))")
    }
    private func deskQuiet(_ enabled: Bool, change: Bool) throws {
        try tap(app.buttons["library-settings"])
        XCTAssertTrue(app.staticTexts["desk-title"].waitForExistence(timeout: 15))
        try tap(app.buttons["desk-书馆"])
        let quiet = app.buttons["desk-quiet"]
        XCTAssertTrue(quiet.waitForExistence(timeout: 15))
        let initial = enabled ? "关闭" : "开启"
        let target = enabled ? "开启" : "关闭"
        if change {
            XCTAssertEqual(quiet.value as? String, initial)
            try tap(quiet)
        }
        let correct = XCTNSPredicateExpectation(predicate: NSPredicate(format: "value == %@", target), object: quiet)
        XCTAssertEqual(XCTWaiter.wait(for: [correct], timeout: 12), .completed)
        try tap(app.buttons["appearance-done"])
        XCTAssertTrue(quiet.waitForNonExistence(timeout: 15))
        XCTAssertEqual(app.state, .runningForeground)
        print("B10_QUIET", target, Date().timeIntervalSince1970)
    }
    private func exactPage2() throws {
        try stablePage(2)
        let ink = app.staticTexts.matching(identifier: "ink-1-0")
        XCTAssertEqual(ink.count, 1)
        XCTAssertEqual(ink.firstMatch.label, "雾港的最后一班渡船刚走，栈桥上只剩下替人看行李的老陈。")
        XCTAssertFalse(ink.firstMatch.frame.isEmpty)
        XCTAssertTrue(app.frame.contains(ink.firstMatch.frame))
        XCTAssertEqual(app.staticTexts["page-2"].label, "2 / 12")
        XCTAssertFalse(app.staticTexts["page-1"].exists)
        XCTAssertEqual(app.state, .runningForeground)
    }
    private func openPaper(_ page: Int) throws {
        let books = app.buttons.matching(identifier: "volume-0")
        XCTAssertTrue(books.firstMatch.waitForExistence(timeout: 60))
        XCTAssertEqual(books.count, 1)
        XCTAssertEqual(books.firstMatch.label, "雾港来信")
        try tap(books.firstMatch)
        XCTAssertTrue(controls.waitForExistence(timeout: 60))
        try stablePage(page)
        if page == 2 { try exactPage2() }
    }
    private func signal(_ folder: URL, _ arm: String, _ stage: String) throws {
        let request = folder.appendingPathComponent(arm + "." + stage)
        let ack = request.appendingPathExtension("ack")
        XCTAssertFalse(FileManager.default.fileExists(atPath: request.path))
        XCTAssertFalse(FileManager.default.fileExists(atPath: ack.path))
        let epoch = Date().timeIntervalSince1970
        let payload = Data(String(epoch).utf8)
        try payload.write(to: request, options: .atomic)
        print("B10_ARM", arm, stage, epoch)
        let deadline = ProcessInfo.processInfo.systemUptime + 55
        while !FileManager.default.fileExists(atPath: ack.path) {
            guard ProcessInfo.processInfo.systemUptime < deadline else {
                throw NSError(domain: "B10HostACK", code: 1)
            }
            RunLoop.current.run(until: Date().addingTimeInterval(0.1))
        }
        XCTAssertEqual(try Data(contentsOf: ack), payload)
    }
    private func closePaper(_ folder: URL, _ arm: String) throws {
        try exactPage2()
        if !app.buttons["返回书架"].exists { try tap(controls) }
        let close = app.buttons.matching(NSPredicate(format: "label == %@", "返回书架"))
        XCTAssertEqual(close.count, 1)
        XCTAssertTrue(close.firstMatch.wait(for: \.isHittable, toEqual: true, timeout: 15))
        try signal(folder, arm, "start")
        print("B10_TAP_CLOSE", arm, Date().timeIntervalSince1970)
        close.firstMatch.tap()
        XCTAssertTrue(controls.waitForNonExistence(timeout: 30))
        XCTAssertTrue(app.staticTexts["page-2"].waitForNonExistence(timeout: 20))
        XCTAssertTrue(app.staticTexts["ink-1-0"].waitForNonExistence(timeout: 20))
        let volume = app.buttons["volume-0"]
        XCTAssertTrue(volume.waitForExistence(timeout: 60))
        XCTAssertTrue(volume.wait(for: \.isHittable, toEqual: true, timeout: 30))
        XCTAssertEqual(volume.label, "雾港来信")
        XCTAssertEqual(app.state, .runningForeground)
        try signal(folder, arm, "returned")
    }

    func testPhoneCoverQuietAndAnchor() throws {
        continueAfterFailure = false
        XCUIDevice.shared.orientation = .portrait
        app.launchArguments = ["-shelfAudit", "-hingeFeedback", "-b10CoverAudit"]
        app.launch()
        let entry = app.buttons["enter-library"]
        XCTAssertTrue(entry.waitForExistence(timeout: 60))
        try tap(entry)
        XCTAssertTrue(entry.waitForNonExistence(timeout: 100))
        XCTAssertTrue(app.frame.height > app.frame.width)
        let folder = FileManager.default.urls(for: .documentDirectory, in: .userDomainMask)[0]
            .appendingPathComponent("b10-cover-" + UUID().uuidString, isDirectory: true)
        try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: false)
        try deskQuiet(false, change: false)
        try openPaper(1)
        let a = app.coordinate(withNormalizedOffset: CGVector(dx: 0.76, dy: 0.48))
        let b = app.coordinate(withNormalizedOffset: CGVector(dx: 0.12, dy: 0.48))
        a.press(forDuration: 0.15, thenDragTo: b, withVelocity: .slow, thenHoldForDuration: 0.2)
        try exactPage2()
        try closePaper(folder, "normal")
        try deskQuiet(true, change: true)
        try openPaper(2)
        try signal(folder, "normal", "reopened")
        try closePaper(folder, "quiet")
        try openPaper(2)
        try signal(folder, "quiet", "reopened")
        // Dedicated simulator is deleted by strict native cleanup; do not
        // perform a third unrecorded close merely to reset the test preference.
    }
}
