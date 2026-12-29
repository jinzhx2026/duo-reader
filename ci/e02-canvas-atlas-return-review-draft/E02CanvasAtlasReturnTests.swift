import Foundation
import XCTest

/// Genuine double tap of painted curated source, not direct callback injection.
final class E02CanvasAtlasReturnTests: XCTestCase {
    private let quote = "雾从港口漫进来的时候，灯塔的光一圈一圈扫过水面。林晚舟站在栈桥尽头，手里捏着一封迟到了三年的信。"
    // A real typed personal note with enough lines to exercise the existing
    // notes ScrollView; the bundled original quote is unchanged.
    private let message = (1...28).map { "E02 source return note \($0)" }.joined(separator: "\n")
    private let flags = ["-reader", "-nosplash", "-hingeFeedback", "-flowTest", "-edition=reader.sample.mist", "-e02CanvasProbe"]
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
        // Snapshot actual accessibility geometry once; no coordinate remap or
        // tolerance change. Only numeric/boolean diagnostics enter private log.
        let canvasFrame = canvas.frame
        let appFrame = app.frame
        func finiteFrame(_ frame: CGRect) -> Bool {
            [frame.minX, frame.minY, frame.width, frame.height].allSatisfy { $0.isFinite } &&
                !frame.isNull && !frame.isInfinite && frame.width > 0 && frame.height > 0
        }
        func geometryFailure(_ reason: String) -> NSError {
            func numeric(_ key: String) -> String {
                guard let value = fields[key], value.isFinite else { return "missing" }
                return String(value)
            }
            func finiteNumber(_ value: CGFloat) -> String {
                value.isFinite ? String(Double(value)) : "nonfinite"
            }
            func frameNumbers(_ frame: CGRect) -> String {
                [frame.minX, frame.minY, frame.width, frame.height].map(finiteNumber).joined(separator: ",")
            }
            let point = [fields["x"].map { CGFloat($0) + canvasFrame.minX },
                         fields["y"].map { CGFloat($0) + canvasFrame.minY }]
                .map { $0.map(finiteNumber) ?? "missing" }.joined(separator: ",")
            print("E02_CANVAS_GEOMETRY_REJECT reason=\(reason) offset=\(numeric("offset")) x=\(numeric("x")) y=\(numeric("y")) w=\(numeric("w")) h=\(numeric("h")) canvas=\(frameNumbers(canvasFrame)) app=\(frameNumbers(appFrame)) point=\(point)")
            return failure("actual Canvas frame differs from painted CTFrame: " + reason)
        }
        guard Set(fields.keys) == ["offset","x","y","w","h"], fields["offset"] == 12,
              let x = fields["x"], let y = fields["y"], let w = fields["w"], let h = fields["h"] else {
            throw geometryFailure("probe-schema-or-offset")
        }
        guard x > 2, y > 2, x < w-2, y < h-2 else {
            throw geometryFailure("painted-point-not-interior")
        }
        guard finiteFrame(canvasFrame), finiteFrame(appFrame) else {
            throw geometryFailure("nonfinite-or-empty-ax-frame")
        }
        let widthMatches = abs(Double(canvasFrame.width)-w) <= 1
        let heightMatches = abs(Double(canvasFrame.height)-h) <= 1
        guard widthMatches && heightMatches else {
            throw geometryFailure(widthMatches ? "height" : (heightMatches ? "width" : "width-and-height"))
        }
        guard appFrame.contains(CGPoint(x: canvasFrame.minX+CGFloat(x), y: canvasFrame.minY+CGFloat(y))) else {
            throw geometryFailure("point-outside-app")
        }
        // Refuse a changed association before the actual normal tap.
        guard canvas.frame == canvasFrame, app.frame == appFrame,
              (canvas.value as? String) == value, canvas.isHittable else {
            throw geometryFailure("ax-snapshot-changed")
        }
        canvas.coordinate(withNormalizedOffset: CGVector(dx: CGFloat(x/w), dy: CGFloat(y/h))).doubleTap()
        let heading = app.staticTexts.matching(NSPredicate(format: "label CONTAINS %@ AND label CONTAINS %@", "雾港来信", "第 1 页"))
        _ = try unique(heading, "actual original page heading")
        // The original quote is passive text, not a tap target. This is
        // preliminary AX/layout evidence, never proof of optical readability.
        let quotes = app.staticTexts.matching(NSPredicate(format: "label == %@", quote))
        let originalQuote = quotes.firstMatch
        guard originalQuote.waitForExistence(timeout: 40) else {
            throw failure("actual exact paragraph missing")
        }
        func finitePositive(_ f: CGRect) -> Bool {
            [f.minX, f.minY, f.maxX, f.maxY, f.width, f.height].allSatisfy { $0.isFinite }
                && !f.isNull && !f.isInfinite && f.width > 0 && f.height > 0
        }
        func preliminaryQuoteLayout() -> Bool {
            let scrolls = app.scrollViews
            guard quotes.count == 1, originalQuote.exists, originalQuote.label == quote,
                  scrolls.count == 1, scrolls.firstMatch.exists else { return false }
            let q = originalQuote.frame
            let viewport = scrolls.firstMatch.frame
            let bounds = app.frame
            return finitePositive(q) && finitePositive(viewport) && finitePositive(bounds)
                && bounds.contains(q) && viewport.contains(q)
        }
        let quoteDeadline = Date().addingTimeInterval(12)
        var layoutReady = preliminaryQuoteLayout()
        while !layoutReady && Date() < quoteDeadline {
            RunLoop.current.run(until: Date().addingTimeInterval(0.15))
            layoutReady = preliminaryQuoteLayout()
        }
        guard layoutReady else { throw failure("actual exact paragraph layout unavailable") }
        print("E02_NOTE_QUOTE_LAYOUT_OK preliminaryAXOnly=true exact=1 contained=1")
        try ready(app.textViews["note-text"], "actual editor")
        XCTAssertFalse(canvas.isHittable, "underlying reader must be shielded by actual editor")
    }
    private func finite(_ frame: CGRect) -> Bool {
        [frame.minX, frame.minY, frame.maxX, frame.maxY, frame.width, frame.height].allSatisfy { $0.isFinite }
            && !frame.isNull && !frame.isInfinite && frame.width > 0 && frame.height > 0
    }

    private func actualAction(_ query: XCUIElementQuery, in app: XCUIApplication, _ reason: String) throws -> XCUIElement {
        let item = try unique(query, reason)
        guard item.isEnabled, finite(item.frame), finite(app.frame), app.frame.contains(item.frame) else {
            throw failure(reason + " disabled or outside actual viewport")
        }
        return item
    }

    private func passive(_ query: XCUIElementQuery, label: String, in app: XCUIApplication, _ reason: String) throws -> XCUIElement {
        let item = query.firstMatch
        guard item.waitForExistence(timeout: 30), query.count == 1,
              Data(item.label.utf8) == Data(label.utf8), finite(item.frame),
              finite(app.frame), app.frame.contains(item.frame) else {
            throw failure(reason + " missing or wrong exact AX identity")
        }
        return item
    }

    private func fixedPage(_ app: XCUIApplication, page: Int, ink: String) throws {
        let other = page == 1 ? 2 : 1
        guard app.staticTexts["page-\(other)"].waitForNonExistence(timeout: 20),
              !app.buttons["flow-restore"].exists && !app.staticTexts["flow-position"].exists else {
            throw failure("not the actual single original page")
        }
        _ = try passive(app.staticTexts.matching(identifier: "page-\(page)"),
                        label: "\(page) / 12", in: app, "actual fixed anchor")
        _ = try passive(app.staticTexts.matching(NSPredicate(format: "label == %@", "《雾港来信》·林晚舟")),
                        label: "《雾港来信》·林晚舟", in: app, "actual bundled edition")
        _ = try passive(app.staticTexts.matching(identifier: "ink-\(page - 1)-0"),
                        label: ink, in: app, "actual exact printed original")
    }

    private func readerTool(_ app: XCUIApplication, label: String) throws -> XCUIElement {
        let query = app.buttons.matching(NSPredicate(format: "label == %@", label))
        if !query.firstMatch.exists || !query.firstMatch.isHittable {
            try actualAction(app.buttons.matching(identifier: "controls"), in: app, "actual reading controls").tap()
        }
        return try actualAction(query, in: app, "actual reading tool " + label)
    }

    private func actualCanvasNoteAtlasReturn(_ app: XCUIApplication) throws {
        // The preceding existing actual Canvas save/cold/reopen already bound
        // book=reader.sample.mist and offset12 before changing presentation.
        try collapse(app)
        try actualAction(app.buttons.matching(identifier: "flow-restore"), in: app, "real continuous controls").tap()
        try actualAction(app.buttons.matching(identifier: "flow-original"), in: app, "ordinary original edition").tap()
        try fixedPage(app, page: 1, ink: quote)
        // Prove nontrivial return from page two via normal contents, not a drag
        // coordinate, state setter, direct callback or app relaunch.
        try readerTool(app, label: "目录").tap()
        try actualAction(app.buttons.matching(identifier: "jump-2"), in: app, "actual contents page two").tap()
        try fixedPage(app, page: 2, ink: "雾港的最后一班渡船刚走，栈桥上只剩下替人看行李的老陈。")
        print("E02_CANVAS_ATLAS_START_PAGE2")
        try readerTool(app, label: "星图").tap()
        try actualAction(app.buttons.matching(identifier: "atlas-我的笔记"), in: app, "actual Atlas notes tab").tap()
        _ = try passive(app.staticTexts.matching(NSPredicate(format: "label == %@", "共 1 条  ·  重点置顶")),
                        label: "共 1 条  ·  重点置顶", in: app, "sole actual note count")

        let notes = app.scrollViews.allElementsBoundByIndex.filter {
            $0.exists && $0.isHittable && finite($0.frame) && app.frame.contains($0.frame)
        }
        guard notes.count == 1 else { throw failure("actual Atlas notes ScrollView is not unique") }
        let scroll = notes[0]
        let personals = app.staticTexts.matching(NSPredicate(format: "label == %@", message))
        guard personals.firstMatch.waitForExistence(timeout: 20), personals.count == 1,
              Data(personals.firstMatch.label.utf8) == Data(message.utf8) else {
            throw failure("actual Canvas-created personal note not unique")
        }
        let titles = app.staticTexts.matching(NSPredicate(format: "label == %@", "《雾港来信》 · 第 1 页"))
        let quotes = app.staticTexts.matching(NSPredicate(format: "label == %@", quote))
        let sources = app.buttons.matching(identifier: "source-1")
        func contained(_ query: XCUIElementQuery, exact: String) -> Bool {
            let item = query.firstMatch
            return query.count == 1 && item.exists && Data(item.label.utf8) == Data(exact.utf8)
                && finite(item.frame) && finite(scroll.frame) && finite(app.frame)
                && scroll.frame.contains(item.frame) && app.frame.contains(item.frame)
        }
        func sourceReady() -> Bool {
            contained(sources, exact: "回到第 1 页") && sources.firstMatch.isHittable && sources.firstMatch.isEnabled
        }
        // A real scroll to original tail is a separate requirement. If the
        // actual card already fits, do not count that as a scroll test.
        let initialSource = sources.firstMatch
        guard initialSource.waitForExistence(timeout: 20), sources.count == 1,
              Data(initialSource.label.utf8) == Data("回到第 1 页".utf8),
              finite(initialSource.frame), finite(scroll.frame),
              initialSource.frame.maxY > scroll.frame.maxY, !sourceReady() else {
            throw failure("actual original tail not positively below viewport; scroll unproven")
        }
        let initialTailY = initialSource.frame.minY
        var titleVisible = contained(titles, exact: "《雾港来信》 · 第 1 页")
        var quoteVisible = false
        var didScroll = false
        for _ in 0..<8 {
            guard scroll.exists && scroll.isHittable && finite(scroll.frame) && app.frame.contains(scroll.frame) else {
                throw failure("actual notes scroll lost")
            }
            scroll.swipeUp()
            didScroll = true
            let deadline = Date().addingTimeInterval(2)
            repeat {
                titleVisible = titleVisible || contained(titles, exact: "《雾港来信》 · 第 1 页")
                quoteVisible = contained(quotes, exact: quote)
                if titleVisible && quoteVisible && sourceReady() { break }
                RunLoop.current.run(until: Date().addingTimeInterval(0.15))
            } while Date() < deadline
            if titleVisible && quoteVisible && sourceReady() { break }
        }
        guard didScroll, titleVisible, quoteVisible, sourceReady(),
              sources.count == 1, quotes.count == 1,
              sources.firstMatch.frame.minY < initialTailY,
              Data(quotes.firstMatch.label.utf8) == Data(quote.utf8) else {
            throw failure("actual note original title/quote/tail/action unavailable")
        }
        print("E02_CANVAS_ATLAS_ORIGINAL_AX_ONLY exact=1 scroll=1 tailAction=1 optical=pending")
        try actualAction(sources, in: app, "actual original return").tap()
        guard app.buttons["atlas-close"].waitForNonExistence(timeout: 20) else {
            throw failure("actual Atlas did not dismiss")
        }
        try fixedPage(app, page: 1, ink: quote)
        // The saved note can mask citation styling. This proves the actual
        // source card's exact quote and printed page return, not the unseen
        // internal ReadingDestination.quote or optical glyph readability.
        print("E02_CANVAS_ATLAS_RETURN from=2 to=1 exactPrinted=1 citationRange=pending optical=pending")
    }

    func testActualCanvasNoteAtlasReturn() throws {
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
        try actualCanvasNoteAtlasReturn(app)
        app.terminate(); XCTAssertEqual(app.state, .notRunning)
    }
}
