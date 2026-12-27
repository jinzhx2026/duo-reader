import XCTest

/// First mounted hint interrupted before automatic completion. The host
/// must independently read the actual app's raw preferences before ACK.
@MainActor
final class A02MidpointHintUITests: XCTestCase {
    private let app = XCUIApplication()
    private var controls: XCUIElement { app.buttons["controls"] }

    private struct MidpointAck: Decodable {
        let version: String
        let requestEpoch: Double
        let mountedEpoch: Double
        let observationEpoch: Double
        let ackEpoch: Double
        let pid: Int
        let introduced: Bool
        let seen: Bool
        let logSHA256: String
        let prefsSHA256: String
    }

    private func tap(_ item: XCUIElement) throws {
        let ready = item.waitForExistence(timeout: 30) && item.wait(for: \.isHittable, toEqual: true, timeout: 15)
        _ = try XCTUnwrap(ready ? item : nil, "Not hittable: \(item.identifier)")
        item.tap()
    }
    private func mark(_ stage: String) {
        print("A02MID_UI", stage, Date().timeIntervalSince1970)
    }
    private func hall() throws {
        let gate = app.buttons["enter-library"]
        XCTAssertTrue(gate.waitForExistence(timeout: 60))
        try tap(gate)
        XCTAssertTrue(gate.waitForNonExistence(timeout: 100))
        XCTAssertTrue(app.frame.height > app.frame.width)
        XCTAssertTrue(app.buttons["volume-0"].waitForExistence(timeout: 60))
    }
    private func paperReady() -> Bool {
        guard controls.exists, controls.isHittable,
              controls.label == "展开阅读工具", !app.buttons["listen-now"].exists,
              !app.buttons["目录"].exists else { return false }
        let status = (controls.value as? String ?? "").split(separator: " ")
        let pages = app.staticTexts.matching(NSPredicate(format: "identifier MATCHES %@", "^page-[0-9]+$"))
            .allElementsBoundByIndex.map(\.identifier)
        return status.contains("mode=book") && status.contains("anchor=1") &&
            status.contains("pages=1") && pages == ["page-1"]
    }
    private func fullWindow(_ stage: String) {
        let deadline = ProcessInfo.processInfo.systemUptime + 75
        var stable: TimeInterval?
        var stableEpoch: Double?
        while ProcessInfo.processInfo.systemUptime < deadline {
            if paperReady() {
                if stable == nil {
                    stable = ProcessInfo.processInfo.systemUptime
                    stableEpoch = Date().timeIntervalSince1970
                }
                let elapsed = ProcessInfo.processInfo.systemUptime - (stable ?? 0)
                if elapsed >= 4.7, let began = stableEpoch {
                    print("A02MID_STABLE", stage, began, Date().timeIntervalSince1970, elapsed)
                    mark(stage)
                    return
                }
            } else { stable = nil; stableEpoch = nil }
            RunLoop.current.run(until: Date().addingTimeInterval(0.1))
        }
        XCTFail("Unused paper did not remain stable for the full first-hint interval")
    }
    private func captureFolder() throws -> URL {
        let folder = FileManager.default.urls(for: .documentDirectory, in: .userDomainMask)[0]
            .appendingPathComponent("phone-layout-" + UUID().uuidString, isDirectory: true)
        try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: false)
        return folder
    }
    private func request(_ folder: URL, _ clip: String, _ phase: String) throws -> (URL, Double) {
        let path = folder.appendingPathComponent(clip + "." + phase)
        XCTAssertFalse(FileManager.default.fileExists(atPath: path.path))
        let epoch = Date().timeIntervalSince1970
        try Data(String(epoch).utf8).write(to: path, options: .atomic)
        print("A02MID_ARM", clip, phase, epoch)
        return (path, epoch)
    }
    private func signal(_ folder: URL, _ clip: String, _ phase: String) throws {
        let (path, _) = try request(folder, clip, phase)
        let deadline = ProcessInfo.processInfo.systemUptime + 55
        while !FileManager.default.fileExists(atPath: path.appendingPathExtension("ack").path) {
            if ProcessInfo.processInfo.systemUptime >= deadline {
                throw NSError(domain: "A02MidpointRecorder", code: 1)
            }
            RunLoop.current.run(until: Date().addingTimeInterval(0.1))
        }
    }
    private func midpointAck(_ path: URL, requestEpoch: Double) throws -> MidpointAck {
        let ack = path.appendingPathExtension("ack")
        let deadline = ProcessInfo.processInfo.systemUptime + 85
        while !FileManager.default.fileExists(atPath: ack.path) {
            if ProcessInfo.processInfo.systemUptime >= deadline {
                throw NSError(domain: "A02MidpointRecorder", code: 2)
            }
            RunLoop.current.run(until: Date().addingTimeInterval(0.025))
        }
        let data = try Data(contentsOf: ack)
        XCTAssertTrue(data.count <= 4096 && !data.isEmpty)
        let v = try JSONDecoder().decode(MidpointAck.self, from: data)
        XCTAssertEqual(v.version, "A02-MIDPOINT-ACK-1")
        XCTAssertEqual(v.requestEpoch, requestEpoch)
        XCTAssertTrue(v.mountedEpoch.isFinite && v.observationEpoch.isFinite && v.ackEpoch.isFinite)
        XCTAssertTrue(v.requestEpoch <= v.mountedEpoch && v.mountedEpoch <= v.observationEpoch &&
                      v.observationEpoch <= v.ackEpoch)
        XCTAssertLessThanOrEqual(v.ackEpoch - v.mountedEpoch, 1.8)
        XCTAssertTrue(v.pid > 0 && !v.introduced && v.seen)
        XCTAssertEqual(v.logSHA256.count, 64)
        XCTAssertEqual(v.prefsSHA256.count, 64)
        print("A02MID_ACK", String(decoding: data, as: UTF8.self))
        return v
    }

    func testPhoneHintMidpointTerminateAndColdSeenSuppression() throws {
        continueAfterFailure = false
        let folder = try captureFolder()
        XCUIDevice.shared.orientation = .portrait
        // Existing normal hall diagnostics plus one passive simulator log.
        // No direct-reader fixture, seeded book or preference mutation.
        app.launchArguments = ["-shelfAudit", "-hingeFeedback", "-a02MidpointAudit"]
        app.launch()
        try hall()
        let book = app.buttons["volume-0"]
        XCTAssertEqual(book.label, "雾港来信")
        try signal(folder, "01-first-midpoint", "start")
        mark("first-begin")
        // Arm the read-only host before the normal actual user tap.
        let (requestPath, requestEpoch) = try request(folder, "01-first-midpoint", "midpoint")
        try tap(book)
        let ack = try midpointAck(requestPath, requestEpoch: requestEpoch)
        let terminateEpoch = Date().timeIntervalSince1970
        XCTAssertGreaterThanOrEqual(terminateEpoch, ack.ackEpoch)
        XCTAssertLessThanOrEqual(terminateEpoch - ack.mountedEpoch, 2.55,
                                 "Actual host observation/normal termination missed the hint window")
        print("A02MID_TERMINATE", terminateEpoch)
        // No normal shelf close or toolbar action before actual process stop.
        app.terminate()
        XCTAssertTrue(app.wait(for: .notRunning, timeout: 15))
        mark("stopped")
        try signal(folder, "01-first-midpoint", "end")
        try signal(folder, "02-cold-suppression", "start")
        app.launch()
        XCTAssertEqual(app.state, .runningForeground)
        mark("relaunched")
        try hall()
        XCTAssertEqual(app.buttons["volume-0"].label, "雾港来信")
        mark("cold-begin")
        try tap(app.buttons["volume-0"])
        fullWindow("cold-window-end")
        // Independent host must snapshot actual persisted seen=true,
        // introduced=false and explicit cold suppression BEFORE any gesture.
        try signal(folder, "02-cold-suppression", "cold-suppressed")
        mark("long-press-begin")
        app.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.5)).press(forDuration: 0.7)
        XCTAssertTrue(app.buttons["listen-now"].waitForExistence(timeout: 15))
        XCTAssertTrue(app.buttons["目录"].waitForExistence(timeout: 15))
        XCTAssertEqual(controls.label, "收起控件")
        XCTAssertFalse(app.textViews["note-text"].exists)
        mark("long-press-open")
        try tap(controls)
        mark("focus-hide")
        fullWindow("final-window-end")
        try signal(folder, "02-cold-suppression", "end")
    }
}
