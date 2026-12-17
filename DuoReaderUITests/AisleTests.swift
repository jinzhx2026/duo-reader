import XCTest

#if targetEnvironment(simulator) && HAS_XCUI_HINGE
import XCUIAutomation
import UIKit

@MainActor
final class AisleTests: XCTestCase {
    func testBaseline() { visit("baseline", "地图馆 · 折痕", "父亲用铅笔圈出我们的起点") }
    func testUnclocked() { visit("unclocked", "地图馆 · 折痕", "父亲用铅笔圈出我们的起点") }
    func testLiterature() { visit("mist", "文学馆 · 迟到的信", "林晚舟站在栈桥尽头") }
    func testRiver() { visit("river", "地理馆 · 一条写错的线", "地图把河道画在村外") }
    func testNight() { visit("night", "天文馆 · 熄灯之后", "起初我只能看见三颗星") }
    func testRelief() { visit("hills", "地图馆 · 折痕", "父亲用铅笔圈出我们的起点") }

    private func visit(_ key: String, _ caption: String, _ words: String) {
        func mark(_ action: String) {
            print("DUO_EVENT", key, action, Date().timeIntervalSince1970)
        }
        let device = XCUIDevice.shared
        guard let hinge = device.hinge else { XCTFail("Duo hinge required"); return }
        let original = hinge.angle
        let orientation = device.orientation
        let app = XCUIApplication()
        defer {
            app.terminate()
            device.orientation = orientation
            hinge.angle = original
        }
        hinge.angle = 0
        device.orientation = .portrait
        let edition = ["baseline", "unclocked"].contains(key) ? "hills" : key
        app.launchArguments = ["-nosplash", "-reader", "-edition=reader.sample." + edition,
                               "-hingeFeedback", "-lampTrace", "-lampCase", key]
        if key != "unclocked" { app.launchArguments.append("-duoVideoClock") }
        if key == "baseline" { app.launchArguments.append("-lampBaseline") }
        app.launch()
        let dot = app.buttons["controls"]
        guard dot.waitForExistence(timeout: 35) else { XCTFail("Reader missing"); return }
        if !app.buttons["目录"].exists { dot.tap() }
        app.buttons["目录"].tap()
        let entry = app.buttons["lamp-open"]
        guard entry.waitForExistence(timeout: 10) else { XCTFail("No listening entry"); return }
        mark("enter")
        entry.tap()
        let play = app.buttons["lamp-play"]
        guard play.waitForExistence(timeout: 12) else { XCTFail("Lamp missing"); return }
        app.buttons["lamp-next"].tap()
        let heading = app.staticTexts["lamp-exhibit"]
        let line = app.staticTexts["lamp-line"]
        let position = app.staticTexts["lamp-position"]
        func checkpoint(_ name: String) {
            // On a display handover the accessibility tree may already be
            // current while XCUIScreen still returns a black previous display.
            let deadline = Date().addingTimeInterval(25)
            var ready: XCUIScreenshot?
            repeat {
                RunLoop.current.run(until: Date().addingTimeInterval(0.45))
                guard play.isHittable, line.exists else { continue }
                let shot = XCUIScreen.main.screenshot()
                guard let frame = shot.image.cgImage else { continue }
                let inner = name == "half" || name == "open"
                let aspect = CGFloat(max(frame.width, frame.height)) / CGFloat(min(frame.width, frame.height))
                guard abs(aspect - (inner ? 951.0/669.0 : 678.0/466.0)) < 0.012 else { continue }
                var samples = [UInt8](repeating: 0, count: 48 * 48)
                let visible = samples.withUnsafeMutableBytes { pixels -> Bool in
                    guard let context = CGContext(data: pixels.baseAddress, width: 48, height: 48,
                        bitsPerComponent: 8, bytesPerRow: 48, space: CGColorSpaceCreateDeviceGray(),
                        bitmapInfo: CGImageAlphaInfo.none.rawValue) else { return false }
                    context.interpolationQuality = .high
                    context.draw(frame, in: CGRect(x: 0, y: 0, width: 48, height: 48))
                    return pixels.contains { $0 > 65 }
                }
                if visible { ready = shot; break }
            } while Date() < deadline
            guard ready != nil else {
                XCTFail("No illuminated, interactive " + key + "-" + name)
                return
            }
            mark(name)
            XCTAssertEqual(position.value as? String, "第 1 页，第 2 句")
            XCTAssertTrue(line.label.contains(words), line.label)
            XCTAssertEqual(play.label, "朗读")
            XCTAssertTrue(play.isHittable)
            XCTAssertFalse(line.frame.intersects(play.frame))
            print("AISLE", key, name, app.frame, hinge.angle, line.frame, play.frame, position.value ?? "")
        }
        func cover(_ wide: Bool, _ name: String) {
            let deadline = Date().addingTimeInterval(15)
            var settled = false
            repeat {
                RunLoop.current.run(until: Date().addingTimeInterval(0.4))
                guard heading.exists, line.exists, play.exists else { continue }
                let a = heading.frame, b = line.frame
                settled = !a.isEmpty && !b.isEmpty && (wide
                    ? a.maxX < b.minX
                    : a.maxY < b.minY && abs(a.midX - b.midX) < 2)
            } while !settled && Date() < deadline
            XCTAssertTrue(settled, "Incorrect exhibit placement " + name)
            XCTAssertEqual(heading.label, caption)
            XCTAssertEqual(hinge.angle, 0, accuracy: 0.05)
            checkpoint(name)
        }
        cover(false, "portrait")
        mark("rotate")
        device.orientation = .landscapeLeft
        cover(true, "landscape")
        mark("restore")
        device.orientation = .portrait
        cover(false, "upright")
        for angle in [CGFloat.pi / 2, .pi] {
            mark(angle == .pi ? "unfold" : "fold")
            hinge.angle = angle
            mark(angle == .pi ? "unfolded" : "folded")
            XCTAssertTrue(heading.waitForNonExistence(timeout: 12))
            XCTAssertEqual(hinge.angle, angle, accuracy: 0.05)
            XCTAssertLessThan(play.frame.maxX, line.frame.minX)
            checkpoint(angle == .pi ? "open" : "half")
            if angle < .pi {
                guard play.isHittable else { XCTFail("Half-fold controls unavailable"); return }
                mark("next")
                app.buttons["lamp-next"].tap()
                XCTAssertEqual(position.value as? String, "第 1 页，第 3 句")
                mark("previous")
                app.buttons["上一句"].tap()
                XCTAssertEqual(position.value as? String, "第 1 页，第 2 句")
            }
        }
        // Separate app layout settling from the system's display handover.
        mark("hold")
        for _ in 0..<6 {
            RunLoop.current.run(until: Date().addingTimeInterval(0.5))
            XCTAssertTrue(play.isHittable)
            XCTAssertLessThan(play.frame.maxX, line.frame.minX)
            XCTAssertEqual(position.value as? String, "第 1 页，第 2 句")
        }
        XCTAssertEqual(hinge.angle, .pi, accuracy: 0.05)
        print("AISLE preclose", key, app.frame, play.frame, line.frame)
        mark("close")
        hinge.angle = 0
        mark("returned")
        cover(false, "closed")
        mark("leave")
        app.buttons["lamp-close"].tap()
        XCTAssertTrue(dot.waitForExistence(timeout: 10))
        let fields = Set((dot.value as? String ?? "").split(separator: " ").map(String.init))
        XCTAssertTrue(["source=api","status=closed","anchor=1","pages=1"].allSatisfy(fields.contains))
        mark("back")
    }
}
#endif
