import XCTest

// Inert test helper: caller owns the exact formal seed/selection path and recording.
// Does not select a paragraph by constructing its AX label or silently fall back.
@MainActor
enum E02LiteralInteraction {
    private enum Gate: Error { case missingOrAmbiguous, unavailable, unequal }

    static func unique(_ query: XCUIElementQuery, id: String) throws -> XCUIElement {
        let matched = query.matching(identifier: id)
        let visible = XCTNSPredicateExpectation(predicate: NSPredicate { _, _ in matched.count == 1 },
                                                 object: nil)
        guard XCTWaiter.wait(for: [visible], timeout: 8) == .completed, matched.count == 1 else {
            XCTFail("E02 required unique AX target: " + id)
            throw Gate.missingOrAmbiguous
        }
        return matched.element(boundBy: 0)
    }

    static func requireLiteral(_ element: XCUIElement, expected: String, stage: String) throws {
        guard !expected.isEmpty, element.label.utf8.elementsEqual(expected.utf8) else {
            XCTFail("E02 AX original is not UTF-8 exact: " + stage)
            throw Gate.unequal
        }
        // Static text need not be hittable. AX text does not prove glyphs were fully rendered.
    }

    static func requireAction(_ element: XCUIElement, stage: String) throws {
        guard element.exists, element.isEnabled, element.isHittable else {
            XCTFail("E02 unavailable action: " + stage)
            throw Gate.unavailable
        }
    }

    static func typeDraft(in sheet: XCUIElement, draft: String) throws {
        let editor = try unique(sheet.textViews, id: "note-text")
        try requireAction(editor, stage: "note-editor")
        editor.tap()
        editor.typeText(draft)
        guard let value = editor.value as? String, value.utf8.elementsEqual(draft.utf8) else {
            XCTFail("E02 editor did not accept exact draft")
            throw Gate.unequal
        }
    }

    static func save(in sheet: XCUIElement) throws {
        let action = try unique(sheet.buttons, id: "note-save")
        try requireAction(action, stage: "note-save")
        action.tap()
    }

    static func returnFromAtlas(in atlas: XCUIElement, original: String, sourceID: String) throws {
        let quote = try unique(atlas.staticTexts, id: "atlas-topic-quote")
        try requireLiteral(quote, expected: original, stage: "atlas-quote")
        let source = try unique(atlas.buttons, id: sourceID)
        try requireAction(source, stage: "atlas-source")
        source.tap() // caller must assert exact book/page and visible destination passage.
    }
}
