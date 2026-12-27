import XCTest

@MainActor
final class B02RealCanopyFailureUITests: XCTestCase {
    func testNormalLaunchRealCanopyFailure() throws {
        continueAfterFailure = false
        let fm = FileManager.default
        let folder = fm.urls(for: .documentDirectory, in: .userDomainMask)[0]
            .appendingPathComponent("b02-canopy-" + UUID().uuidString, isDirectory: true)
        try fm.createDirectory(at: folder, withIntermediateDirectories: false)
        func now() -> Double { Date().timeIntervalSince1970 }
        func write(_ name: String, _ row: [String: Any]) throws {
            let p = folder.appendingPathComponent(name)
            XCTAssertFalse(fm.fileExists(atPath: p.path))
            try JSONSerialization.data(withJSONObject: row, options: [.sortedKeys]).write(to: p, options: .atomic)
        }

        let app = XCUIApplication()
        XCUIDevice.shared.orientation = .portrait
        // Existing trace switch only. No fake failure flag, no programmatic
        // entrance, no preference injection, and no seeded playback state.
        app.launchArguments = ["-shelfAudit"]
        let launch = now()
        try write("launch.json", ["epoch": launch])
        app.launch()
        let entry = app.buttons["enter-library"]
        XCTAssertTrue(entry.waitForExistence(timeout: 30))
        XCTAssertEqual(app.state, .runningForeground)
        XCTAssertGreaterThan(app.frame.height, app.frame.width)
        XCTAssertFalse(app.textFields["book-query"].exists)
        let gate = now()
        try write("gate.json", ["epoch": gate, "width": Double(app.frame.width), "height": Double(app.frame.height)])
        let ack = folder.appendingPathComponent("gate.ack.json")
        let limit = ProcessInfo.processInfo.systemUptime + 55
        while !fm.fileExists(atPath: ack.path) && ProcessInfo.processInfo.systemUptime < limit {
            RunLoop.current.run(until: Date().addingTimeInterval(0.1))
            XCTAssertTrue(entry.exists)
            XCTAssertEqual(app.state, .runningForeground)
        }
        let row = try XCTUnwrap(JSONSerialization.jsonObject(with: Data(contentsOf: ack)) as? [String: Any])
        XCTAssertEqual(try XCTUnwrap(row["requestEpoch"] as? Double), gate)
        let captured = try XCTUnwrap(row["captureEnd"] as? Double)
        XCTAssertGreaterThanOrEqual(captured, gate)
        XCTAssertLessThanOrEqual(captured, gate + 55)
        for key in ["snapshotSHA256", "auditSHA256"] {
            let value = try XCTUnwrap(row[key] as? String)
            XCTAssertEqual(value.count, 64)
            XCTAssertNotNil(value.range(of: "^[0-9a-f]{64}$", options: .regularExpression))
        }
        XCTAssertTrue(entry.exists)
        XCTAssertTrue(entry.isHittable)
        let tap = now()
        try write("tap.json", ["epoch": tap])
        entry.tap()
        XCTAssertTrue(entry.waitForNonExistence(timeout: 100))
        XCTAssertTrue(app.textFields["book-query"].waitForExistence(timeout: 45))
        XCTAssertTrue(app.buttons["personal-shelf"].waitForExistence(timeout: 45))
        XCTAssertEqual(app.state, .runningForeground)
        try write("end.json", ["epoch": now()])
    }
}
