        mark("docx-all-11")
        // Genuine reader has visited source; do not infer position from short-page layout.
        tap(reader.buttons["owned-tools"], "docx-tools")
        tap(reader.buttons["owned-close"], "docx-close")
        ready(reader.buttons["personal-shelf"], "docx-return-shelf", timeout: 60)
        tap(reader.buttons["personal-shelf"], "provenance-shelf")
        ready(owned, "provenance-owned")
        try signal("baseline")
        tap(reader.buttons["passage-search"], "provenance-search")
        let query = reader.textFields["passage-query"]
        ready(query, "provenance-query")
        query.tap()
        query.typeText("D09")
        let search = reader.keyboards.buttons["Search"]
        if search.exists && search.isHittable { search.tap() }
        else { query.typeText("\n") }
        let hit = reader.descendants(matching: .any).matching(identifier: "passage-hit-9").firstMatch
        let original = reader.staticTexts["passage-original-9"]
        func back() {
            let button = reader.navigationBars.buttons.firstMatch
            tap(button, "provenance-back")
            ready(query, "provenance-search-return")
        }
        func context() {
            tap(hit, "provenance-hit")
            ready(original, "provenance-original", timeout: 45)
            XCTAssertEqual(original.label, expected[9])
            ready(reader.buttons["passage-read"], "provenance-reader-option")
            mark("provenance-original")
        }
        context()
        back()
        try signal("positive")
        ready(hit, "provenance-cached-hit", timeout: 45)
        try signal("tamper")
        // A result already on screen must not reopen from modified bytes.
        tap(hit, "provenance-stale-hit")
        let unavailable = reader.staticTexts["原文暂不可用"]
        XCTAssertTrue(unavailable.waitForExistence(timeout: 45))
        XCTAssertFalse(original.exists)
        XCTAssertFalse(reader.buttons["passage-read"].exists)
        back()
        // Change request and return to D09 so reconciliation cannot use stale results.
        query.tap()
        query.typeText("X")
        let warning = reader.staticTexts["passage-warning"]
        XCTAssertTrue(warning.waitForExistence(timeout: 45))
        query.typeText(XCUIKeyboardKey.delete.rawValue)
        if search.exists && search.isHittable { search.tap() }
        else { query.typeText("\n") }
        ready(warning, "provenance-unavailable", timeout: 60)
        XCTAssertTrue(warning.label.contains("1"))
        XCTAssertFalse(hit.exists)
        mark("provenance-unavailable")
        try signal("rejected")
        try signal("restore")
        tap(reader.buttons["passage-retry"], "provenance-retry")
        ready(hit, "provenance-recovered-hit", timeout: 60)
        XCTAssertFalse(warning.exists)
        mark("provenance-recovered-hit")
        context()
        back()
        try signal("restored")
    }
}
