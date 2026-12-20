import XCTest
#if HAS_XCUI_HINGE
import XCUIAutomation
#endif

@MainActor
final class DuoPoseTests: XCTestCase {
    // https://developer.apple.com/documentation/xcuiautomation/xcuihinge/angle
    // Setting angle alone doesn't prove a display switch. Check real page labels
    // and active screen pixels before treating the capture as usable evidence.
    func testReaderThroughHingeChanges() throws {
        #if targetEnvironment(simulator) && HAS_XCUI_HINGE
        let device = XCUIDevice.shared
        let hinge = try XCTUnwrap(device.hinge, "A Duo simulator is required")
        let original = hinge.angle
        defer { hinge.angle = original }
        hinge.angle = 0
        let app = XCUIApplication()
        app.launchArguments = ["-nosplash", "-reader", "-hingeFeedback"]
        app.launch()
        let left = app.staticTexts["page-1"]
        let right = app.staticTexts["page-2"]
        var closedSize: CGSize?
        for (name, angle) in [("01-closed", CGFloat.zero), ("02-half", .pi / 2),
                              ("03-open", .pi), ("04-half", .pi / 2), ("05-closed", 0)] {
            hinge.angle = angle
            let spread = angle > 0
            let expected = spread ? (angle == .pi ? "open" : "partial") : "closed"
            let dot = app.buttons["controls"]
            let deadline = Date().addingTimeInterval(12)
            repeat {
                if left.exists && right.exists == spread && abs(hinge.angle - angle) < 0.05,
                   dot.exists, let value = dot.value as? String, value.contains("status=\(expected)") {
                    break
                }
                Thread.sleep(forTimeInterval: 0.2)
            } while Date() < deadline
            // Let the OS finish its display transition, then re-read the state.
            Thread.sleep(forTimeInterval: 0.6)
            var shot = XCUIScreen.main.screenshot()
            // The accessibility tree can move before the compositor (#349).
            // Match either orientation, without selecting by image content.
            let displayDeadline = Date().addingTimeInterval(5)
            func matchesWindow(_ size: CGSize) -> Bool {
                let window = app.frame.size
                return abs(min(size.width, size.height) - min(window.width, window.height)) < 1
                    && abs(max(size.width, size.height) - max(window.width, window.height)) < 1
            }
            var retry = 0
            while !matchesWindow(shot.image.size), Date() < displayDeadline {
                let stale = XCTAttachment(screenshot: shot)
                stale.name = "transition-\(name)-\(retry)"
                stale.lifetime = .keepAlways
                add(stale)
                retry += 1
                Thread.sleep(forTimeInterval: 0.25)
                shot = XCUIScreen.main.screenshot()
            }
            print("Display transition \(name) mismatches=\(retry)")
            XCTAssertTrue(matchesWindow(shot.image.size), name)
            let attachment = XCTAttachment(data: shot.pngRepresentation, uniformTypeIdentifier: "public.png")
            attachment.name = "pose-\(name).png"
            attachment.lifetime = .keepAlways
            add(attachment)
            let reply = try XCTUnwrap(dot.value as? String)
            let feedback = XCTAttachment(string: reply + " requested=\(angle) measured=\(hinge.angle)")
            feedback.name = "sensor-\(name)"
            feedback.lifetime = .keepAlways
            add(feedback)
            XCTAssertTrue(reply.contains("source=api") && reply.contains("status=\(expected)"), reply)
            XCTAssertTrue(reply.contains("anchor=1") && reply.contains("mode=book"), reply)
            let token = try XCTUnwrap(reply.split(separator: " ").first { $0.hasPrefix("deg=") })
            let degrees = try XCTUnwrap(Double(token.dropFirst(4)))
            XCTAssertEqual(degrees, Double(hinge.angle) * 180 / .pi, accuracy: 5, name)
            XCTAssertEqual(hinge.angle, angle, accuracy: 0.05, name)
            XCTAssertTrue(left.exists, name)
            XCTAssertEqual(right.exists, spread, name)
            let size = shot.image.size
            if closedSize == nil { closedSize = size }
            XCTAssertEqual(size != closedSize, spread, "No active-screen change at \(name)")
            if spread && left.exists && right.exists {
                XCTAssertTrue(left.frame.maxX < right.frame.minX || left.frame.maxY < right.frame.minY, name)
            }
            print("\(name) radians=\(hinge.angle) screen=\(size) app=\(app.frame) epoch=\(Date().timeIntervalSince1970)")
        }
        #else
        throw XCTSkip("The selected simulator SDK does not support automated hinge movement")
        #endif
    }
}
