import XCTest

@MainActor
final class AtlasTests: XCTestCase {
    func testFinishAnnotateAndReturnToEvidence() throws {
        let app = XCUIApplication()
        // Only the first eleven page visits are seeded. The last turn, map,
        // writing and return to text run through normal gestures and buttons.
        app.launchArguments = ["-nosplash", "-reader", "-penultimate"]
        app.launch()

        func button(_ name: String) throws -> XCUIElement {
            let value = app.buttons[name]
            let ready = value.waitForExistence(timeout: 15) &&
                value.wait(for: \.isHittable, toEqual: true, timeout: 8)
            return try XCTUnwrap(ready ? value : nil, "Missing \(name)")
        }

        func capture(_ name: String) {
            let shot = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
            shot.name = name
            shot.lifetime = .keepAlways
            add(shot)
        }

        XCTAssertTrue(app.staticTexts["page-11"].waitForExistence(timeout: 20))
        XCTAssertFalse(app.buttons["atlas-end"].exists)
        let start = app.coordinate(withNormalizedOffset: CGVector(dx: 0.90, dy: 0.71))
        let end = app.coordinate(withNormalizedOffset: CGVector(dx: 0.09, dy: 0.71))
        start.press(forDuration: 0.2, thenDragTo: end)
        try button("atlas-end").tap()
        try button("topic-1").tap()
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
        try button("note-priority").tap()
        try button("note-save").tap()
        try button("atlas-要点").tap()
        XCTAssertTrue(app.staticTexts["原文摘选  ·  按主题关联度挑选，依页序排列"].waitForExistence(timeout: 10))
        capture("atlas-excerpts")
        try button("atlas-星图").tap()
        XCTAssertTrue(app.staticTexts["重点笔记"].waitForExistence(timeout: 10))
        capture("atlas-priority")
        try button("atlas-我的笔记").tap()
        XCTAssertTrue(app.staticTexts[thought].waitForExistence(timeout: 10))
        capture("atlas-notes")
        try button("source-\(page)").tap()
        XCTAssertTrue(app.buttons["controls"].waitForExistence(timeout: 12))
        XCTAssertTrue(app.staticTexts["page-\(page)"].waitForExistence(timeout: 10))
        XCTAssertFalse(app.buttons["目录"].exists)
        capture("atlas-source")
    }
}
