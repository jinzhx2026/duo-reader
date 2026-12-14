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
        app.launchArguments = ["-nosplash", "-reader", "-dockcollapsed"]
        app.launch()
        let left = app.staticTexts["page-1"]
        let right = app.staticTexts["page-2"]
        var closedSize: CGSize?
        for (name, angle) in [("01-closed", CGFloat.zero), ("02-half", .pi / 2),
                              ("03-open", .pi), ("04-half", .pi / 2), ("05-closed", 0)] {
            hinge.angle = angle
            let spread = angle > 0
            let deadline = Date().addingTimeInterval(12)
            repeat {
                if left.exists && right.exists == spread && abs(hinge.angle - angle) < 0.05 {
                    break
                }
                Thread.sleep(forTimeInterval: 0.2)
            } while Date() < deadline
            // Let the OS finish its display transition, then re-read the state.
            Thread.sleep(forTimeInterval: 0.6)
            let shot = XCUIScreen.main.screenshot()
            let attachment = XCTAttachment(data: shot.pngRepresentation, uniformTypeIdentifier: "public.png")
            attachment.name = "pose-\(name).png"
            attachment.lifetime = .keepAlways
            add(attachment)
            XCTAssertEqual(hinge.angle, angle, accuracy: 0.05, name)
            XCTAssertTrue(left.exists, name)
            XCTAssertEqual(right.exists, spread, name)
            let size = shot.image.size
            if closedSize == nil { closedSize = size }
            XCTAssertEqual(size != closedSize, spread, "No active-screen change at \(name)")
            if spread && left.exists && right.exists {
                XCTAssertTrue(left.frame.maxX < right.frame.minX || left.frame.maxY < right.frame.minY, name)
            }
            print("\(name) radians=\(hinge.angle) screen=\(size) app=\(app.frame)")
        }
        #else
        throw XCTSkip("The selected simulator SDK does not support automated hinge movement")
        #endif
    }
}
