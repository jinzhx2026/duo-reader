import XCTest

/// Successor comparison entry UX; existing scaled viewport fixture, not a physical hinge test.
@MainActor
final class A08DirectEntryUITests: XCTestCase {
    private let quote = "雾港的最后一班渡船刚走，栈桥上只剩下替人看行李的老陈。"
    private let note = "A08 actual comparison entry"
    private func fail(_ reason: String) -> NSError { NSError(domain: "A08: " + reason, code: 1) }
    private func ready(_ element: XCUIElement, _ reason: String) throws {
        guard element.waitForExistence(timeout: 30) else { throw fail(reason + " missing") }
        let deadline = Date().addingTimeInterval(12)
        while !element.isHittable && Date() < deadline { RunLoop.current.run(until: Date().addingTimeInterval(0.15)) }
        guard element.isHittable else { throw fail(reason + " not hittable") }
    }
    private func unique(_ query: XCUIElementQuery, _ reason: String) throws -> XCUIElement {
        let element = query.firstMatch; try ready(element, reason)
        guard query.count == 1 else { throw fail(reason + " ambiguous") }; return element
    }
    private func tap(_ app: XCUIApplication, _ id: String) throws {
        try unique(app.buttons.matching(identifier: id), id).tap()
    }
    private func mode(_ app: XCUIApplication, _ name: String, _ pages: String) throws {
        let dot = app.buttons["controls"], deadline = Date().addingTimeInterval(30)
        repeat {
            if dot.exists && dot.isHittable, let value = dot.value as? String {
                let fields = Set(value.split(separator: " ").map(String.init))
                if fields.isSuperset(of: ["source=fixture", "mode=\(name)", "anchor=2", "pages=\(pages)"]) { return }
            }
            RunLoop.current.run(until: Date().addingTimeInterval(0.2))
        } while Date() < deadline
        throw fail("comparison mode/anchor mismatch: \(name)")
    }
    private func editor(_ app: XCUIApplication, expected: String) throws -> XCUIElement {
        let input = try unique(app.textViews.matching(identifier: "note-text"), "current-anchor note editor")
        let heading = app.staticTexts.matching(NSPredicate(format: "label CONTAINS %@ AND label CONTAINS %@", "雾港来信", "第 2 页"))
        _ = try unique(heading, "actual note page two")
        _ = try unique(app.staticTexts.matching(NSPredicate(format: "label == %@", quote)), "actual original page-two quote")
        XCTAssertEqual(input.value as? String ?? "", expected)
        XCTAssertFalse(app.buttons["controls"].isHittable, "underlying reader must be shielded")
        return input
    }
    private func cancel(_ app: XCUIApplication) throws {
        try unique(app.buttons.matching(NSPredicate(format: "label == %@", "取消")), "actual editor cancel").tap()
        XCTAssertTrue(app.textViews["note-text"].waitForNonExistence(timeout: 15))
    }
    private func panel(_ app: XCUIApplication, tab: String, mode name: String) throws {
        try mode(app, name, "2")
        let selected = try unique(app.buttons.matching(identifier: "atlas-" + tab), "actual selected Atlas tab")
        XCTAssertTrue(selected.isSelected)
        XCTAssertFalse(app.textViews["note-text"].exists)
        let opposite = app.buttons["atlas-" + (tab == "星图" ? "我的笔记" : "星图")]
        XCTAssertTrue(opposite.exists && !opposite.isSelected)
    }
    private func savedCard(_ app: XCUIApplication) throws {
        let query = app.staticTexts.matching(NSPredicate(format: "label == %@", note))
        for _ in 0..<4 {
            if query.firstMatch.exists && query.firstMatch.isHittable { break }
            let panels = app.scrollViews.allElementsBoundByIndex.filter { $0.exists && $0.isHittable }
            guard panels.count == 1 else { throw fail("notes scroll panel not unique") }
            panels[0].swipeUp()
        }
        _ = try unique(query, "actual saved note card")
    }
    func testDirectNoteEditorAndAtlasInitialFocusReturn() throws {
        continueAfterFailure = false
        let app = XCUIApplication()
        app.launchArguments = ["-nosplash", "-reader", "-hingeFeedback", "-folioLab", "-studySample", "-stillLab", "-edition=reader.sample.mist"]
        app.launch()
        try mode(app, "book", "1,2")
        try tap(app, "controls"); try tap(app, "compare-notes")
        // A single dedicated entry action must now show the existing editor.
        let discarded = try editor(app, expected: "")
        print("A08 DIRECT_NOTE_EDITOR anchor=2")
        discarded.tap(); discarded.typeText("A08 discarded draft")
        XCTAssertEqual(discarded.value as? String, "A08 discarded draft")
        try cancel(app)
        try panel(app, tab: "我的笔记", mode: "notes")
        try ready(app.buttons["paired-note"], "existing note editor action")
        print("A08 CANCEL_RETURNED_NOTES anchor=2")
        try tap(app, "atlas-close"); try mode(app, "book", "1,2")
        try tap(app, "controls"); try tap(app, "compare-notes")
        let input = try editor(app, expected: "")
        input.tap(); input.typeText(note)
        XCTAssertEqual(input.value as? String, note)
        try tap(app, "note-save")
        XCTAssertTrue(input.waitForNonExistence(timeout: 15))
        try panel(app, tab: "我的笔记", mode: "notes")
        try savedCard(app)
        print("A08 SAVE_RETURNED_NOTES anchor=2")
        try tap(app, "atlas-close"); try mode(app, "book", "1,2")
        try tap(app, "controls"); try tap(app, "compare-atlas")
        try panel(app, tab: "星图", mode: "atlas")
        try ready(app.buttons["topic-0"], "actual relationship graph")
        XCTAssertFalse(app.buttons["paired-note"].exists)
        print("A08 DIRECT_ATLAS_SKY anchor=2")
        // Internal tab navigation must not automatically open an editor.
        try tap(app, "atlas-我的笔记"); try panel(app, tab: "我的笔记", mode: "notes")
        try tap(app, "paired-note"); _ = try editor(app, expected: note)
        try cancel(app); try panel(app, tab: "我的笔记", mode: "notes")
        try tap(app, "atlas-星图"); try panel(app, tab: "星图", mode: "atlas")
        try ready(app.buttons["topic-0"], "relationship graph after internal tab return")
        try tap(app, "atlas-close"); try mode(app, "book", "1,2")
        XCTAssertTrue(app.staticTexts["page-1"].exists && app.staticTexts["page-2"].exists)
        print("A08 RETURNED_BOOK anchor=2")
        app.terminate()
    }
}
