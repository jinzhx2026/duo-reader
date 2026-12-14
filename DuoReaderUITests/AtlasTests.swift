import XCTest

@MainActor
final class AtlasTests: XCTestCase {
    private func button(_ name: String, in app: XCUIApplication, timeout: TimeInterval = 15) throws -> XCUIElement {
        let value = app.buttons[name]
        let ready = value.waitForExistence(timeout: timeout) &&
            value.wait(for: \.isHittable, toEqual: true, timeout: 8)
        return try XCTUnwrap(ready ? value : nil, "Missing \(name)")
    }

    private func capture(_ name: String) {
        let shot = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        shot.name = name
        shot.lifetime = .keepAlways
        add(shot)
    }

    func testTwoBooksShareTheLighthouse() throws {
        let app = XCUIApplication()
        app.launchArguments = ["-nosplash"]
        app.launch()
        // Visit both first pages through regular volume selectors. Do not
        // inject a link or write any reading state into the data store.
        let astronomy = try button("zone-2", in: app, timeout: 40)
        astronomy.tap()
        let reached = XCTNSPredicateExpectation(predicate: NSPredicate(format: "value == '已到馆'"), object: astronomy)
        XCTAssertEqual(XCTWaiter.wait(for: [reached], timeout: 10), .completed)
        XCTAssertFalse(app.buttons["volume-0"].exists)
        let night = try button("volume-2", in: app)
        XCTAssertEqual(night.label, "夜行手记")
        capture("zone-astronomy")
        night.tap()
        try button("controls", in: app, timeout: 35).tap()
        try button("返回书架", in: app).tap()
        try button("volume-0", in: app, timeout: 25).tap()
        try button("controls", in: app, timeout: 35).tap()
        try button("page-note", in: app).tap()
        let editor = app.textViews["note-text"]
        XCTAssertTrue(editor.waitForExistence(timeout: 15))
        editor.tap()
        editor.typeText("A beacon across two books.")
        try button("note-priority", in: app).tap()
        try button("note-save", in: app).tap()
        try button("返回书架", in: app).tap()
        let atlas = try button("library-atlas", in: app, timeout: 25)
        capture("atlas-shelf")
        atlas.tap()
        XCTAssertTrue(app.staticTexts["跨书"].waitForExistence(timeout: 15))
        let first = try button("topic-0", in: app)
        XCTAssertTrue(first.label.contains("灯塔") && first.label.contains("重点"))
        capture("atlas-collection")
        try button("atlas-next", in: app).tap()
        XCTAssertTrue(app.staticTexts["《夜行手记》 · 第 1 页"].waitForExistence(timeout: 8))
        try button("source-1", in: app).tap()
        _ = try button("controls", in: app, timeout: 35)
        XCTAssertTrue(app.staticTexts["《夜行手记》·苏蔓青"].exists)
        capture("atlas-linked-book")
    }

    func testFinishAnnotateAndReturnToEvidence() throws {
        let app = XCUIApplication()
        // Only the first eleven page visits are seeded. The last turn, map,
        // writing and return to text run through normal gestures and buttons.
        app.launchArguments = ["-nosplash", "-reader", "-penultimate"]
        app.launch()

        XCTAssertTrue(app.staticTexts["page-11"].waitForExistence(timeout: 20))
        XCTAssertFalse(app.buttons["atlas-end"].exists)
        let start = app.coordinate(withNormalizedOffset: CGVector(dx: 0.90, dy: 0.71))
        let end = app.coordinate(withNormalizedOffset: CGVector(dx: 0.09, dy: 0.71))
        start.press(forDuration: 0.2, thenDragTo: end)
        try button("atlas-end", in: app).tap()
        try button("topic-1", in: app).tap()
        let action = app.buttons.matching(NSPredicate(format: "identifier BEGINSWITH 'write-'")).firstMatch
        XCTAssertTrue(action.waitForExistence(timeout: 10))
        capture("atlas-before")
        let page = String(action.identifier.dropFirst("write-".count))
        action.tap()
        let editor = app.textViews["note-text"]
        XCTAssertTrue(editor.waitForExistence(timeout: 12))
        editor.tap()
        let thought = "A light can be a reply."
        editor.typeText(thought)
        try button("note-priority", in: app).tap()
        try button("note-save", in: app).tap()
        try button("atlas-要点", in: app).tap()
        XCTAssertTrue(app.staticTexts["原文摘选  ·  按主题关联度挑选，依页序排列"].waitForExistence(timeout: 10))
        capture("atlas-excerpts")
        try button("atlas-星图", in: app).tap()
        let pin = try button("topic-0", in: app)
        XCTAssertTrue(pin.label.contains("栈桥") && pin.label.contains("重点"))
        let other = try button("topic-1", in: app)
        XCTAssertFalse(other.label.contains("重点"))
        XCTAssertTrue(app.staticTexts["重点笔记"].waitForExistence(timeout: 10))
        capture("atlas-priority")
        try button("atlas-我的笔记", in: app).tap()
        XCTAssertTrue(app.staticTexts[thought].waitForExistence(timeout: 10))
        capture("atlas-notes")
        try button("source-\(page)", in: app).tap()
        XCTAssertTrue(app.buttons["controls"].waitForExistence(timeout: 12))
        XCTAssertTrue(app.staticTexts["page-\(page)"].waitForExistence(timeout: 10))
        XCTAssertFalse(app.buttons["目录"].exists)
        capture("atlas-source")
    }
}
