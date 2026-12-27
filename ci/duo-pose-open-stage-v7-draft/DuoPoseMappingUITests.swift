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
        // Opened pre-marker only. The journal observes actual synchronous calls;
        // it never changes pose, adds an AX/device probe or supplies a sample.
        var observingOpened = false
        var sequence = 0
        var attempt = 0
        func numeric(_ n: Double) -> Any { n.isFinite ? (n as Any) : NSNull() }
        func stage(_ name: String, _ details: [String: Any] = [:], sample: Int = 0) {
            guard observingOpened else { return }
            guard sequence < 2048 else { observingOpened = false; return }
            let file = directory.appendingPathComponent(String(format: "opened-stage-%04d.json", sequence))
            guard !FileManager.default.fileExists(atPath: file.path) else {
                observingOpened = false
                return
            }
            do {
                let row: [String: Any] = ["seq": sequence, "stage": name, "epoch": now(),
                                         "uptime": ProcessInfo.processInfo.systemUptime,
                                         "attempt": sample, "details": details]
                try JSONSerialization.data(withJSONObject: row, options: [.sortedKeys]).write(to: file, options: .atomic)
                sequence += 1
            } catch {
                // Diagnostics are passive: a journal write failure cannot change
                // the original test outcome. Only the observed prefix is usable.
                observingOpened = false
            }
        }
        func sample(_ open: Bool) -> [String: Any]? {
            if observingOpened { attempt += 1 }
            stage("sample-frame-call", sample: attempt)
            let f = app.frame
            stage("sample-angle-call", ["width": numeric(Double(f.width)),
                                            "height": numeric(Double(f.height))], sample: attempt)
            let angle = Double(hinge.angle)
            stage("sample-state-call", ["radians": numeric(angle)], sample: attempt)
            let foreground = app.state == .runningForeground
            func rejected() -> [String: Any]? {
                stage("sample-result", ["foreground": foreground, "accepted": false,
                                             "sampleEpoch": NSNull()], sample: attempt)
                return nil
            }
            guard foreground, angle.isFinite,
                abs(angle - (open ? Double.pi : 0)) <= 0.05 else { return rejected() }
            if open {
                guard abs(min(f.width, f.height) - 669) <= 2,
                      abs(max(f.width, f.height) - 951) <= 2 else { return rejected() }
            } else {
                guard abs(f.width - 466) <= 2, abs(f.height - 678) <= 2 else { return rejected() }
            }
            let epoch = now()
            let row: [String: Any] = ["epoch": epoch, "radians": angle, "width": Double(f.width), "height": Double(f.height)]
            stage("sample-result", ["foreground": foreground, "accepted": true,
                                         "sampleEpoch": epoch], sample: attempt)
            return row
        }
        func stable(_ open: Bool) throws -> [[String: Any]] {
            let limit = ProcessInfo.processInfo.systemUptime + 30
            stage("stable-enter", ["limitUptime": limit])
            var rows: [[String: Any]] = []
            repeat {
                if let s = sample(open) { rows.append(s) } else { rows.removeAll() }
                if rows.count == 2 {
                    stage("stable-return", ["count": 2])
                    return rows
                }
                delay()
            } while ProcessInfo.processInfo.systemUptime < limit
            stage("stable-timeout")
            throw NSError(domain: "DuoPoseMapping", code: 1)
        }
        hinge.angle = 0
        let deadline = ProcessInfo.processInfo.systemUptime + 20
        while abs(hinge.angle) > 0.05 && ProcessInfo.processInfo.systemUptime < deadline { delay() }
        XCTAssertEqual(hinge.angle, 0, accuracy: 0.05)
        app.launch()
        for (phase, open) in [("closed-before", false), ("opened", true), ("closed-after", false)] {
            let target: CGFloat = open ? .pi : 0
            observingOpened = phase == "opened"
            stage("phase-enter")
            stage("from-call")
            let from = Double(hinge.angle), requested = now()
            stage("from-return", ["radians": numeric(from)])
            if phase != "closed-before" {
                stage("set-call", ["targetRadians": Double(target)])
                hinge.angle = target
                stage("set-return")
                stage("verify-call")
                let measured = hinge.angle
                stage("verify-return", ["radians": numeric(Double(measured))])
                XCTAssertEqual(measured, target, accuracy: 0.05)
            }
            let pre = try stable(open)
            let mark = directory.appendingPathComponent(phase + ".start.json")
            let ack = directory.appendingPathComponent(phase + ".ack.json")
            stage("marker-write-call")
            try write(mark, ["phase": phase, "requestEpoch": requested, "fromRadians": from,
                             "toRadians": Double(target), "pre": pre])
            stage("marker-write-return")
            observingOpened = false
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
