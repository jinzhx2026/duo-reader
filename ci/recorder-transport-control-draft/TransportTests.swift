import XCTest

@MainActor
final class RecorderTransportTests: XCTestCase {
    func testStaticMotionTransport() throws {
        continueAfterFailure = false
        XCUIDevice.shared.orientation = .portrait
        let app = XCUIApplication(bundleIdentifier: "com.jin.recordertransport.control")
        app.launch()
        let label = app.staticTexts["transport-phase"]
        let dir = FileManager.default.urls(for: .documentDirectory, in: .userDomainMask)[0]
            .appendingPathComponent("phone-layout-" + UUID().uuidString, isDirectory: true)
        try FileManager.default.createDirectory(at: dir, withIntermediateDirectories: true)
        func mark(_ name: String) {
            print("TRANSPORT", name, Date().timeIntervalSince1970, ProcessInfo.processInfo.systemUptime)
        }
        func signal(_ phase: String) throws {
            let p = dir.appendingPathComponent("01-recorder-transport." + phase)
            try Data(String(Date().timeIntervalSince1970).utf8).write(to: p, options: .atomic)
            let deadline = ProcessInfo.processInfo.systemUptime + 55
            while !FileManager.default.fileExists(atPath: p.appendingPathExtension("ack").path) {
                if ProcessInfo.processInfo.systemUptime > deadline { throw NSError(domain: "RecorderTransportHandshake", code: 1) }
                RunLoop.current.run(until: Date().addingTimeInterval(0.1))
            }
        }
        func observe(_ state: String) {
            XCTAssertTrue(label.wait(for: \.label, toEqual: state, timeout: 20), state)
            XCTAssertTrue(label.exists && label.isHittable)
            XCTAssertEqual(app.state, .runningForeground)
        }
        func staticWindow(_ state: String) {
            observe(state)
            mark(state + "-begin")
            // Deliberate known 5s stable content for recorder/VFR diagnosis;
            // no app state changes, no polling AX inside the interval. This
            // is a transport control, not a product timing workaround.
            let deadline = ProcessInfo.processInfo.systemUptime + 5
            while ProcessInfo.processInfo.systemUptime < deadline {
                RunLoop.current.run(until: Date().addingTimeInterval(0.1))
            }
            observe(state)
            mark(state + "-end")
        }
        func motion(_ name: String, _ settled: String) {
            let button = app.buttons["transport-motion-" + name]
            XCTAssertTrue(button.waitForExistence(timeout: 10) && button.isHittable && button.isEnabled)
            mark("motion-" + name + "-tap")
            button.tap()
            // XCTest may wait for animation idleness after tap. The actual
            // app independently journals start/removal; do not poll a transient AX label.
            observe(settled)
            mark("motion-" + name + "-complete")
        }
        observe("static-a")
        mark("control-ready")
        try signal("start")
        staticWindow("static-a")
        motion("a", "static-b")
        staticWindow("static-b")
        motion("b", "static-c")
        staticWindow("static-c")
        mark("control-complete")
        try signal("end")
    }
}
