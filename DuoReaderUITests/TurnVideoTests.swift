import XCTest
#if HAS_XCUI_HINGE
import XCUIAutomation
#endif

@MainActor
final class TurnVideoTests: XCTestCase {
    func testCoverTurns() { exercise(spread: false) }
    func testSpreadTurns() { exercise(spread: true) }

    func testCoverVoiceSettings() { exercise(spread: false, voiceSettings: true) }
    func testSpreadVoiceSettings() { exercise(spread: true, voiceSettings: true) }

    private func exercise(spread: Bool, voiceSettings: Bool = false) {
        #if targetEnvironment(simulator) && HAS_XCUI_HINGE
        var restore: (() -> Void)?
        defer { restore?() }
        if !spread {
            guard let hinge = XCUIDevice.shared.hinge else {
                XCTFail("Selected Duo runtime lacks the advertised hinge")
                return
            }
            let initial = hinge.angle
            restore = { hinge.angle = initial }
            hinge.angle = 0
        }
        #endif
        let app = XCUIApplication()
        app.launchArguments = ["-nosplash", "-reader", "-hingeFeedback", "-turnAudit", "-slowTurnFrames"]
        if spread { app.launchArguments += ["-folioLab"] }
        app.launch()
        let dot = app.buttons["controls"]
        guard dot.waitForExistence(timeout: 30) else { XCTFail("Reader missing"); return }
        func check(_ expected: String, initial: Bool = false, pose: String? = nil, axis: String? = nil) {
            let deadline = Date().addingTimeInterval(8)
            var state = ""
            repeat {
                RunLoop.current.run(until: Date().addingTimeInterval(0.25))
                state = dot.value as? String ?? ""
                let fields = Set(state.split(separator: " ").map(String.init))
                let status = pose ?? (spread ? "open" : "closed")
                let degrees = status == "closed" ? 0 : (status == "partial" ? 90 : 180)
                // The Duo reports 93° opening and 87° closing at a 90° set point.
                // Only real partial callbacks can drift. Keep fixture and stops exact.
                let tolerance = !spread && status == "partial" ? 4 : 0
                let angle = fields.first { $0.hasPrefix("deg=") }.flatMap { Int($0.dropFirst(4)) }
                // The lab opens on the right leaf. Returning to this spread
                // by turning back instead selects the left leaf.
                let first = String(expected.prefix { $0 != "," })
                let anchor = initial && spread ? "2" : (pose == nil ? first : (spread ? "3" : "2"))
                let required: Set<String> = [
                    "pages=" + expected, "anchor=" + anchor, "mode=book",
                    spread ? "source=fixture" : "source=api", "status=" + status
                ]
                let axes: Set<String> = status == "closed" ? ["axis=none"] : ["axis=vertical", "axis=horizontal"]
                if let angle, abs(angle - degrees) <= tolerance, required.isSubset(of: fields), !axes.isDisjoint(with: fields),
                   axis.map({ fields.contains("axis=" + $0) }) ?? true {
                    print("TURN VIDEO \(state)")
                    return
                }
            } while Date() < deadline
            XCTFail("Expected \(expected), got \(state)")
        }
        func drag(_ start: CGFloat, _ end: CGFloat, _ height: CGFloat, _ expected: String) {
            let a = app.coordinate(withNormalizedOffset: CGVector(dx: start, dy: height))
            let b = app.coordinate(withNormalizedOffset: CGVector(dx: end, dy: height))
            a.press(forDuration: 0.15, thenDragTo: b, withVelocity: .slow, thenHoldForDuration: 1.1)
            RunLoop.current.run(until: Date().addingTimeInterval(0.65))
            check(expected)
        }
        let upper: CGFloat = spread ? 0.28 : 0.15
        let lower: CGFloat = spread ? 0.61 : 0.84
        check(spread ? "1,2" : "1", initial: true)
        let command = app.buttons["listen-now"]
        XCTAssertFalse(command.exists)
        XCTAssertFalse(app.buttons["阅读设置"].exists)
        let paper = app.coordinate(withNormalizedOffset: CGVector(dx: 0.33, dy: 0.51))
        paper.press(forDuration: 0.65)
        guard command.waitForExistence(timeout: 12) else { XCTFail("Hold did not reveal paper tools"); return }
        let close = app.buttons["controls"]
        XCTAssertFalse(command.frame.intersects(close.frame))
        paper.tap()
        XCTAssertTrue(command.waitForNonExistence(timeout: 10))
        check(spread ? "1,2" : "1", initial: true)
        RunLoop.current.run(until: Date().addingTimeInterval(1))
        // Start on visible paper, clear of the Duo system toolbar.
        let right: CGFloat = spread ? 0.92 : 0.76
        drag(right, 0.12, lower, spread ? "3,4" : "2")
        drag(right, right - 0.11, upper, spread ? "3,4" : "2")
        drag(right, 0.12, upper, spread ? "5,6" : "3")
        drag(0.08, 0.88, lower, spread ? "3,4" : "2")
        drag(0.08, 0.88, spread ? 0.43 : 0.50, spread ? "1,2" : "1")
        // Release immediately at speed. No hold and no post-drag sleep
        // between these two gestures. XCTest may still wait for app idle.
        func flick(_ a: CGFloat, _ b: CGFloat) {
            let from = app.coordinate(withNormalizedOffset: CGVector(dx: a, dy: lower))
            let to = app.coordinate(withNormalizedOffset: CGVector(dx: b, dy: lower))
            from.press(forDuration: 0.06, thenDragTo: to, withVelocity: .fast, thenHoldForDuration: 0)
        }
        flick(right, 0.20)
        flick(right, 0.20)
        check(spread ? "5,6" : "3")
        flick(0.08, 0.80)
        check(spread ? "3,4" : "2")
        // Keep the noninitial anchor across the transition. The official path
        // never launches the layout laboratory or presses its pose button.
        if spread {
            for (status, axis) in [("partial","vertical"), ("open","vertical"),
                                   ("partial","horizontal"), ("closed","none"), ("open","vertical")] {
                app.buttons["next-pose"].tap()
                check(status == "closed" ? "3" : "3,4", pose: status, axis: axis)
            }
        } else {
            #if targetEnvironment(simulator) && HAS_XCUI_HINGE
            if let hinge = XCUIDevice.shared.hinge {
                let cover = app.frame.size
                for (status, angle) in [("partial", CGFloat.pi / 2), ("open", .pi),
                                        ("partial", .pi / 2), ("closed", 0)] {
                    hinge.angle = angle
                    check(status == "closed" ? "2" : "1,2", pose: status)
                    XCTAssertEqual(hinge.angle, angle, accuracy: 0.05)
                    XCTAssertEqual(app.frame.size != cover, status != "closed")
                    XCTAssertTrue(app.staticTexts["page-2"].exists)
                    XCTAssertEqual(app.staticTexts["page-1"].exists, status != "closed")
                }
            } else {
                XCTFail("Lost the Duo hinge after turning")
            }
            #else
            print("HINGE closed callback only. Automated motion unavailable.")
            #endif
        }
        if voiceSettings {
            checkLamp(app, spread: spread)
        } else {
            let listen = app.buttons["listen-now"]
            XCTAssertFalse(listen.exists)
            app.coordinate(withNormalizedOffset: CGVector(dx: 0.35, dy: 0.55)).press(forDuration: 0.65)
            guard listen.waitForExistence(timeout: 20) else { XCTFail("Missing one-tap listening"); return }
            listen.tap()
            let back = app.buttons["lamp-close"]
            guard back.waitForExistence(timeout: 30) else { XCTFail("Missing return from listening"); return }
            let position = app.staticTexts["lamp-position"]
            XCTAssertTrue(position.waitForExistence(timeout: 15))
            let expected = spread ? "第 3 页" : "第 2 页"
            XCTAssertTrue((position.value as? String)?.contains(expected) == true)
            print("LISTEN FROM PAGE", position.value ?? "", app.buttons["lamp-play"].label)
            back.tap()
            XCTAssertTrue(dot.waitForExistence(timeout: 30))
            XCTAssertFalse(listen.exists)
            print("PAPER TOOLS hidden at entry, hold, dismiss, turn, listen and return passed")
        }
        check(spread ? "3,4" : "2")
        RunLoop.current.run(until: Date().addingTimeInterval(1))
    }

    private func checkLamp(_ app: XCUIApplication, spread: Bool) {
        if !app.buttons["目录"].exists { app.buttons["controls"].tap() }
        app.buttons["目录"].tap()
        let entry = app.buttons["lamp-open"]
        guard entry.waitForExistence(timeout: 10) else { XCTFail("Missing listening entry"); return }
        entry.tap()
        let position = app.staticTexts["lamp-position"]
        let play = app.buttons["lamp-play"]
        guard play.waitForExistence(timeout: 10) else { XCTFail("Missing reading lamp"); return }
        XCTAssertEqual(play.label, "朗读")
        app.buttons["lamp-next"].tap()
        let expected = spread ? "第 3 页，第 2 句" : "第 2 页，第 2 句"
        XCTAssertEqual(position.value as? String, expected)
        if spread {
            for _ in 0..<5 {
                app.buttons["next-pose"].tap()
                XCTAssertEqual(position.value as? String, expected)
                XCTAssertEqual(play.label, "朗读")
            }
        }
        #if targetEnvironment(simulator) && HAS_XCUI_HINGE
        if !spread, let hinge = XCUIDevice.shared.hinge {
            let cover = app.frame.size
            let line = app.staticTexts["lamp-line"]
            for target in [CGFloat.pi / 2, .pi, .pi / 2, 0] {
                hinge.angle = target
                let deadline = Date().addingTimeInterval(10)
                var matched = false
                repeat {
                    RunLoop.current.run(until: Date().addingTimeInterval(0.25))
                    guard play.exists, line.exists, position.exists else { continue }
                    let bounds = app.frame
                    let button = play.frame
                    let words = line.frame
                    guard !button.isEmpty, !words.isEmpty, bounds.intersects(words),
                          bounds.contains(button) else { continue }
                    matched = target == 0
                        ? bounds.size == cover && words.maxY <= button.minY
                        : bounds.size != cover && button.maxX < bounds.midX && words.minX > bounds.midX
                } while !matched && Date() < deadline
                XCTAssertTrue(matched, "Lamp panes did not settle at " + String(Double(target)))
                XCTAssertEqual(hinge.angle, target, accuracy: 0.05)
                XCTAssertEqual(position.value as? String, expected)
                XCTAssertEqual(play.label, "朗读")
                print("LAMP hinge", target, app.frame, play.frame, line.frame, position.value ?? "")
            }
        }
        #endif
        if !spread {
            let exhibit = app.staticTexts["lamp-exhibit"]
            XCTAssertTrue(exhibit.waitForExistence(timeout: 6))
            XCTAssertTrue(exhibit.label.contains("文学馆"))
            XCTAssertLessThan(exhibit.frame.maxY, app.staticTexts["lamp-line"].frame.minY)
            let screen = app.frame
            if screen.width >= 390 && screen.height > screen.width {
                for element in [exhibit, app.staticTexts["lamp-line"], play] {
                    XCTAssertEqual(element.frame.midX, screen.midX, accuracy: 2)
                }
            }
            print("LAMP exhibit", exhibit.label, exhibit.frame, screen)
        }
        print("LAMP retained " + expected)
        app.buttons["lamp-settings"].tap()
        let preview = app.buttons["lamp-preview"]
        guard preview.waitForExistence(timeout: 8) else { XCTFail("Missing voice preview"); return }
        XCTAssertEqual(preview.label, "试听这两句")
        XCTAssertTrue(app.buttons["系统自动 · 根据正文语言选择"].exists)
        // Cold simulator voice services may take minutes to enumerate.
        // Wait for an actual installed voice before starting the short playback deadline.
        let voice = app.buttons.matching(NSPredicate(format: "identifier BEGINSWITH %@", "lamp-voice-")).firstMatch
        guard voice.waitForExistence(timeout: 350) else {
            print("LAMP voice state", app.staticTexts.allElementsBoundByIndex.map { $0.label })
            XCTFail("No installed voice became ready")
            return
        }
        print("LAMP voice", voice.label)
        let selected = app.buttons[voice.identifier]
        selected.tap()
        XCTAssertTrue(selected.isSelected)
        XCTAssertTrue(app.staticTexts["lamp-warming"].waitForNonExistence(timeout: 220))
        app.buttons["lamp-done"].tap()
        XCTAssertTrue(play.waitForExistence(timeout: 8))
        XCTAssertEqual(position.value as? String, expected)
        XCTAssertEqual(play.label, "朗读")
        print("LAMP returned from settings " + expected)
        play.tap()
        let deadline = Date().addingTimeInterval(45)
        while Date() < deadline && !((position.value as? String)?.contains("已跟读") ?? false) {
            RunLoop.current.run(until: Date().addingTimeInterval(0.15))
        }
        print("LAMP speech status: " + position.label + " " + (position.value as? String ?? ""))
        guard (position.value as? String)?.contains("已跟读") == true else {
            XCTFail("No speech range callback")
            app.buttons["lamp-close"].tap()
            return
        }
        // A delayed tap on a finished page restarts it. When already on
        // the final sentence, require a natural finish instead.
        if !app.buttons["lamp-next"].isEnabled || play.label == "重读本页" {
            let finished = NSPredicate(format: "label == %@", "重读本页")
            let done = XCTNSPredicateExpectation(predicate: finished, object: play)
            XCTAssertEqual(XCTWaiter.wait(for: [done], timeout: 35), .completed)
            XCTAssertEqual(position.label, "本页已读完")
            print("LAMP reached end", position.value ?? "")
        } else {
            guard play.label == "暂停" else {
                XCTFail("Playback stopped before the final sentence")
                app.buttons["lamp-close"].tap()
                return
            }
            play.tap()
            XCTAssertEqual(play.label, "朗读")
            print("LAMP paused", position.value ?? "")
        }
        app.buttons["lamp-close"].tap()
    }
}
