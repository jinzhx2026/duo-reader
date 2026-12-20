import XCTest
#if HAS_XCUI_HINGE
import XCUIAutomation
#endif

@MainActor
final class DraftTests: XCTestCase {
    private let app = XCUIApplication()
    private var field: XCUIElement { app.textViews["note-text"] }
    private var save: XCUIElement { app.buttons["note-save"] }
    private var evidence: String { save.value as? String ?? "" }
    private let draft = "712905"

    private func tap(_ element: XCUIElement) throws {
        let ok = element.waitForExistence(timeout: 16) &&
            element.wait(for: \.isHittable, toEqual: true, timeout: 8)
        _ = try XCTUnwrap(ok ? element : nil, "Cannot tap \(element)")
        element.tap()
    }

    private func open() throws {
        let dot = app.buttons["controls"]
        XCTAssertTrue(dot.waitForExistence(timeout: 25))
        XCTAssertTrue((dot.value as? String ?? "").split(separator: " ").contains("anchor=1"))
        if !app.buttons["page-note"].exists { try tap(dot) }
        try tap(app.buttons["page-note"])
        XCTAssertTrue(field.waitForExistence(timeout: 12))
    }

    private func check(_ stage: String, _ text: String, status: String? = nil, cursor: Int? = nil, length: Int = 0) throws {
        let until = Date().addingTimeInterval(12)
        repeat {
            if field.exists && save.exists && evidence.contains("page=1 ") &&
                (status.map { evidence.contains("status=" + $0) } ?? true) &&
                (field.value as? String ?? "") == text { break }
            Thread.sleep(forTimeInterval: 0.2)
        } while Date() < until
        Thread.sleep(forTimeInterval: 0.7)
        let shot = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        shot.name = stage
        shot.lifetime = .keepAlways
        add(shot)
        let state = evidence
        let value = field.value as? String ?? ""
        print("DRAFT \(stage) epoch=\(Date().timeIntervalSince1970) \(state) keyboard=\(app.keyboards.count) text=\(value) field=\(field.frame) host=\(app.frame)")
        XCTAssertTrue(state.contains("page=1 "), state)
        if let status { XCTAssertTrue(state.contains("status=" + status), state) }
        XCTAssertEqual(value, text, stage)
        if length > 0 { XCTAssertTrue(state.contains("focus=true"), state) }
        if state.contains("focus=true") {
            XCTAssertTrue(state.contains("cursor=\(cursor ?? text.utf16.count):\(length)"), state)
        }
    }

    private func begin() throws {
        continueAfterFailure = false
        app.launchArguments = ["-nosplash", "-reader", "-hingeFeedback", "-draftEvidence"]
        app.launch()
        try open()
        try tap(field)
        field.typeText(draft)
        try check("typed", draft)
        XCTAssertTrue(evidence.contains("focus=true"))
    }

    private func finish() throws {
        if !evidence.contains("focus=true") {
            try tap(field)
            try check("retapped", draft)
        }
        XCTAssertTrue(evidence.contains("focus=true"))
        field.typeText("84")
        try check("resumed", draft + "84")
        try tap(save)
        XCTAssertTrue(field.waitForNonExistence(timeout: 10))
        try open()
        try check("saved", draft + "84")
        try tap(field)
        // A tap in an existing note can place the caret at either end or inside.
        // Measure it before editing. Never derive the expected string from the result.
        Thread.sleep(forTimeInterval: 0.8)
        let before = evidence
        XCTAssertTrue(before.contains("focus=true"))
        let raw = try XCTUnwrap(before.split(separator: " ").first { $0.hasPrefix("cursor=") })
        let parts = raw.dropFirst(7).split(separator: ":")
        XCTAssertEqual(parts.count, 2)
        let start = try XCTUnwrap(Int(parts[0]))
        let length = try XCTUnwrap(Int(parts[1]))
        let saved = (draft + "84") as NSString
        XCTAssertTrue((0...saved.length).contains(start))
        XCTAssertTrue((0...(saved.length - start)).contains(length))
        let expected = saved.replacingCharacters(in: NSRange(location: start, length: length), with: "66")
        print("DRAFT preEdit epoch=\(Date().timeIntervalSince1970) \(before) expected=\(expected)")
        field.typeText("66")
        try check("unsaved", expected, cursor: start + 2)
        try tap(app.buttons["取消"])
        XCTAssertTrue(field.waitForNonExistence(timeout: 10))
        try open()
        try check("cancelled", draft + "84")
    }

    func testDuoDraft() throws {
        #if HAS_XCUI_HINGE
        let h = try XCTUnwrap(XCUIDevice.shared.hinge)
        let original = h.angle
        defer { h.angle = original }
        h.angle = 0
        try begin()
        for (name, angle, status) in [("unfold", CGFloat.pi, "open"),
                                      ("partial", .pi/2, "partial"),
                                      ("cover", 0, "closed"), ("reopen", .pi, "open"),
                                      ("back", 0, "closed")] {
            h.angle = angle
            try check(name, draft, status: status)
            XCTAssertEqual(h.angle, angle, accuracy: 0.05)
        }
        try finish()
        #else
        XCTFail("Duo hinge support required")
        #endif
    }

    func testPhoneDraft() throws {
        try begin()
        XCUIDevice.shared.press(.home)
        XCTAssertTrue(app.wait(for: .runningBackground, timeout: 10) || app.state == .runningBackgroundSuspended)
        app.activate()
        try check("foreground", draft)
        try finish()
    }

    private let phrase = "31 pencil 42"

    private func selectWord() throws {
        continueAfterFailure = false
        app.launchArguments = ["-nosplash", "-reader", "-hingeFeedback", "-draftEvidence"]
        app.launch()
        try open()
        try tap(field)
        field.typeText(phrase)
        try check("beforeSelection", phrase)
        let word = try XCTUnwrap(evidence.split(separator: " ").first { $0.hasPrefix("word=") })
        let xy = word.dropFirst(5).split(separator: ":").compactMap { Double($0) }
        XCTAssertEqual(xy.count, 2)
        let point = CGPoint(x: xy[0], y: xy[1])
        XCTAssertTrue(field.frame.contains(point), "\(point) outside \(field.frame)")
        let delta = CGVector(dx: point.x - field.frame.minX, dy: point.y - field.frame.minY)
        field.coordinate(withNormalizedOffset: .zero).withOffset(delta).doubleTap()
        try check("selected", phrase, cursor: 3, length: 6)
    }

    private func replaceWord() throws {
        field.typeText("86")
        try check("replaced", "31 86 42", cursor: 5)
        try tap(save)
        XCTAssertTrue(field.waitForNonExistence(timeout: 10))
        try open()
        try check("readback", "31 86 42")
    }

    func testDuoSelection() throws {
        #if HAS_XCUI_HINGE
        let hinge = try XCTUnwrap(XCUIDevice.shared.hinge)
        let previous = hinge.angle
        defer { hinge.angle = previous }
        hinge.angle = 0
        try selectWord()
        for (stage, target, status) in [("open", CGFloat.pi, "open"),
                                        ("half", .pi/2, "partial"),
                                        ("cover", 0, "closed"),
                                        ("reopen", .pi, "open"),
                                        ("return", 0, "closed")] {
            hinge.angle = target
            try check(stage, phrase, status: status, cursor: 3, length: 6)
            XCTAssertEqual(hinge.angle, target, accuracy: 0.05)
        }
        try replaceWord()
        #else
        XCTFail("Duo hinge support required")
        #endif
    }

    func testPhoneSelection() throws {
        try selectWord()
        XCUIDevice.shared.press(.home)
        XCTAssertTrue(app.wait(for: .runningBackground, timeout: 10) || app.state == .runningBackgroundSuspended)
        app.activate()
        try check("foreground", phrase, cursor: 3, length: 6)
        try replaceWord()
    }
}
