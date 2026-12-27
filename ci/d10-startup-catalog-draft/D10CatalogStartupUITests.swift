import XCTest

/// Explicitly synthetic catalog-boundary fixture, installed by the future host
/// in a newly-created simulator's fresh app data container BEFORE app.launch().
/// Never a Files-import, user's library, or positive natural-history claim.
@MainActor final class D10CatalogStartupUITests: XCTestCase {
    private let app = XCUIApplication()
    private let healthyID = "1b5aeb75cde4a23114ae4f0307dceed73aab9c6e8d16cd474e2d8ea6fa424265"
    private let missingID = "aab925c821edd32287b23371048afc221d91957778cfc45caa3ed309e2a470c9"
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
            .appendingPathComponent("d10-boundary-" + scenario + "-" + UUID().uuidString, isDirectory: true)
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
        guard FileManager.default.fileExists(atPath: ack.path) else { throw NSError(domain: "D10CatalogHostRequired",code: 1) }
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
    func testMalformedStartupAndRejectedEdit() throws {
        try setup("malformed")
        try launchAndInventory(first: true)
        try inventory(0,0)
        message("书目记录存在重复或冲突，已停止写入以保护原文件。")
        XCTAssertFalse(app.buttons["owned-D10 Duplicate Fixture"].exists)
        try checkpoint("malformed-launched")
        // A genuine unrelated catalog edit must refuse after the startup lock.
        try tap("collection-groups")
        let toggle = try wait(app.switches["auto-sort"])
        XCTAssertEqual(toggle.value as? String,"1") // default, not seeded false
        toggle.tap()
        XCTAssertEqual(toggle.value as? String,"1")
        try tap("collection-back")
        try inventory(0,0)
        message("书目暂时不可写")
        try checkpoint("malformed-edit-rejected")
        stopApp()
        try launchAndInventory(first: false)
        try inventory(0,0)
        message("书目记录存在重复或冲突，已停止写入以保护原文件。")
        try checkpoint("malformed-relaunched")
    }
    func testHealthyRestoreRetryAndRelaunch() throws {
        try setup("healthy")
        try launchAndInventory(first: true)
        try inventory(0,2)
        try tap("collection-trash")
        _ = try wait(app.buttons["restore-" + healthyID])
        _ = try wait(app.buttons["restore-" + missingID])
        try checkpoint("healthy-launched")
        // Valid history; missing second synthetic original rejects the whole
        // batch. No host writes after launch, retry is the healthy individual.
        try tap("restore-all")
        message("部分原件缺失，未恢复任何图书。可单独恢复其余图书。")
        _ = try wait(app.buttons["restore-" + healthyID])
        _ = try wait(app.buttons["restore-" + missingID])
        try checkpoint("healthy-batch-rejected")
        try tap("restore-" + healthyID)
        XCTAssertTrue(app.buttons["restore-" + healthyID].waitForNonExistence(timeout: 40))
        _ = try wait(app.buttons["restore-" + missingID])
        try tap("collection-back")
        try inventory(1,1)
        _ = try wait(app.buttons["owned-D10 Healthy Fixture"])
        try checkpoint("healthy-individual-retry")
        stopApp()
        try launchAndInventory(first: false)
        try inventory(1,1)
        _ = try wait(app.buttons["owned-D10 Healthy Fixture"])
        try tap("collection-trash")
        XCTAssertFalse(app.buttons["restore-" + healthyID].exists)
        _ = try wait(app.buttons["restore-" + missingID])
        try checkpoint("healthy-relaunched")
    }
}
