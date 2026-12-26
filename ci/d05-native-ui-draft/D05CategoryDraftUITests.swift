import XCTest

/// Actual single-scene user controls on the historical disposable twin fixture.
/// No direct catalog/defaults writes and no synthetic stale-edit race.
@MainActor
final class D05CategoryDraftUITests: XCTestCase {
    private let app = XCUIApplication()
    private let title24 = "D05ABCDEFGHIJKLMNOPQRSTU"
    private let title25 = "D05ABCDEFGHIJKLMNOPQRSTUV"
    private let cancelled = "D05CancelledEdit"
    private let nameA = "星港深空观测与航行档案甲"
    private let nameB = "星港深空观测与航行档案乙"
    private var save: XCUIElement { app.buttons["category-save"] }
    private var name: XCUIElement { app.textFields["category-name"] }
    private var addCategory: XCUIElement { app.buttons["add-category"] }

    private func tap(_ item: XCUIElement) throws {
        let ready = item.waitForExistence(timeout: 20) && item.wait(for: \.isHittable, toEqual: true, timeout: 12)
        _ = try XCTUnwrap(ready ? item : nil, "Not hittable: \(item.identifier)")
        item.tap()
    }
    private func locate(_ item: XCUIElement, down: Bool) throws {
        for _ in 0..<8 {
            if item.exists && item.isHittable { return }
            if down { app.swipeUp() } else { app.swipeDown() }
        }
        _ = try XCTUnwrap(item.exists && item.isHittable ? item : nil, "Group control not reachable: \(item.identifier)")
    }
    private func atTop(_ first: XCUIElement) throws {
        try locate(first, down: false)
    }
    private func expect(_ item: XCUIElement, predicate: NSPredicate, timeout: TimeInterval = 15) {
        XCTAssertTrue(item.waitForExistence(timeout: timeout))
        XCTAssertEqual(XCTWaiter.wait(for: [XCTNSPredicateExpectation(predicate: predicate, object: item)], timeout: timeout), .completed)
    }
    private func enabled(_ expected: Bool) {
        XCTAssertTrue(save.waitForExistence(timeout: 15))
        XCTAssertTrue(save.wait(for: \.isEnabled, toEqual: expected, timeout: 12))
    }
    private func mark(_ stage: String) {
        print("D05_UI_STAGE \(stage) \(Date().timeIntervalSince1970)")
        let shot = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        shot.name = "D05-" + stage
        shot.lifetime = .keepAlways
        add(shot)
    }
    private func namedRows(_ title: String) -> XCUIElementQuery {
        app.buttons.matching(NSPredicate(format: "identifier BEGINSWITH %@ AND label CONTAINS %@", "edit-", title))
    }
    private func replaceName(_ value: String) throws {
        try locate(name, down: false)
        if app.buttons["category-clear"].exists { try tap(app.buttons["category-clear"]) }
        try tap(name)
        name.typeText(value)
        expect(name, predicate: NSPredicate(format: "value == %@", value))
        // Existing GroupForm onSubmit only dismisses name focus; it never saves.
        name.typeText("\n")
        XCTAssertTrue(save.waitForExistence(timeout: 12))
    }
    private func cancelForm() throws {
        try tap(app.buttons["取消"])
        XCTAssertTrue(save.waitForNonExistence(timeout: 15))
        XCTAssertTrue(app.buttons["collection-back"].waitForExistence(timeout: 15))
    }
    private func createForm() throws {
        try locate(addCategory, down: true)
        try tap(addCategory)
        XCTAssertTrue(name.waitForExistence(timeout: 15))
    }
    private func wordsField() throws -> XCUIElement {
        // SwiftUI's vertical TextField can be exposed as a text view. Require
        // one actual text-entry element with the exact identifier, never a
        // generic descendant, coordinate, or alternate route.
        let f = app.textFields.matching(identifier: "category-words")
        let v = app.textViews.matching(identifier: "category-words")
        for _ in 0..<6 {
            if f.count + v.count == 1 { break }
            app.swipeUp()
        }
        XCTAssertEqual(f.count + v.count, 1)
        return try XCTUnwrap(f.count == 1 ? f.firstMatch : v.count == 1 ? v.firstMatch : nil)
    }
    private func twinRows() {
        expect(app.staticTexts["owned-count"], predicate: NSPredicate(format: "label CONTAINS %@", "藏书 2 册"))
        for (title, suffix) in [("Orbit1", nameA + "，2-A01"), ("Orbit2", nameB + "，2-B01")] {
            expect(app.buttons["owned-" + title], predicate: NSPredicate(format: "label ENDSWITH %@", suffix))
        }
        expect(app.buttons["collection-trash"], predicate: NSPredicate(format: "label == %@", "回收站 0 册"))
    }
    private func originalRows(_ a: XCUIElement, _ b: XCUIElement) {
        expect(a, predicate: NSPredicate(format: "label CONTAINS %@", nameA))
        expect(b, predicate: NSPredicate(format: "label CONTAINS %@", nameB))
    }

    func testPhoneCategoryDraftValidationAndConfirmation() throws {
        continueAfterFailure = false
        XCUIDevice.shared.orientation = .portrait
        app.launchArguments = ["-shelfAudit", "-hingeFeedback", "-fiveRackTest", "-twinProof"]
        app.launch()
        let gate = app.buttons["enter-library"]
        XCTAssertTrue(gate.waitForExistence(timeout: 60))
        try tap(gate)
        XCTAssertTrue(gate.waitForNonExistence(timeout: 100))
        try tap(app.buttons["personal-shelf"])
        twinRows()
        try tap(app.buttons["collection-groups"])
        let a = app.buttons["edit-orbit-d05"]
        let b = app.buttons["edit-orbit-d14"]
        originalRows(a,b)
        mark("initial-two-books")

        // Empty and whitespace remain disabled; overlength is an actual visible
        // error. A valid boundary draft still must not save on Return or Cancel.
        try createForm()
        enabled(false)
        try replaceName(" ")
        enabled(false)
        try replaceName(title25)
        enabled(false)
        try locate(app.staticTexts["最多 24 个字符"], down: true)
        mark("invalid-long")
        try replaceName(title24)
        enabled(true)
        mark("boundary-ready-not-saved")
        try cancelForm()
        try atTop(app.buttons["category-sort"])
        XCTAssertEqual(namedRows(title24).count, 0)
        originalRows(a,b)
        mark("create-cancelled")

        // Real separate create, explicit save, exact UUID exposed by its row.
        try createForm()
        try replaceName(title24)
        let words = try wordsField()
        try locate(words, down: true)
        try tap(words)
        words.typeText("Orbit, ORBIT; Draft")
        expect(words, predicate: NSPredicate(format: "value == %@", "Orbit, ORBIT; Draft"))
        enabled(true)
        try tap(save)
        XCTAssertTrue(save.waitForNonExistence(timeout: 15))
        // Newly inserted group is at the front; old first row is an anchor.
        try atTop(app.buttons["category-sort"])
        let matches = namedRows(title24)
        try locate(matches.firstMatch, down: true)
        XCTAssertTrue(matches.firstMatch.waitForExistence(timeout: 15))
        XCTAssertEqual(matches.count, 1)
        let row = matches.firstMatch
        let identifier = row.identifier
        XCTAssertTrue(identifier.hasPrefix("edit-"))
        let uuid = String(identifier.dropFirst(5))
        XCTAssertNotNil(UUID(uuidString: uuid))
        XCTAssertNotEqual(identifier, a.identifier)
        XCTAssertNotEqual(identifier, b.identifier)
        expect(row, predicate: NSPredicate(format: "label CONTAINS %@", "orbit · draft"))
        let saved = app.buttons[identifier]
        mark("explicit-create")
        try tap(saved)
        expect(name, predicate: NSPredicate(format: "value == %@", title24))
        let savedWords = try wordsField()
        try locate(savedWords, down: true)
        expect(savedWords, predicate: NSPredicate(format: "value == %@", "orbit，draft"))
        try cancelForm()

        // A distinct existing group cannot take the new name even in lower
        // case. A subsequent valid edit remains a draft until explicit save.
        try locate(a, down: false)
        try tap(a)
        try replaceName(title24.lowercased())
        enabled(false)
        try locate(app.staticTexts["这个名称已被使用"], down: true)
        mark("duplicate-case")
        try replaceName(cancelled)
        enabled(true)
        try cancelForm()
        try atTop(saved)
        originalRows(a,b)
        XCTAssertEqual(namedRows(cancelled).count, 0)
        try locate(a, down: true)
        try tap(a)
        expect(name, predicate: NSPredicate(format: "value == %@", nameA))
        try cancelForm()
        mark("valid-edit-cancelled")

        // Re-enter the management route in the same real process, not fake
        // fixture re-launch. Both original books/addresses are unchanged.
        try tap(app.buttons["collection-back"])
        twinRows()
        try tap(app.buttons["collection-groups"])
        try atTop(saved)
        expect(saved, predicate: NSPredicate(format: "label CONTAINS %@ AND label CONTAINS %@", title24, "orbit · draft"))
        XCTAssertEqual(namedRows(title24).count, 1)
        originalRows(a,b)
        mark("saved-id-and-assignments-reopened")
    }
}
