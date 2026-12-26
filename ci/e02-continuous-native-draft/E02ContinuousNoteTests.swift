import XCTest

/// Genuine double tap of painted curated source, not direct callback injection.
final class E02ContinuousNoteTests: XCTestCase {
    private let quote = "雾从港口漫进来的时候，灯塔的光一圈一圈扫过水面。林晚舟站在栈桥尽头，手里捏着一封迟到了三年的信。"
    private let message = "E02 actual continuous source note"
    private let flags = ["-reader", "-nosplash", "-hingeFeedback", "-flowTest", "-folioLab", "-edition=reader.sample.mist", "-e02CanvasProbe"]
    private func ready(_ e: XCUIElement, _ reason: String) throws {
        guard e.waitForExistence(timeout: 40) else { throw failure(reason + " missing") }
        let end = Date().addingTimeInterval(12)
        while !e.isHittable && Date() < end { RunLoop.current.run(until: Date().addingTimeInterval(0.15)) }
        guard e.isHittable else { throw failure(reason + " not hittable") }
    }
    private func failure(_ reason: String) -> NSError { NSError(domain: "E02 actual UI: " + reason, code: 1) }
    private func tap(_ e: XCUIElement, _ reason: String) throws { try ready(e, reason); e.tap() }
    private func unique(_ query: XCUIElementQuery, _ reason: String) throws -> XCUIElement {
        let e = query.firstMatch; try ready(e, reason)
        guard query.count == 1 else { throw failure(reason + " not unique") }; return e
    }
    private func state(_ app: XCUIApplication, offset: Int, font: Int) throws {
        let until = Date().addingTimeInterval(35)
        repeat {
            let elements = [app.buttons["flow-restore"], app.staticTexts["flow-position"]].filter { $0.exists && $0.isHittable }
            if elements.count == 1, let value = elements[0].value as? String {
                let tokens = Set(value.split(separator: " ").map(String.init))
                if tokens.isSuperset(of: ["offset=\(offset)", "font=\(font)", "original=1", "book=reader.sample.mist"]) { return }
            }
            RunLoop.current.run(until: Date().addingTimeInterval(0.2))
        } while Date() < until
        throw failure("continuous source position/font mismatch")
    }
    private func collapse(_ app: XCUIApplication) throws {
        if app.buttons["flow-focus"].exists { try tap(app.buttons["flow-focus"], "collapse real toolbar") }
        try ready(app.buttons["flow-restore"], "collapsed real reader")
    }
    private func doubleTapActual(_ app: XCUIApplication) throws {
        try collapse(app)
        let canvas = try unique(app.descendants(matching: .any).matching(identifier: "e02-actual-canvas"), "actual rendered Canvas")
        guard let value = canvas.value as? String else { throw failure("missing real Canvas geometry") }
        var fields: [String:Double] = [:]
        for token in value.split(separator: " ") {
            let pair = token.split(separator: "=")
            guard pair.count == 2, let number = Double(pair[1]), number.isFinite,
                  fields.updateValue(number, forKey: String(pair[0])) == nil else { throw failure("bad real Canvas geometry") }
        }
        guard Set(fields.keys) == ["offset","x","y","w","h"], fields["offset"] == 12,
              let x = fields["x"], let y = fields["y"], let w = fields["w"], let h = fields["h"],
              x > 2, y > 2, x < w-2, y < h-2,
              abs(Double(canvas.frame.width)-w) <= 1, abs(Double(canvas.frame.height)-h) <= 1,
              app.frame.contains(CGPoint(x: canvas.frame.minX+CGFloat(x), y: canvas.frame.minY+CGFloat(y))) else {
            throw failure("actual Canvas frame differs from painted CTFrame")
        }
        canvas.coordinate(withNormalizedOffset: CGVector(dx: CGFloat(x/w), dy: CGFloat(y/h))).doubleTap()
        let heading = app.staticTexts.matching(NSPredicate(format: "label CONTAINS %@ AND label CONTAINS %@", "雾港来信", "第 1 页"))
        _ = try unique(heading, "actual original page heading")
        _ = try unique(app.staticTexts.matching(NSPredicate(format: "label == %@", quote)), "actual exact paragraph")
        try ready(app.textViews["note-text"], "actual editor")
        XCTAssertFalse(canvas.isHittable, "underlying reader must be shielded by actual editor")
    }
    func testActualCanvasNoteSaveReflowColdReopen() throws {
        continueAfterFailure = false
        let app = XCUIApplication()
        app.launchArguments = flags + ["-resetFlow", "-showcontrols"]
        app.launch()
        try tap(try unique(app.buttons.matching(NSPredicate(format: "label == %@", "目录")), "actual fixed reader contents"), "open contents")
        try tap(app.buttons["flow-start"], "actual continuous mode")
        try state(app, offset: 0, font: 20)
        try doubleTapActual(app)
        let editor = app.textViews["note-text"]
        XCTAssertEqual(editor.value as? String ?? "", "")
        try tap(editor, "type note"); editor.typeText(message)
        XCTAssertEqual(editor.value as? String, message)
        try tap(app.buttons["note-save"], "actual save")
        XCTAssertTrue(editor.waitForNonExistence(timeout: 15))
        try state(app, offset: 12, font: 20)
        print("E02_ACTUAL_NOTE_SAVED offset=12 original=1 font=20")
        try collapse(app); try tap(app.buttons["flow-restore"], "open actual tools")
        try tap(app.buttons["flow-settings"], "actual appearance")
        // Current combined35 uses a native Stepper, no direct state writes.
        try ready(app.buttons["appearance-done"], "actual appearance sheet")
        let stepperQuery = app.steppers.matching(NSPredicate(format: "label CONTAINS %@", "连续排版字号"))
        // Form rows can be offscreen on narrow phones; scroll only inside
        // the real appearance collection/scroll view, with a small bound.
        for _ in 0..<5 {
            if stepperQuery.firstMatch.exists && stepperQuery.firstMatch.isHittable { break }
            let forms = (app.collectionViews.allElementsBoundByIndex + app.scrollViews.allElementsBoundByIndex).filter { $0.exists && $0.isHittable }
            guard forms.count == 1 else { throw failure("actual appearance form not uniquely accessible") }
            forms[0].swipeUp()
        }
        let stepper = try unique(stepperQuery, "continuous font Stepper")
        let increment = try unique(stepper.buttons.matching(NSPredicate(format: "label IN %@", ["Increment", "增加", "增大"])), "actual increment")
        try tap(increment, "increase continuous font")
        try tap(app.buttons["appearance-done"], "close real appearance")
        try state(app, offset: 12, font: 22)
        print("E02_ACTUAL_NOTE_REFLOW offset=12 original=1 font=22")
        app.terminate(); XCTAssertEqual(app.state, .notRunning)
        app.launchArguments = flags
        app.launch()
        try state(app, offset: 12, font: 22)
        print("E02_ACTUAL_COLD_READER offset=12 original=1 font=22")
        try doubleTapActual(app)
        XCTAssertEqual(app.textViews["note-text"].value as? String, message)
        try tap(try unique(app.buttons.matching(NSPredicate(format: "label == %@", "取消")), "actual cancel"), "close reopened note")
        XCTAssertTrue(app.textViews["note-text"].waitForNonExistence(timeout: 15))
        try state(app, offset: 12, font: 22)
        print("E02_ACTUAL_NOTE_REOPENED offset=12 original=1 font=22")
        app.terminate(); XCTAssertEqual(app.state, .notRunning)
    }
}
