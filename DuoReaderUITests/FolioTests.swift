import XCTest

/// The native sensor test uses the real active display. Scaled viewport tests
/// are labelled separately even on systems that cannot actuate XCUIHinge.
@MainActor
final class FolioTests: XCTestCase {
    private func reader(_ flags: [String]) -> XCUIApplication {
        let app = XCUIApplication()
        app.launchArguments = ["-nosplash", "-reader", "-hingeFeedback"] + flags
        app.launch()
        return app
    }

    private func tap(_ id: String, in app: XCUIApplication) throws {
        let target = app.buttons[id]
        guard target.waitForExistence(timeout: 12) else {
            XCTFail("Control unavailable: \(id)")
            throw NSError(domain: "Missing control \(id)", code: 1)
        }
        target.tap()
    }

    private func capture(_ name: String, in app: XCUIApplication, expecting fields: [String]) throws {
        let dot = app.buttons["controls"]
        XCTAssertTrue(dot.waitForExistence(timeout: 30))
        let limit = Date().addingTimeInterval(10)
        var line = ""
        repeat {
            line = dot.value as? String ?? ""
            let values = Set(line.split(separator: " ").map(String.init))
            if fields.allSatisfy({ values.contains($0) }) { break }
            Thread.sleep(forTimeInterval: 0.2)
        } while Date() < limit
        Thread.sleep(forTimeInterval: 0.55)
        line = dot.value as? String ?? ""
        if ["notes", "citation", "atlas"].contains(name) {
            let page = app.staticTexts[name == "notes" ? "page-2" : "page-1"]
            let tool = app.buttons[name == "atlas" ? "topic-0" : "paired-note"]
            XCTAssertTrue(page.exists && tool.exists, name)
            let bounds = app.frame
            print("B12 \(name) paper=\(page.frame) tool=\(tool.frame) host=\(bounds)")
            XCTAssertFalse(page.frame.isEmpty || tool.frame.isEmpty)
            XCTAssertTrue(bounds.insetBy(dx: -1, dy: -1).contains(page.frame))
            XCTAssertTrue(bounds.insetBy(dx: -1, dy: -1).contains(tool.frame))
            XCTAssertLessThanOrEqual(page.frame.maxX, bounds.midX + 1)
            XCTAssertGreaterThanOrEqual(tool.frame.minX, bounds.midX - 1)
            XCTAssertTrue(tool.isHittable, name)
        }
        let shot = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        shot.name = "folio-\(name)"
        let info = XCTAttachment(string: line)
        info.name = "feedback-\(name)"
        for item in [shot, info] {
            item.lifetime = .keepAlways
            add(item)
        }
        print("FOLIO \(name) \(line)")
        XCTAssertFalse(line.isEmpty)
        let values = Set(line.split(separator: " ").map(String.init))
        for field in fields { XCTAssertTrue(values.contains(field), "\(name) \(field) missing from \(line)") }
        XCTAssertFalse(app.buttons["目录"].exists)
    }

    func testActiveDisplayCallback() throws {
        let app = reader([])
        try capture("native", in: app, expecting: ["mode=book", "anchor=1"])
        let value = app.buttons["controls"].value as? String ?? ""
        XCTAssertFalse(value.contains("source=fixture"))
        if value.contains("status=closed") {
            XCTAssertTrue(value.contains("axis=none"))
            XCTAssertFalse(app.staticTexts["page-2"].exists)
        }
    }

    func testFoldingPreservesRightPage() throws {
        let app = reader(["-folioLab"])
        for (key, status, axis, pages) in [
            ("01-open","open","vertical","1,2"),
            ("02-half","partial","vertical","1,2"),
            ("03-flat","open","vertical","1,2"),
            ("04-table","partial","horizontal","1,2"),
            ("05-cover","closed","none","2"),
            ("06-reopen","open","vertical","1,2")
        ] {
            if key != "01-open" { try tap("next-pose", in: app) }
            try capture(key, in: app, expecting: ["source=fixture", "status=\(status)", "axis=\(axis)",
                                                   "mode=book", "anchor=2", "pages=\(pages)"])
            let first = app.staticTexts["page-1"]
            let second = app.staticTexts["page-2"]
            XCTAssertTrue(second.exists)
            XCTAssertEqual(first.exists, axis != "none")
            if first.exists && second.exists {
                if axis == "vertical" { XCTAssertLessThan(first.frame.maxX, second.frame.minX) }
                if axis == "horizontal" { XCTAssertLessThan(first.frame.maxY, second.frame.minY) }
            }
            XCTAssertFalse(app.buttons["atlas-close"].exists)
        }
    }

    func testOptionalStudyAndCitation() throws {
        let app = reader(["-folioLab", "-studySample"])
        try tap("controls", in: app)
        try tap("compare-notes", in: app)
        try capture("notes", in: app, expecting: ["source=fixture","mode=notes","anchor=2","pages=2"])
        XCTAssertTrue(app.buttons["paired-note"].exists)
        XCTAssertFalse(app.staticTexts["page-1"].exists)
        try tap("source-1", in: app)
        try capture("citation", in: app, expecting: ["mode=notes","anchor=1","pages=1"])
        try tap("atlas-close", in: app)
        try capture("resume", in: app, expecting: ["mode=book","anchor=1","pages=1,2"])
        try tap("controls", in: app)
        try tap("compare-atlas", in: app)
        try capture("atlas", in: app, expecting: ["mode=atlas","anchor=1","pages=1"])
        XCTAssertTrue(app.buttons["topic-0"].exists)
        try tap("atlas-close", in: app)
        try capture("restored", in: app, expecting: ["mode=book","anchor=1","pages=1,2"])
        XCTAssertFalse(app.buttons["atlas-close"].exists)
    }
}
