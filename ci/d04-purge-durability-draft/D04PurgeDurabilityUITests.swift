import XCTest

/// Explicitly synthetic selected purge durability fixture, installed by the future host
/// in a newly-created simulator's fresh app data container BEFORE app.launch().
/// Never a Files-import, user's library, or positive natural-history claim.
@MainActor final class D04PurgeDurabilityUITests: XCTestCase {
    private let app = XCUIApplication()
    private let selected = "c251b45ad6fd166ef7901549c420d37578e978bbf69e25565b81ea395ea03761"
    private var folder: URL!
    private func wait(_ item: XCUIElement, seconds: TimeInterval = 45) throws -> XCUIElement {
        let ok = item.waitForExistence(timeout: seconds) && item.wait(for: \.isHittable,toEqual: true,timeout: 20)
        return try XCTUnwrap(ok && item.isEnabled ? item : nil, "Unavailable: \(item.identifier)")
    }
    private func tap(_ id: String) throws { try wait(app.buttons[id]).tap() }
    private func setup(_ scenario: String) throws {
        continueAfterFailure = false
        XCUIDevice.shared.orientation = .portrait
        folder = FileManager.default.urls(for: .documentDirectory, in: .userDomainMask)[0]
            .appendingPathComponent("d04-purge-durable-" + scenario + "-" + UUID().uuidString, isDirectory: true)
        try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: false)
        app.launchArguments = []
    }
    private func checkpoint(_ stage: String) throws {
        let nonce = UUID().uuidString
        let req = folder.appendingPathComponent(stage + ".request")
        let ack = folder.appendingPathComponent(stage + ".ack")
        XCTAssertFalse(FileManager.default.fileExists(atPath: req.path))
        XCTAssertFalse(FileManager.default.fileExists(atPath: ack.path))
        try JSONSerialization.data(withJSONObject: ["name": stage, "nonce": nonce,
            "time": String(Date().timeIntervalSince1970)], options: .sortedKeys).write(to: req, options: .atomic)
        let deadline = ProcessInfo.processInfo.systemUptime + 75
        while !FileManager.default.fileExists(atPath: ack.path) && ProcessInfo.processInfo.systemUptime < deadline {
            RunLoop.current.run(until: Date().addingTimeInterval(0.2))
        }
        guard FileManager.default.fileExists(atPath: ack.path) else { throw NSError(domain: "D04PurgeHostRequired",code: 1) }
        XCTAssertEqual(try String(contentsOf: ack, encoding: .utf8), nonce)
    }
    private func launchAndInventory(first: Bool) throws {
        XCTAssertEqual(app.state, .notRunning)
        app.launch()
        let gate = app.buttons["enter-library"]
        if first || gate.waitForExistence(timeout: 15) {
            try wait(gate,seconds: 60).tap()
            XCTAssertTrue(gate.waitForNonExistence(timeout: 100))
        }
        try tap("personal-shelf")
        _ = try wait(app.buttons["personal-close"])
    }
    private func stopApp() {
        app.terminate()
        XCTAssertTrue(app.wait(for: .notRunning, timeout: 30))
        XCTAssertEqual(app.state,.notRunning)
    }
    private func inventory(_ count: Int,_ archived: Int) throws {
        let text = app.staticTexts["owned-count"]
        XCTAssertTrue(text.waitForExistence(timeout: 30))
        XCTAssertEqual(text.label, "藏书 \(count) 册 · 样书 4 册")
        XCTAssertEqual(try wait(app.buttons["collection-trash"]).label,"回收站 \(archived) 册")
    }
    private func message(_ value: String) {
        XCTAssertTrue(app.staticTexts[value].waitForExistence(timeout: 35))
    }
    private func checkA(_ present: Bool) throws {
        let row = app.buttons["restore-" + selected]
        if present {
            _ = try wait(row)
            message("D04 A")
        } else {
            XCTAssertTrue(row.waitForNonExistence(timeout: 40))
            message("回收站为空")
        }
    }
    private func runPurge(_ success: Bool) throws {
        let scenario = success ? "success" : "rollback"
        try setup(scenario)
        try launchAndInventory(first: true)
        try inventory(1,1)
        _ = try wait(app.buttons["owned-D04 B"])
        try tap("collection-trash")
        try checkA(true)
        try checkpoint(scenario + "-launched")
        // One archived A only; B remains live. Real confirmation names A.
        XCTAssertEqual(app.buttons.matching(identifier: "永久删除").count,1)
        try tap("永久删除")
        let alert = app.alerts["永久删除本机副本？"]
        XCTAssertTrue(alert.waitForExistence(timeout: 20))
        XCTAssertTrue(alert.staticTexts["《D04 A》的本机副本、收藏和进度将被清除，无法撤销。原始来源文件不受影响。"].exists)
        try wait(alert.buttons["永久删除"]).tap()
        if success { message("已永久删除《D04 A》的本机副本") }
        else { message("未能删除本机文件，请重试。") }
        try checkA(!success)
        try checkpoint(scenario + "-action")
        stopApp()
        try checkpoint(scenario + "-stopped")
        try launchAndInventory(first: false)
        try inventory(1,success ? 0 : 1)
        _ = try wait(app.buttons["owned-D04 B"])
        try tap("collection-trash")
        try checkA(!success)
        try checkpoint(scenario + "-relaunched")
    }
    func testSelectedPurgePersistsAcrossRelaunch() throws { try runPurge(true) }
    func testAnomalousOriginalRollbackPersistsAcrossRelaunch() throws { try runPurge(false) }
}
