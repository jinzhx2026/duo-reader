import XCTest
#if HAS_XCUI_HINGE
import XCUIAutomation
#endif

@MainActor
final class DuoPoseMappingUITests: XCTestCase {
    // Diagnostic only: the real app's foreground AX frame, not reader semantics.
    func testNativePoseMapping() throws {
        #if targetEnvironment(simulator) && HAS_XCUI_HINGE
        continueAfterFailure = false
        let hinge = try XCTUnwrap(XCUIDevice.shared.hinge, "Actual Duo hinge required")
        let app = XCUIApplication()
        let directory = FileManager.default.urls(for: .documentDirectory, in: .userDomainMask)[0]
            .appendingPathComponent("duo-pose-" + UUID().uuidString, isDirectory: true)
        try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: false)
        func now() -> Double { Date().timeIntervalSince1970 }
        func delay() { RunLoop.current.run(until: Date().addingTimeInterval(0.2)) }
        func write(_ file: URL, _ value: [String: Any]) throws {
            XCTAssertFalse(FileManager.default.fileExists(atPath: file.path))
            try JSONSerialization.data(withJSONObject: value, options: [.sortedKeys]).write(to: file, options: .atomic)
        }
        func sample(_ open: Bool) -> [String: Any]? {
            let f = app.frame, angle = Double(hinge.angle)
            guard app.state == .runningForeground, angle.isFinite,
                abs(angle - (open ? Double.pi : 0)) <= 0.05 else { return nil }
            if open {
                guard abs(min(f.width, f.height) - 669) <= 2,
                      abs(max(f.width, f.height) - 951) <= 2 else { return nil }
            } else {
                guard abs(f.width - 466) <= 2, abs(f.height - 678) <= 2 else { return nil }
            }
            return ["epoch": now(), "radians": angle, "width": Double(f.width), "height": Double(f.height)]
        }
        func stable(_ open: Bool) throws -> [[String: Any]] {
            let limit = ProcessInfo.processInfo.systemUptime + 30
            var rows: [[String: Any]] = []
            repeat {
                if let s = sample(open) { rows.append(s) } else { rows.removeAll() }
                if rows.count == 2 { return rows }
                delay()
            } while ProcessInfo.processInfo.systemUptime < limit
            throw NSError(domain: "DuoPoseMapping", code: 1)
        }
        hinge.angle = 0
        let deadline = ProcessInfo.processInfo.systemUptime + 20
        while abs(hinge.angle) > 0.05 && ProcessInfo.processInfo.systemUptime < deadline { delay() }
        XCTAssertEqual(hinge.angle, 0, accuracy: 0.05)
        app.launch()
        for (phase, open) in [("closed-before", false), ("opened", true), ("closed-after", false)] {
            let target: CGFloat = open ? .pi : 0
            let from = Double(hinge.angle), requested = now()
            if phase != "closed-before" {
                hinge.angle = target
                XCTAssertEqual(hinge.angle, target, accuracy: 0.05)
            }
            let pre = try stable(open)
            let mark = directory.appendingPathComponent(phase + ".start.json")
            let ack = directory.appendingPathComponent(phase + ".ack.json")
            try write(mark, ["phase": phase, "requestEpoch": requested, "fromRadians": from,
                             "toRadians": Double(target), "pre": pre])
            let limit = ProcessInfo.processInfo.systemUptime + 55
            while !FileManager.default.fileExists(atPath: ack.path) && ProcessInfo.processInfo.systemUptime < limit {
                delay()
                XCTAssertNotNil(sample(open), "Pose changed before mapping acknowledgement")
            }
            let received = try XCTUnwrap(JSONSerialization.jsonObject(with: Data(contentsOf: ack)) as? [String: Any])
            XCTAssertEqual(received["phase"] as? String, phase)
            let epoch = try XCTUnwrap(received["epoch"] as? Double)
            XCTAssertGreaterThanOrEqual(epoch, try XCTUnwrap(pre.last?["epoch"] as? Double))
            let post = try stable(open)
            let postEpoch = try XCTUnwrap(post.first?["epoch"] as? Double)
            XCTAssertGreaterThanOrEqual(postEpoch, epoch)
            try write(directory.appendingPathComponent(phase + ".end.json"), ["phase": phase, "post": post])
        }
        XCTAssertEqual(hinge.angle, 0, accuracy: 0.05)
        #else
        XCTFail("Native Duo simulator and HAS_XCUI_HINGE required")
        #endif
    }
}
