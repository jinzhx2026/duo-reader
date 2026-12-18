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

@MainActor
final class HandoverTests: XCTestCase {
    func testStaticPages() { cycle(staticPages: true) }
    func testCleanLamp() { cycle(staticPages: false) }

    private func cycle(staticPages: Bool) {
        let device = XCUIDevice.shared
        guard let hinge = device.hinge else { XCTFail("Duo hinge required"); return }
        let oldAngle = hinge.angle
        let oldOrientation = device.orientation
        let app = XCUIApplication()
        defer {
            app.terminate()
            device.orientation = oldOrientation
            hinge.angle = oldAngle
        }
        hinge.angle = 0
        device.orientation = .portrait
        app.launchArguments = staticPages ? ["-staticFacingPages"] :
            ["-nosplash", "-reader", "-edition=reader.sample.hills"]
        app.launch()
        let key = staticPages ? "static" : "clean"
        func mark(_ action: String) {
            print("DUO_EVENT", key, action, Date().timeIntervalSince1970)
        }
        func dwell(_ seconds: Double) {
            RunLoop.current.run(until: Date().addingTimeInterval(seconds))
        }
        let play = app.buttons["lamp-play"]
        let line = app.staticTexts["lamp-line"]
        let position = app.staticTexts["lamp-position"]
        let heading = app.staticTexts["lamp-exhibit"]
        let left = app.staticTexts["static-page-0"]
        let right = app.staticTexts["static-page-1"]
        if staticPages {
            guard left.waitForExistence(timeout: 35) else { XCTFail("Static page missing"); return }
        } else {
            let dot = app.buttons["controls"]
            guard dot.waitForExistence(timeout: 35) else { XCTFail("Reader missing"); return }
            if !app.buttons["目录"].exists { dot.tap() }
            app.buttons["目录"].tap()
            let entry = app.buttons["lamp-open"]
            guard entry.waitForExistence(timeout: 12) else { XCTFail("Lamp entry missing"); return }
            entry.tap()
            guard play.waitForExistence(timeout: 12) else { XCTFail("Lamp missing"); return }
            app.buttons["lamp-next"].tap()
        }
        var pausedPosition: String?
        var pausedProgress: String?
        func check(_ angle: CGFloat) {
            dwell(1.5)
            XCTAssertEqual(hinge.angle, angle, accuracy: 0.05)
            if staticPages {
                XCTAssertTrue(right.waitForExistence(timeout: 12))
                XCTAssertLessThan(left.frame.maxX, right.frame.minX)
            } else {
                if angle == 0 { XCTAssertTrue(heading.waitForExistence(timeout: 12)) }
                else { XCTAssertTrue(heading.waitForNonExistence(timeout: 12)) }
                XCTAssertTrue(play.isHittable)
                if let pausedPosition {
                    XCTAssertEqual(position.value as? String, pausedPosition)
                    XCTAssertEqual(play.value as? String, pausedProgress)
                    XCTAssertEqual(play.label, "朗读")
                } else {
                    XCTAssertEqual(position.value as? String, "第 1 页，第 2 句")
                    XCTAssertTrue(line.label.contains("父亲用铅笔圈出我们的起点"))
                }
                if angle != 0 { XCTAssertLessThan(play.frame.maxX, line.frame.minX) }
            }
            print("PAIR", key, angle, app.frame)
        }
        check(0)
        mark("ready")
        func hingeCycle() {
            mark("fold")
            hinge.angle = .pi / 2
            check(.pi / 2)
            mark("half")
            mark("unfold")
            hinge.angle = .pi
            check(.pi)
            mark("hold")
            dwell(3.1)
            mark("close")
            hinge.angle = 0
            mark("returned")
            check(0)
            mark("closed")
            dwell(2)
        }
        for _ in 0..<3 { hingeCycle() }
        if !staticPages {
            app.buttons["lamp-next"].tap()
            XCTAssertEqual(position.value as? String, "第 1 页，第 3 句")
            dwell(1)
            app.buttons["上一句"].tap()
            XCTAssertEqual(position.value as? String, "第 1 页，第 2 句")
            dwell(1)
            // Measure provider discovery separately from the first range callback.
            // Do not extend the reader's cancellation deadline on slow simulators.
            mark("catalog")
            app.buttons["lamp-settings"].tap()
            guard app.buttons["lamp-preview"].waitForExistence(timeout: 12) else {
                XCTFail("Voice settings did not open")
                return
            }
            let option = app.buttons.matching(NSPredicate(format: "identifier BEGINSWITH %@", "lamp-voice-")).firstMatch
            guard option.waitForExistence(timeout: 480) else {
                print("LAMP catalog state", app.staticTexts.allElementsBoundByIndex.map { $0.label })
                XCTFail("No installed Chinese voice became available")
                return
            }
            mark("voice")
            print("LAMP selected", option.label)
            let selected = app.buttons[option.identifier]
            selected.tap()
            XCTAssertTrue(selected.isSelected)
            guard app.staticTexts["lamp-warming"].waitForNonExistence(timeout: 120) else {
                XCTFail("Synthesizer still warming after voice selection")
                return
            }
            mark("synthReady")
            app.buttons["lamp-done"].tap()
            XCTAssertTrue(play.waitForExistence(timeout: 10))
            dwell(1)
            // Begin at the first sentence to leave time for a real pause
            // even when a simulator is slow to deliver accessibility actions.
            app.buttons["上一句"].tap()
            XCTAssertEqual(position.value as? String, "第 1 页，第 1 句")
            mark("play")
            play.tap()
            let deadline = Date().addingTimeInterval(45)
            while Date() < deadline && !(position.value as? String ?? "").contains("已跟读") {
                dwell(0.2)
            }
            guard (position.value as? String ?? "").contains("已跟读") else {
                XCTFail("No real speech callback: " + position.label)
                return
            }
            mark("speaking")
            guard play.label == "暂停" else { XCTFail("No pause window"); return }
            play.tap()
            dwell(0.6)
            pausedPosition = position.value as? String
            pausedProgress = play.value as? String
            guard let frozen = pausedProgress, frozen.hasPrefix("本页 "), pausedPosition != nil else {
                XCTFail("Missing speech cursor")
                return
            }
            XCTAssertEqual(play.label, "朗读")
            print("LAMP paused", pausedPosition ?? "", frozen)
            mark("paused")
            hingeCycle()
            mark("resume")
            play.tap()
            let limit = Date().addingTimeInterval(20)
            while Date() < limit && (play.value as? String) == frozen { dwell(0.2) }
            XCTAssertNotEqual(play.value as? String, frozen)
            mark("advanced")
            print("LAMP resumed", position.value ?? "", play.value ?? "")
            // The last range may already have finished. Never blindly tap
            // the control: its action changes to replay on completion.
            let done = XCTNSPredicateExpectation(predicate: NSPredicate(format: "label == %@", "重读本页"), object: play)
            guard XCTWaiter.wait(for: [done], timeout: 50) == .completed else {
                XCTFail("No natural completion: " + position.label)
                return
            }
            XCTAssertEqual(position.label, "本页已读完")
            XCTAssertEqual(play.value as? String, "本页 100%")
            mark("finished")
            dwell(1)
            play.tap()
            let replayLimit = Date().addingTimeInterval(12)
            while Date() < replayLimit && play.label == "重读本页" { dwell(0.15) }
            XCTAssertEqual(play.label, "暂停")
            XCTAssertNotEqual(play.value as? String, "本页 100%")
            mark("replay")
            dwell(1)
            app.buttons["lamp-close"].tap()
            XCTAssertTrue(app.buttons["controls"].waitForExistence(timeout: 12))
            mark("stopped")
        }
        mark("done")
    }
}

@MainActor
final class VoiceProofTests: XCTestCase {
    func testTempoSamples() {
        let app = XCUIApplication()
        let device = XCUIDevice.shared
        guard let hinge = device.hinge else { XCTFail("Duo hinge required"); return }
        let angle = hinge.angle
        let orientation = device.orientation
        defer { app.terminate(); device.orientation = orientation; hinge.angle = angle }
        func mark(_ name: String) {
            print("DUO_EVENT", "voice", name, Date().timeIntervalSince1970)
        }
        func dwell(_ seconds: Double) {
            RunLoop.current.run(until: Date().addingTimeInterval(seconds))
        }
        hinge.angle = 0
        device.orientation = .portrait
        app.launchArguments = ["-nosplash", "-reader", "-edition=reader.sample.hills", "-voiceProof"]
        app.launch()
        let dot = app.buttons["controls"]
        guard dot.waitForExistence(timeout: 35) else { XCTFail("Reader missing"); return }
        if !app.buttons["目录"].exists { dot.tap() }
        app.buttons["目录"].tap()
        let entry = app.buttons["lamp-open"]
        guard entry.waitForExistence(timeout: 12) else { XCTFail("Missing lamp"); return }
        entry.tap()
        let settings = app.buttons["lamp-settings"]
        guard settings.waitForExistence(timeout: 12) else { XCTFail("Missing settings"); return }
        mark("catalog")
        settings.tap()
        let option = app.buttons.matching(NSPredicate(format: "identifier BEGINSWITH %@", "lamp-voice-")).firstMatch
        guard option.waitForExistence(timeout: 500) else { XCTFail("No installed Chinese voice"); return }
        let selected = app.buttons[option.identifier]
        print("LAMP selected", option.label)
        mark("choice")
        selected.tap()
        XCTAssertTrue(selected.isSelected)
        let status = app.staticTexts["lamp-proof"]
        let complete = XCTNSPredicateExpectation(predicate: NSPredicate(format: "label == %@", "样本已生成"), object: status)
        guard XCTWaiter.wait(for: [complete], timeout: 180) == .completed else {
            XCTFail("Missing sample buffers: " + (status.exists ? status.label : "no status"))
            return
        }
        mark("samples")
        for name in ["calm", "brisk", "natural"] {
            let tempo = app.buttons["lamp-tempo-" + name]
            tempo.tap()
            XCTAssertTrue(tempo.isSelected)
            XCTAssertTrue(selected.isSelected)
            mark(name)
            dwell(0.7)
        }
        app.buttons["lamp-done"].tap()
        let play = app.buttons["lamp-play"]
        guard play.waitForExistence(timeout: 12) else { XCTFail("Missing playback"); return }
        app.buttons["lamp-next"].tap()
        let exhibit = app.staticTexts["lamp-exhibit"]
        for value in [CGFloat.pi / 2, .pi, 0] {
            mark(value == 0 ? "close" : (value == .pi ? "unfold" : "fold"))
            hinge.angle = value
            dwell(1.5)
            XCTAssertEqual(hinge.angle, value, accuracy: 0.05)
            if value == 0 { XCTAssertTrue(exhibit.waitForExistence(timeout: 12)) }
            else { XCTAssertTrue(exhibit.waitForNonExistence(timeout: 12)) }
            XCTAssertEqual(app.staticTexts["lamp-position"].value as? String, "第 1 页，第 2 句")
            XCTAssertEqual(play.label, "朗读")
            XCTAssertTrue(play.isHittable)
            if value == .pi { mark("hold"); dwell(3.1) }
        }
        mark("closed")
        dwell(2)
        settings.tap()
        XCTAssertTrue(app.buttons["lamp-tempo-natural"].waitForExistence(timeout: 12))
        XCTAssertTrue(app.buttons["lamp-tempo-natural"].isSelected)
        XCTAssertTrue(selected.isSelected)
        app.buttons["lamp-done"].tap()
        dwell(1)
        mark("done")
    }
}

@MainActor
final class DeskTests: XCTestCase {
    func testReaderServiceDesk() {
        let device = XCUIDevice.shared
        guard let hinge = device.hinge else { XCTFail("Duo hinge required"); return }
        let angle = hinge.angle
        let orientation = device.orientation
        let app = XCUIApplication()
        defer { app.terminate(); device.orientation = orientation; hinge.angle = angle }
        func mark(_ name: String) {
            print("DUO_EVENT", "desk", name, Date().timeIntervalSince1970)
        }
        func dwell(_ seconds: Double) {
            RunLoop.current.run(until: Date().addingTimeInterval(seconds))
        }
        func tap(_ id: String) {
            let button = app.buttons[id]
            guard button.waitForExistence(timeout: 15) else { XCTFail("Missing " + id); return }
            button.tap()
        }
        func checkDesk() {
            XCTAssertTrue(app.staticTexts["desk-title"].waitForExistence(timeout: 10))
            XCTAssertTrue(app.buttons["desk-阅读"].exists)
            XCTAssertTrue(app.buttons["desk-听读"].exists)
            XCTAssertTrue(app.buttons["desk-书馆"].exists)
        }
        hinge.angle = 0
        device.orientation = .portrait
        app.launchArguments = ["-nosplash"]
        app.launch()
        guard app.buttons["library-settings"].waitForExistence(timeout: 65) else { XCTFail("No library desk"); return }
        mark("library")
        tap("library-settings")
        checkDesk()
        let font = app.buttons["desk-font"]
        let prior = font.value as? String
        tap(font.isEnabled ? "desk-font" : "desk-smaller")
        let saved = font.value as? String
        XCTAssertNotNil(saved)
        XCTAssertNotEqual(saved, prior)
        tap("desk-stock-暖白")
        mark("paper")
        tap("desk-书馆")
        let lights = app.buttons["desk-lights"]
        guard lights.waitForExistence(timeout: 10) else { XCTFail("No lighting switch"); return }
        let before = lights.isSelected
        tap("desk-lights")
        XCTAssertEqual(lights.isSelected, !before)
        mark("lightsChanged")
        tap("desk-听读")
        tap("studio-zm_009")
        XCTAssertTrue(app.buttons["studio-zm_009"].isSelected)
        tap("studio-zf_001")
        XCTAssertTrue(app.buttons["studio-zf_001"].isSelected)
        tap("lamp-tempo-calm")
        XCTAssertTrue(app.buttons["lamp-tempo-calm"].isSelected)
        mark("voice")
        tap("appearance-done")
        app.terminate()
        app.launchArguments = ["-nosplash", "-reader", "-edition=reader.sample.hills", "-showcontrols", "-deskClock"]
        app.launch()
        guard app.buttons["controls"].waitForExistence(timeout: 35) else { XCTFail("No reader"); return }
        if !app.buttons["reading-appearance"].exists { tap("controls") }
        tap("reading-appearance")
        checkDesk()
        XCTAssertEqual(font.value as? String, saved)
        XCTAssertTrue(app.buttons["desk-stock-暖白"].isSelected)
        mark("reader")
        tap("desk-书馆")
        XCTAssertTrue(lights.waitForExistence(timeout: 10))
        XCTAssertEqual(lights.isSelected, !before)
        tap("desk-lights")
        XCTAssertEqual(lights.isSelected, before)
        mark("lightsRestored")
        tap("desk-阅读")
        func changeLayout(to enabled: Bool) {
            let current = app.buttons["desk-current-flow"]
            if !current.waitForExistence(timeout: 2) || !current.isHittable {
                app.swipeUp()
            }
            tap("desk-current-flow")
            XCTAssertEqual(current.isSelected, enabled)
        }
        changeLayout(to: true)
        tap("appearance-done")
        mark("flow")
        tap("flow-settings")
        checkDesk()
        XCTAssertEqual(font.value as? String, saved)
        changeLayout(to: false)
        tap("appearance-done")
        XCTAssertTrue(app.buttons["controls"].waitForExistence(timeout: 15))
        mark("original")
        if !app.buttons["目录"].exists { tap("controls") }
        tap("目录")
        tap("lamp-open")
        tap("lamp-next")
        tap("lamp-settings")
        checkDesk()
        XCTAssertTrue(app.buttons["lamp-tempo-calm"].isSelected)
        XCTAssertTrue(app.buttons["studio-zf_001"].isSelected)
        mark("lamp")
        tap("desk-阅读")
        XCTAssertEqual(font.value as? String, saved)
        tap("lamp-done")
        mark("fold")
        hinge.angle = .pi / 2
        XCTAssertTrue(app.staticTexts["lamp-exhibit"].waitForNonExistence(timeout: 15))
        dwell(1.5)
        tap("lamp-settings")
        checkDesk()
        tap("desk-书馆")
        XCTAssertEqual(hinge.angle, .pi / 2, accuracy: 0.05)
        XCTAssertTrue(app.buttons["desk-书馆"].isSelected)
        mark("unfold")
        hinge.angle = .pi
        dwell(1.5)
        XCTAssertEqual(hinge.angle, .pi, accuracy: 0.05)
        checkDesk()
        XCTAssertTrue(app.buttons["desk-书馆"].isSelected)
        XCTAssertEqual(lights.isSelected, before)
        mark("hold")
        dwell(3.1)
        tap("lamp-done")
        mark("close")
        hinge.angle = 0
        XCTAssertTrue(app.staticTexts["lamp-exhibit"].waitForExistence(timeout: 15))
        XCTAssertEqual(app.staticTexts["lamp-position"].value as? String, "第 1 页，第 2 句")
        XCTAssertEqual(hinge.angle, 0, accuracy: 0.05)
        mark("closed")
        dwell(2)
        let play = app.buttons["lamp-play"]
        let position = app.staticTexts["lamp-position"]
        // Start with a full page. Repeated accessibility queries while audio
        // plays can consume the entire last sentence on a busy simulator.
        tap("上一句")
        XCTAssertEqual(position.value as? String, "第 1 页，第 1 句")
        guard play.waitForExistence(timeout: 10), play.label == "朗读" else {
            XCTFail("Expected idle player before starting the page")
            return
        }
        mark("studioStart")
        play.tap()
        dwell(0.8)
        play.tap()
        guard play.label == "朗读",
              let frozen = play.value as? String, frozen != "本页 100%", frozen != "本页 0%",
              let pausedPosition = position.value as? String, pausedPosition.contains("已跟读") else {
            XCTFail("No mid-page pause observed before display change")
            return
        }
        print("STUDIO_PAUSED", frozen, pausedPosition)
        mark("studioPause")
        dwell(1.2)
        XCTAssertEqual(play.value as? String, frozen)
        // Carry the paused neural clip across a real simulator display change.
        let exhibit = app.staticTexts["lamp-exhibit"]
        print("STUDIO_OPEN", Date().timeIntervalSince1970)
        hinge.angle = .pi
        XCTAssertTrue(exhibit.waitForNonExistence(timeout: 15))
        XCTAssertTrue(play.waitForExistence(timeout: 15))
        dwell(2)
        XCTAssertEqual(hinge.angle, .pi, accuracy: 0.05)
        XCTAssertEqual(play.label, "朗读")
        XCTAssertEqual(play.value as? String, frozen)
        XCTAssertEqual(position.value as? String, pausedPosition)
        print("STUDIO_CLOSE", Date().timeIntervalSince1970)
        hinge.angle = 0
        XCTAssertTrue(exhibit.waitForExistence(timeout: 15))
        XCTAssertEqual(hinge.angle, 0, accuracy: 0.05)
        XCTAssertEqual(play.label, "朗读")
        XCTAssertEqual(play.value as? String, frozen)
        XCTAssertEqual(position.value as? String, pausedPosition)
        tap("lamp-play")
        mark("studioResume")
        XCTAssertTrue(play.wait(for: \.label, toEqual: "重读本页", timeout: 35))
        XCTAssertEqual(play.value as? String, "本页 100%")
        XCTAssertEqual(position.value as? String, "第 1 页，第 3 句，已跟读")
        mark("studioEnd")
        dwell(2)
        tap("lamp-settings")
        tap("parallel-open")
        let control = app.buttons["parallel-play"]
        guard control.waitForExistence(timeout: 20) else { XCTFail("Missing paragraph player"); return }
        mark("paragraph")
        tap("parallel-second")
        XCTAssertTrue(app.buttons["parallel-line-1"].isSelected)
        tap("parallel-first")
        XCTAssertTrue(app.buttons["parallel-line-0"].isSelected)
        XCTAssertEqual(control.value as? String, "0%")
        control.tap()
        XCTAssertTrue(control.wait(for: \.label, toEqual: "重读选段", timeout: 35))
        XCTAssertEqual(control.value as? String, "100%")
        mark("mandarinEnd")
        tap("parallel-menu")
        tap("parallel-en")
        XCTAssertEqual(control.value as? String, "0%")
        XCTAssertTrue(app.buttons["parallel-line-0"].label.contains("harbor"))
        tap("parallel-second")
        guard let cursor = control.value as? String, cursor != "0%", cursor != "100%" else {
            XCTFail("Expected the English second sentence"); return
        }
        mark("parallelOpen")
        hinge.angle = .pi
        dwell(3)
        XCTAssertEqual(hinge.angle, .pi, accuracy: 0.05)
        XCTAssertEqual(control.value as? String, cursor)
        XCTAssertTrue(app.buttons["parallel-line-1"].isSelected)
        mark("parallelClose")
        hinge.angle = 0
        dwell(3)
        XCTAssertEqual(hinge.angle, 0, accuracy: 0.05)
        XCTAssertEqual(control.value as? String, cursor)
        control.tap()
        XCTAssertTrue(control.wait(for: \.label, toEqual: "重读选段", timeout: 25))
        XCTAssertEqual(control.value as? String, "100%")
        mark("englishEnd")
        tap("parallel-done")
        tap("lamp-done")
        XCTAssertTrue(play.waitForExistence(timeout: 15))
        mark("parallelDone")
        dwell(2)
        app.terminate()
        app.launchArguments = ["-nosplash", "-reader", "-edition=reader.sample.mist", "-showcontrols", "-lampFixture"]
        app.launch()
        guard app.buttons["controls"].waitForExistence(timeout: 45) else { XCTFail("No harbor reader"); return }
        if !app.buttons["目录"].exists { tap("controls") }
        tap("目录")
        tap("lamp-open")
        mark("harbor")
        tap("lamp-mode")
        tap("lamp-import")
        guard app.staticTexts["lamp-position"].wait(for: \.label, toEqual: "整页叙述已就绪", timeout: 20)
        else { XCTFail("Local narration import failed"); return }
        tap("lamp-mode")
        tap("lamp-continuous")
        for _ in 0..<3 { tap("lamp-next") }
        XCTAssertEqual(position.value as? String, "第 1 页，第 4 句")
        tap("lamp-next")
        XCTAssertEqual(position.value as? String, "第 2 页，第 1 句")
        tap("上一句")
        XCTAssertEqual(position.value as? String, "第 1 页，第 4 句")
        mark("harborReturn")
        play.tap()
        let advanced = Date().addingTimeInterval(35)
        while Date() < advanced {
            if (position.value as? String ?? "").hasPrefix("第 2 页，") { break }
            dwell(0.2)
        }
        guard (position.value as? String ?? "").hasPrefix("第 2 页，") else {
            XCTFail("Continuous reading did not advance")
            return
        }
        mark("autoPage")
        play.tap()
        XCTAssertEqual(play.label, "朗读")
        guard let savedLine = position.value as? String, savedLine.hasPrefix("第 2 页，"),
              let savedPercent = play.value as? String else {
            XCTFail("Missing second page pause")
            return
        }
        print("HARBOR_PAUSED", savedLine, savedPercent)
        dwell(1.5)
        XCTAssertEqual(play.value as? String, savedPercent)
        tap("lamp-mode")
        tap("lamp-continuous")
        XCTAssertEqual(position.value as? String, savedLine)
        mark("singleAgain")
        play.tap()
        XCTAssertTrue(play.wait(for: \.label, toEqual: "重读本页", timeout: 50))
        XCTAssertEqual(play.value as? String, "本页 100%")
        XCTAssertTrue((position.value as? String ?? "").hasPrefix("第 2 页，"))
        tap("lamp-close")
        dwell(1)
        if !app.buttons["目录"].exists { tap("controls") }
        tap("目录")
        tap("lamp-open")
        XCTAssertTrue(position.waitForExistence(timeout: 15))
        XCTAssertEqual(position.value as? String, "第 2 页，第 1 句")
        mark("harborEnd")
        dwell(2)
    }
}
#endif
