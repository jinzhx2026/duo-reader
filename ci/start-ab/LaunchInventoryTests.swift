import XCTest

@MainActor
final class LaunchInventoryTests: XCTestCase {
    func testShelfToInventory() throws {
        continueAfterFailure = false
        let fm = FileManager.default
        let dir = fm.urls(for: .documentDirectory, in: .userDomainMask)[0]
            .appendingPathComponent("phone-layout-" + UUID().uuidString, isDirectory: true)
        try fm.createDirectory(at: dir, withIntermediateDirectories: true)
        func mark(_ key: String) throws {
            let url = dir.appendingPathComponent("01-startup." + key)
            try Data(String(Date().timeIntervalSince1970).utf8).write(to: url, options: .atomic)
            guard key == "start" || key == "end" else { return }
            let limit = ProcessInfo.processInfo.systemUptime + 55
            while !fm.fileExists(atPath: url.appendingPathExtension("ack").path) {
                guard ProcessInfo.processInfo.systemUptime < limit else {
                    throw NSError(domain: "StartupRecorder", code: 1)
                }
                RunLoop.current.run(until: Date().addingTimeInterval(0.1))
            }
        }

        let app = XCUIApplication()
        XCUIDevice.shared.orientation = .portrait
        app.launchArguments = ["-shelfAudit"]
        try mark("start")
        try mark("launch")
        app.launch()
        let entry = app.buttons["enter-library"]
        XCTAssertTrue(entry.waitForExistence(timeout: 60))
        try mark("gate")
        app.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.5)).tap()
        try mark("tapReturned")
        XCTAssertTrue(entry.waitForNonExistence(timeout: 95))
        try mark("gateGone")
        XCTAssertEqual(app.state, .runningForeground)
        XCTAssertGreaterThan(app.frame.height, app.frame.width)
        func ready(_ name: String, _ timeout: TimeInterval = 30) -> XCUIElement {
            let button = app.buttons[name]
            XCTAssertTrue(button.waitForExistence(timeout: timeout), name)
            XCTAssertTrue(button.wait(for: \.isHittable, toEqual: true, timeout: 20), name)
            XCTAssertTrue(button.isEnabled, name)
            return button
        }
        _ = ready("volume-0", 60)
        let inventory = ready("personal-shelf")
        try mark("shelf")
        inventory.tap()
        try mark("inventoryTapReturned")
        _ = ready("personal-close")
        _ = ready("collection-local")
        XCTAssertEqual(app.state, .runningForeground)
        try mark("inventory")
        try mark("end")
    }
}
