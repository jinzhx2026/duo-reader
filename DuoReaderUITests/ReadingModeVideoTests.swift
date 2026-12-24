import UIKit
import XCTest

@MainActor
final class ReadingModeVideoTests: XCTestCase {
    func testOpenCompareAndResume() throws {
        let app = XCUIApplication()
        app.launchArguments = ["-nosplash", "-reader", "-openingLab", "-folioLab", "-hingeFeedback", "-studySample"]
        app.launch()
        let dot = app.buttons["controls"]
        let first = app.staticTexts["page-1"]
        let second = app.staticTexts["page-2"]
        guard dot.waitForExistence(timeout: 35) else { XCTFail("No reader after opening"); return }

        func verify(_ mode: String, _ pages: String) {
            let state = dot.value as? String ?? ""
            print("FOLIO VIDEO \(state)")
            let fields = Set(state.split(separator: " ").map(String.init))
            for token in ["source=fixture", "anchor=2", "pages=" + pages, "mode=" + mode] {
                XCTAssertTrue(fields.contains(token), state)
            }
            XCTAssertTrue(second.exists)
            XCTAssertEqual(first.exists, mode == "book")
            if mode == "book" {
                XCTAssertLessThan(first.frame.maxX, second.frame.minX)
                XCTAssertFalse(second.frame.intersects(dot.frame), "Right folio under control")
            } else if mode == "atlas" {
                XCTAssertGreaterThan(second.frame.midX, app.frame.midX)
                XCTAssertLessThan(app.buttons["atlas-close"].frame.maxX, app.frame.midX)
            } else {
                XCTAssertLessThan(second.frame.midX, app.frame.midX)
                XCTAssertGreaterThan(app.buttons["atlas-close"].frame.midX, app.frame.midX)
            }
            RunLoop.current.run(until: Date().addingTimeInterval(0.8))
        }
        verify("book", "1,2")
        for mode in ["notes", "atlas"] {
            dot.tap()
            if mode == "notes" {
                checkTools(app, names: ["返回书架", "listen-now", "page-note", "目录", "reading-appearance", "compare-notes", "compare-atlas", "controls"], side: false)
            }
            app.buttons["compare-" + mode].tap()
            let close = app.buttons["atlas-close"]
            guard close.waitForExistence(timeout: 8) else { XCTFail("Missing partner pane"); return }
            verify(mode, "2")
            if mode == "notes" {
                let compose = app.buttons["paired-note"]
                XCTAssertTrue(compose.waitForExistence(timeout: 8))
                compose.tap()
                let editor = app.textViews["note-text"]
                XCTAssertTrue(editor.waitForExistence(timeout: 10))
                XCTAssertGreaterThan(editor.frame.midX, app.frame.midX)
                app.buttons["取消"].tap()
                XCTAssertTrue(editor.waitForNonExistence(timeout: 10))
            } else {
                XCTAssertFalse(app.buttons["paired-note"].exists)
                RunLoop.current.run(until: Date().addingTimeInterval(4))
            }
            close.tap()
            XCTAssertTrue(first.waitForExistence(timeout: 8))
            verify("book", "1,2")
        }
        dot.tap()
        app.buttons["reading-appearance"].tap()
        let tone = app.buttons["desk-stock-薄荷"]
        XCTAssertTrue(tone.waitForExistence(timeout: 8))
        tone.tap()
        XCTAssertTrue(tone.isSelected)
        XCTAssertFalse(app.buttons["desk-书馆"].exists || app.buttons["desk-听读"].exists)
        app.buttons["appearance-done"].tap()
        XCTAssertTrue(tone.waitForNonExistence(timeout: 8))
        app.buttons["compare-atlas"].tap()
        XCTAssertTrue(app.buttons["atlas-close"].waitForExistence(timeout: 10))
        verify("atlas", "2")
        RunLoop.current.run(until: Date().addingTimeInterval(4))
        app.buttons["atlas-close"].tap()
        XCTAssertTrue(first.waitForExistence(timeout: 8))
        verify("book", "1,2")
    }
    func testSwitchDuringComparisonAndScrub() {
        continueAfterFailure = false
        let app = XCUIApplication()
        app.launchArguments = ["-nosplash", "-reader", "-folioLab", "-switchLab", "-hingeFeedback", "-studySample"]
        app.launch()
        let dot = app.buttons["controls"]
        let next = app.buttons["next-pose"]
        let partner = app.buttons["atlas-close"]
        let slider = app.sliders["阅读进度"]
        XCTAssertTrue(dot.waitForExistence(timeout: 45))

        func verify(_ posture: String, _ axis: String, _ mode: String, _ anchor: Int, _ pages: String) {
            let expected = ["source=fixture", "status=" + posture, "axis=" + axis,
                            "mode=" + mode, "anchor=\(anchor)", "pages=" + pages]
            let limit = Date().addingTimeInterval(10)
            var state = ""
            repeat {
                RunLoop.current.run(until: Date().addingTimeInterval(0.25))
                state = dot.value as? String ?? ""
                let fields = Set(state.components(separatedBy: " "))
                if fields.isSuperset(of: expected) { break }
            } while Date() < limit
            print("SWITCH VIDEO \(state)")
            XCTAssertTrue(Set(state.components(separatedBy: " ")).isSuperset(of: expected), state)
            XCTAssertTrue(app.staticTexts["page-\(anchor)"].exists)
            if mode != "book" { XCTAssertTrue(partner.waitForExistence(timeout: 8)) }
            XCTAssertEqual(partner.exists, mode != "book")
            if mode != "book" {
                let page = app.staticTexts["page-\(anchor)"].frame
                if axis == "horizontal" { XCTAssertLessThan(page.maxY, partner.frame.minY) }
                else if mode == "atlas" { XCTAssertLessThan(partner.frame.maxX, page.minX) }
                else { XCTAssertLessThan(page.maxX, partner.frame.minX) }
            }
            RunLoop.current.run(until: Date().addingTimeInterval(0.45))
        }
        func scrub() {
            dot.tap()
            app.buttons["目录"].tap()
            XCTAssertTrue(slider.waitForExistence(timeout: 8))
            slider.adjust(toNormalizedSliderPosition: 1)
            XCTAssertTrue(app.staticTexts["第 12 / 12 页"].waitForExistence(timeout: 8))
        }
        for mode in ["atlas", "notes"] {
            verify("open", "vertical", "book", 2, "1,2")
            dot.tap()
            app.buttons["compare-" + mode].tap()
            verify("open", "vertical", mode, 2, "2")
            next.tap()
            verify("partial", "vertical", mode, 2, "2")
            next.tap()
            verify("open", "vertical", mode, 2, "2")
            next.tap()
            verify("partial", "horizontal", mode, 2, "2")
            next.tap()
            verify("closed", "none", "book", 2, "2")
            next.tap()
        }
        verify("open", "vertical", "book", 2, "1,2")
        for closed in [true, false] {
            scrub()
            app.buttons["switch-sheet"].tap()
            XCTAssertTrue(slider.waitForNonExistence(timeout: 10))
            if closed { verify("closed", "none", "book", 2, "2") }
            else { verify("open", "vertical", "book", 2, "1,2") }
        }
        scrub()
        app.buttons["完成"].tap()
        XCTAssertTrue(slider.waitForNonExistence(timeout: 10))
        verify("open", "vertical", "book", 12, "11,12")
        // Compare the almost-full folded stack with the early atlas entry.
        if !app.buttons["compare-atlas"].exists { dot.tap() }
        app.buttons["compare-atlas"].tap()
        verify("open", "vertical", "atlas", 12, "12")
        RunLoop.current.run(until: Date().addingTimeInterval(2))
        partner.tap()
        verify("open", "vertical", "book", 12, "11,12")
        RunLoop.current.run(until: Date().addingTimeInterval(1.6))
        next.tap()
        verify("partial", "vertical", "book", 12, "11,12")
        next.tap()
        verify("open", "vertical", "book", 12, "11,12")
        next.tap()
        verify("partial", "horizontal", "book", 12, "11,12")
        next.tap()
        verify("closed", "none", "book", 12, "12")
        RunLoop.current.run(until: Date().addingTimeInterval(1.6))
        next.tap()
        verify("open", "vertical", "book", 12, "11,12")
    }

    func testReflow() {
        continueAfterFailure = false
        verifyShelfContinuity()
        let app = XCUIApplication()
        app.launchArguments = ["-reflowLab"]
        app.launch()
        let status = app.staticTexts["reflow-status"]
        func check(_ size: Int) -> [Int] {
            XCTAssertTrue(status.waitForExistence(timeout: 40))
            RunLoop.current.run(until: Date().addingTimeInterval(0.85))
            let label = status.label
            print("REFLOW VIDEO " + label)
            let fields = label.split(whereSeparator: { !$0.isNumber }).compactMap { Int($0) }
            XCTAssertEqual(fields.count, 4)
            XCTAssertEqual(fields[0], size)
            XCTAssertGreaterThan(fields[1], 1)
            XCTAssertLessThan(fields[1], fields[2])
            XCTAssertGreaterThan(fields[3], 2000)
            return fields
        }
        let initial = check(20)
        app.buttons["保存原句"].tap()
        XCTAssertTrue(status.label.contains("已存"))
        app.buttons["字号"].tap()
        let large = check(24)
        XCTAssertGreaterThan(large[2], initial[2])
        app.buttons["双页"].tap()
        let pair = check(24)
        app.buttons["字号"].tap()
        let small = check(16)
        XCTAssertLessThan(small[2], pair[2])
        app.buttons["单页"].tap()
        let single = check(16)
        app.terminate()
        app.launch()
        XCTAssertEqual(check(20), initial)
        XCTAssertTrue(status.label.contains("已存"))
        for result in [large, pair, small, single] { XCTAssertEqual(result[3], initial[3]) }
        app.terminate()
        verifyContinuousEdition()
        verifyPhoneControls()
    }

    private func checkTools(_ app: XCUIApplication, names: [String], side: Bool) {
        RunLoop.current.run(until: Date().addingTimeInterval(0.45))
        var previous: CGRect?
        let paper = !side && names.contains("flow-original")
        var occupied: [CGRect] = []
        for name in names {
            let item = app.buttons[name]
            XCTAssertTrue(item.exists || item.waitForExistence(timeout: 12), name)
            let rect = item.frame
            print("TOOLS \(name) \(rect)")
            XCTAssertTrue(!rect.isEmpty && app.frame.contains(rect), name)
            if !app.launchArguments.contains("-folioLab") {
                XCTAssertGreaterThanOrEqual(rect.width, 43.9, name)
                XCTAssertGreaterThanOrEqual(rect.height, 43.9, name)
            }
            if paper {
                XCTAssertGreaterThan(rect.minY, app.frame.minY + app.frame.height * 0.55, name)
                XCTAssertFalse(occupied.contains { $0.intersects(rect.insetBy(dx: 0.5, dy: 0.5)) }, name)
                occupied.append(rect)
            }
            if side { XCTAssertGreaterThan(rect.midX, app.frame.midX) }
            if let prior = previous {
                if side {
                    XCTAssertEqual(prior.midX, rect.midX, accuracy: 3)
                    XCTAssertLessThanOrEqual(prior.maxY, rect.minY + 1)
                } else if paper && rect.minY >= prior.maxY {
                    XCTAssertEqual(rect.midY - prior.midY, 50, accuracy: 2, name)
                    XCTAssertLessThan(rect.midX, prior.midX, name)
                } else {
                    XCTAssertEqual(prior.midY, rect.midY, accuracy: 3)
                    XCTAssertLessThanOrEqual(prior.maxX, rect.minX + 1)
                }
            }
            previous = rect
        }
    }

    func testCollectionMotion() {
        continueAfterFailure = false
        let app = XCUIApplication()
        app.launchArguments = ["-nosplash", "-shelfAudit", "-collection.region", "中国大陆",
                               "-collection.language", "中文"]
        func tap(_ id: String) {
            let b = app.buttons[id]
            XCTAssertTrue(b.waitForExistence(timeout: 65), id)
            b.tap()
        }
        func reveal(_ tag: String) {
            tap("personal-close")
            XCTAssertTrue(app.buttons["personal-close"].waitForNonExistence(timeout: 15))
            print("HALL REVEAL", tag)
            RunLoop.current.run(until: Date().addingTimeInterval(4.5))
        }
        func back() { tap("collection-back") }
        app.launch()
        tap("personal-shelf")
        tap("collection-web")
        let classic = app.buttons["classic-陋室铭"]
        XCTAssertTrue(classic.waitForExistence(timeout: 18))
        if !classic.isHittable { app.swipeUp() }
        classic.tap()
        XCTAssertTrue(app.staticTexts["source-message"].waitForExistence(timeout: 20))
        back()
        XCTAssertTrue(app.buttons["owned-陋室铭"].waitForExistence(timeout: 15))
        reveal("add")
        tap("personal-shelf")
        tap("move-陋室铭")
        let destination = app.buttons.matching(NSPredicate(format: "label == %@ AND identifier != %@", "天文", "zone-2")).firstMatch
        XCTAssertTrue(destination.waitForExistence(timeout: 15))
        destination.tap()
        let moved = XCTNSPredicateExpectation(predicate: NSPredicate(format: "label CONTAINS %@", "天文"),
                                              object: app.buttons["owned-陋室铭"])
        XCTAssertEqual(XCTWaiter.wait(for: [moved], timeout: 20), .completed)
        reveal("move")
        tap("personal-shelf")
        tap("collection-groups")
        tap("edit-astronomy")
        let field = app.textFields["category-name"]
        XCTAssertTrue(field.waitForExistence(timeout: 12))
        tap("preset-深空观测")
        tap("category-save")
        XCTAssertTrue(app.buttons["category-save"].waitForNonExistence(timeout: 10))
        back()
        reveal("rename")
        if app.buttons["library-categories"].exists { tap("library-categories") }
        XCTAssertTrue(app.buttons["zone-2"].label.contains("深空观测"))
        tap("personal-shelf")
        tap("move-陋室铭")
        tap("技术")
        let row = app.buttons["owned-陋室铭"]
        let address = XCTNSPredicateExpectation(predicate: NSPredicate(format: "label CONTAINS %@", "2-A01"), object: row)
        XCTAssertEqual(XCTWaiter.wait(for: [address], timeout: 25), .completed)
        reveal("upstairs")
        tap("hall-levels")
        let technology = app.buttons["level-rack-4"]
        XCTAssertTrue(technology.waitForExistence(timeout: 20))
        XCTAssertTrue(technology.label.contains("技术") && technology.label.contains("1 册"))
        if !technology.isHittable { app.swipeUp() }
        technology.tap()
        XCTAssertTrue(app.buttons["levels-close"].waitForNonExistence(timeout: 15))
        RunLoop.current.run(until: Date().addingTimeInterval(2))
        tap("hall-levels")
        tap("下楼")
        let downstairs = XCTNSPredicateExpectation(predicate: NSPredicate(format: "label == %@", "文学"),
                                                   object: app.buttons["zone-0"])
        XCTAssertEqual(XCTWaiter.wait(for: [downstairs], timeout: 25), .completed)
        tap("personal-shelf")
        tap("move-陋室铭")
        tap("定位书架 · 2-A01")
        XCTAssertTrue(app.buttons["personal-close"].waitForNonExistence(timeout: 15))
        let upstairs = XCTNSPredicateExpectation(predicate: NSPredicate(format: "label == %@", "技术"),
                                                 object: app.buttons["zone-0"])
        XCTAssertEqual(XCTWaiter.wait(for: [upstairs], timeout: 25), .completed)
        RunLoop.current.run(until: Date().addingTimeInterval(5))
        tap("hall-levels")
        tap("下楼")
        XCTAssertTrue(app.buttons["levels-close"].waitForNonExistence(timeout: 15))
        tap("hall-levels")
        let filter = app.textFields["levels-filter"]
        XCTAssertTrue(filter.waitForExistence(timeout: 15))
        filter.tap()
        filter.typeText("2-a01")
        let hit = app.buttons["level-book-2-A01"]
        XCTAssertTrue(hit.waitForExistence(timeout: 20))
        XCTAssertTrue(hit.label.contains("陋室铭") && hit.label.contains("2-A01"))
        hit.tap()
        XCTAssertTrue(app.buttons["levels-close"].waitForNonExistence(timeout: 15))
        let located = XCTNSPredicateExpectation(predicate: NSPredicate(format: "label == %@", "技术"),
                                                object: app.buttons["zone-0"])
        XCTAssertEqual(XCTWaiter.wait(for: [located], timeout: 25), .completed)
        tap("hall-levels")
        tap("下楼")
        XCTAssertTrue(app.buttons["levels-close"].waitForNonExistence(timeout: 15))
        let input = app.textFields["book-query"]
        XCTAssertTrue(input.waitForExistence(timeout: 15))
        input.tap()
        var typed = ""
        for letter in "2-A01" {
            input.typeText(String(letter))
            typed.append(letter)
            let value = XCTNSPredicateExpectation(predicate: NSPredicate(format: "value == %@", typed), object: input)
            XCTAssertEqual(XCTWaiter.wait(for: [value], timeout: 12), .completed)
        }
        tap("定位")
        let found = XCTNSPredicateExpectation(predicate: NSPredicate(format: "label == %@", "技术"),
                                              object: app.buttons["zone-0"])
        XCTAssertEqual(XCTWaiter.wait(for: [found], timeout: 25), .completed)
        RunLoop.current.run(until: Date().addingTimeInterval(5))
        tap("personal-shelf")
        tap("move-陋室铭")
        tap("移除藏书")
        let confirm = app.buttons["移除"].firstMatch
        XCTAssertTrue(confirm.waitForExistence(timeout: 10))
        confirm.tap()
        XCTAssertTrue(app.buttons["owned-陋室铭"].waitForNonExistence(timeout: 12))
        reveal("remove")
        tap("personal-shelf")
        let count = app.staticTexts["owned-count"]
        XCTAssertTrue(count.waitForExistence(timeout: 15))
        XCTAssertTrue(count.label.contains("藏书 0 册") && count.label.contains("样书 4 册"))
        tap("personal-close")
        RunLoop.current.run(until: Date().addingTimeInterval(2))
        app.terminate()
    }

    func testUnifiedCollection() {
        continueAfterFailure = false
        let app = XCUIApplication()
        app.launchArguments = ["-nosplash", "-shelfAudit", "-collectionFixture"]
        func tap(_ id: String) {
            let button = app.buttons[id]
            XCTAssertTrue(button.waitForExistence(timeout: 45), id)
            button.tap()
        }
        func count(_ n: Int) {
            let label = app.staticTexts["owned-count"]
            let predicate = NSPredicate(format: "label CONTAINS %@", "藏书 \(n) 册")
            let ready = XCTNSPredicateExpectation(predicate: predicate, object: label)
            XCTAssertEqual(XCTWaiter.wait(for: [ready], timeout: 30), .completed)
        }
        func back() {
            tap("collection-back")
        }
        app.launch()
        tap("personal-shelf")
        count(0)
        tap("collection-web")
        app.segmentedControls.buttons["中国大陆"].tap()
        XCTAssertFalse(app.buttons["Eloquent JavaScript"].exists)
        app.segmentedControls.buttons["国际"].tap()
        app.segmentedControls.buttons["中国大陆"].tap()
        back()
        tap("import-fixture")
        count(2)
        func inspect(_ name: String, kind: String) {
            let button = app.buttons["jacket-" + name]
            XCTAssertTrue(button.waitForExistence(timeout: 25))
            if !button.isHittable { app.swipeUp() }
            button.tap()
            XCTAssertTrue(app.staticTexts[kind].waitForExistence(timeout: 20))
            RunLoop.current.run(until: Date().addingTimeInterval(1.5))
            let center = app.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.52))
            center.press(forDuration: 0.1, thenDragTo: center.withOffset(CGVector(dx: 105, dy: 0)))
            RunLoop.current.run(until: Date().addingTimeInterval(1))
            tap("jacket-close")
            XCTAssertTrue(app.buttons["jacket-close"].waitForNonExistence(timeout: 12))
        }
        inspect("远方的钟声", kind: "jacket-embedded")
        inspect("ImportProof", kind: "jacket-generated")
        func removeBoth() {
            tap("batch-start")
            tap("batch-all")
            tap("batch-trash")
            tap("移除")
            count(0)
        }
        removeBoth()
        tap("undo-removal")
        count(2)
        tap("personal-close")
        RunLoop.current.run(until: Date().addingTimeInterval(5))
        tap("personal-shelf")
        removeBoth()
        tap("personal-close")
        RunLoop.current.run(until: Date().addingTimeInterval(5))
        tap("personal-shelf")
        tap("collection-trash")
        tap("restore-all")
        XCTAssertTrue(app.buttons["restore-all"].waitForNonExistence(timeout: 12))
        back()
        count(2)
        tap("personal-close")
        RunLoop.current.run(until: Date().addingTimeInterval(5))
        tap("personal-shelf")
        tap("batch-start")
        let choice = app.buttons.matching(NSPredicate(format: "identifier BEGINSWITH 'batch-item-'")).firstMatch
        XCTAssertTrue(choice.waitForExistence(timeout: 20))
        choice.tap()
        XCTAssertTrue(app.staticTexts["batch-count"].label.contains("1"))
        tap("batch-cancel")
        tap("batch-start")
        XCTAssertFalse(app.buttons["batch-move"].isEnabled)
        tap("batch-all")
        XCTAssertTrue(app.staticTexts["batch-count"].label.contains("2"))
        tap("batch-move")
        let destination = app.buttons.matching(NSPredicate(format: "identifier == %@ OR label == %@", "batch-to-astronomy", "天文")).firstMatch
        XCTAssertTrue(destination.waitForExistence(timeout: 20))
        destination.tap()
        tap("personal-close")
        RunLoop.current.run(until: Date().addingTimeInterval(5))
        tap("personal-shelf")
        tap("collection-groups")
        tap("category-sort")
        tap("down-literature")
        tap("category-sort")
        tap("edit-literature")
        let name = app.textFields["category-name"]
        XCTAssertTrue(name.waitForExistence(timeout: 12))
        tap("category-clear")
        XCTAssertFalse(app.buttons["category-save"].isEnabled)
        name.tap()
        var typed = ""
        for letter in "Orbit 27" {
            name.typeText(String(letter))
            typed.append(letter)
            let value = XCTNSPredicateExpectation(predicate: NSPredicate(format: "value == %@", typed), object: name)
            XCTAssertEqual(XCTWaiter.wait(for: [value], timeout: 12), .completed)
        }
        XCTAssertEqual(name.value as? String, "Orbit 27")
        XCTAssertTrue(app.buttons["category-save"].isEnabled)
        tap("category-save")
        XCTAssertTrue(app.buttons["category-save"].waitForNonExistence(timeout: 10))
        back()
        tap("personal-close")
        XCTAssertTrue(app.buttons["zone-0"].waitForExistence(timeout: 45) && app.buttons["zone-0"].label.contains("Orbit 27"))
        tap("personal-shelf")
        count(2)
        let first = app.buttons.matching(NSPredicate(format: "identifier BEGINSWITH 'owned-'")).firstMatch
        XCTAssertTrue(first.waitForExistence(timeout: 20))
        if !first.isHittable { app.swipeUp() }
        first.tap()
        XCTAssertTrue(app.buttons["owned-tools"].waitForExistence(timeout: 45))
        XCTAssertFalse(app.buttons["listen-now"].exists)
        tap("owned-tools")
        XCTAssertTrue(app.buttons["listen-now"].waitForExistence(timeout: 10))
        let exit = app.buttons["owned-close"]
        XCTAssertTrue(exit.waitForExistence(timeout: 12))
        XCTAssertFalse(exit.frame.intersects(app.buttons["listen-now"].frame))
        let ink = app.staticTexts["owned-ink-0"]
        XCTAssertTrue(ink.waitForExistence(timeout: 30))
        tap("收起")
        ink.doubleTap()
        XCTAssertTrue(app.textViews["note-text"].waitForExistence(timeout: 30))
        tap("取消")
        XCTAssertTrue(app.textViews["note-text"].waitForNonExistence(timeout: 12))
        tap("owned-tools")
        tap("owned-close")
        XCTAssertTrue(app.buttons["personal-shelf"].waitForExistence(timeout: 45))
        app.terminate()
        // Keep the first process's motion trace. The second launch only verifies persistence.
        app.launchArguments.removeAll { $0 == "-shelfAudit" }
        app.launch()
        tap("personal-shelf")
        count(2)
        tap("collection-groups")
        XCTAssertTrue(app.buttons["edit-literature"].waitForExistence(timeout: 15))
        XCTAssertTrue(app.buttons["edit-literature"].label.contains("Orbit 27"))
        XCTAssertLessThan(app.buttons["edit-geography"].frame.minY, app.buttons["edit-literature"].frame.minY)
        XCTAssertTrue(app.buttons["edit-astronomy"].label.contains("2"))
        back()
        tap("personal-close")
        app.terminate()
    }

    // Run separately from the long recording. The simulator records actual
    // dispatch latency in threshold-shown -> threshold-tap, including XCTest idle waits.
    func testFlowListeningRoundTrip() { listeningRoundTrip(imported: false) }
    func testOwnedListeningRoundTrip() { listeningRoundTrip(imported: true) }

    private func listeningRoundTrip(imported: Bool) {
        continueAfterFailure = false
        let app = XCUIApplication()
        app.launchArguments = ["-shelfAudit", "-hingeFeedback"] + (imported ? ["-collectionFixture"] : [])
        XCUIDevice.shared.orientation = .portrait
        app.launch()
        func tap(_ id: String) {
            let control = app.buttons[id]
            XCTAssertTrue(control.waitForExistence(timeout: 60), id)
            if !control.wait(for: \.isHittable, toEqual: true, timeout: 15) {
                print("ROUNDTRIP blocked", id, control.frame, control.isEnabled, app.frame)
                let shot = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
                shot.lifetime = .keepAlways
                add(shot)
                XCTFail("Not hittable: " + id)
                return
            }
            control.tap()
        }
        func hold() {
            app.coordinate(withNormalizedOffset: CGVector(dx: 0.42, dy: 0.5)).press(forDuration: 0.7)
            XCTAssertTrue(app.buttons["listen-now"].waitForExistence(timeout: 15))
        }
        let margin = app.buttons[imported ? "owned-tools" : "flow-restore"]
        let close = imported ? "owned-close" : "flow-shelf"
        func paper() {
            XCTAssertTrue(margin.waitForExistence(timeout: 60))
            XCTAssertFalse(app.buttons["listen-now"].exists)
            XCTAssertFalse(app.buttons[close].exists)
            XCTAssertFalse(app.buttons["lamp-close"].exists)
            let capture = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
            capture.lifetime = .keepAlways
            add(capture)
        }
        func anchor(_ element: XCUIElement) -> [String] {
            let value = element.value as? String ?? ""
            let tokens = value.components(separatedBy: " ").filter {
                $0.hasPrefix("page=") || $0.hasPrefix("original=") || $0.hasPrefix("offset=")
            }
            XCTAssertEqual(tokens.count, 3, value)
            return tokens.sorted()
        }
        // The threshold fills the window. Avoid retaining a button snapshot
        // across scene setup, which invalidated the target during interruption checks.
        let threshold = app.buttons["enter-library"]
        XCTAssertTrue(threshold.waitForExistence(timeout: 60))
        XCTAssertEqual(app.state, .runningForeground)
        app.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.5)).tap()
        XCTAssertTrue(threshold.waitForNonExistence(timeout: 95))
        XCTAssertEqual(app.state, .runningForeground)
        let ink = app.staticTexts["owned-ink-0"]
        var firstText = ""
        var expected: [String] = []
        var original = 1
        func openOwned() {
            let count = app.staticTexts["owned-count"]
            let ready = XCTNSPredicateExpectation(predicate: NSPredicate(format: "label CONTAINS %@", "藏书 2 册"), object: count)
            XCTAssertEqual(XCTWaiter.wait(for: [ready], timeout: 40), .completed)
            print("ROUNDTRIP imported", count.label)
            let row = app.buttons["owned-远方的钟声"]
            for _ in 0..<4 {
                if row.waitForExistence(timeout: 2) && row.isHittable { break }
                print("ROUNDTRIP rows", app.buttons.matching(NSPredicate(format: "identifier BEGINSWITH 'owned-'")).allElementsBoundByIndex.map { $0.identifier })
                app.swipeUp()
            }
            XCTAssertTrue(row.waitForExistence(timeout: 5))
            tap("owned-远方的钟声")
            XCTAssertTrue(ink.waitForExistence(timeout: 60))
            XCTAssertTrue(ink.frame.intersects(app.frame))
        }
        if imported {
            tap("personal-shelf")
            tap("import-fixture")
            openOwned()
            firstText = ink.label
            XCTAssertFalse(firstText.isEmpty)
            paper()
            hold()
        } else {
            tap("volume-0")
            XCTAssertTrue(app.buttons["controls"].waitForExistence(timeout: 60))
            XCTAssertFalse(app.buttons["listen-now"].exists)
            hold()
            tap("目录")
            tap("flow-start")
            paper()
            hold()
            let position = app.staticTexts["flow-position"]
            XCTAssertTrue(position.waitForExistence(timeout: 15))
            let initial = anchor(position)
            tap("flow-next")
            let until = Date().addingTimeInterval(15)
            repeat {
                RunLoop.current.run(until: Date().addingTimeInterval(0.4))
                expected = anchor(position)
            } while expected == initial && Date() < until
            XCTAssertNotEqual(expected, initial)
            XCTAssertFalse(expected.contains("offset=0"))
            original = expected.compactMap { $0.hasPrefix("original=") ? Int($0.dropFirst(9)) : nil }.first ?? 0
            XCTAssertGreaterThan(original, 0)
        }
        print("ROUNDTRIP before", imported, original, expected)
        tap("listen-now")
        let lamp = app.staticTexts["lamp-position"]
        XCTAssertTrue(lamp.waitForExistence(timeout: 30))
        let spoken = lamp.value as? String ?? ""
        print("ROUNDTRIP lamp", spoken)
        XCTAssertTrue(spoken.hasPrefix("第 \(original) 页，"), spoken)
        tap("lamp-settings")
        tap("listen-return")
        XCTAssertTrue(app.buttons["lamp-close"].waitForNonExistence(timeout: 30))
        func verify(_ phase: String) {
            paper()
            if imported {
                XCTAssertTrue(ink.waitForExistence(timeout: 30))
                XCTAssertTrue(ink.frame.intersects(app.frame))
                XCTAssertEqual(ink.label, firstText)
            } else {
                XCTAssertEqual(anchor(margin), expected)
            }
            print("ROUNDTRIP", phase, imported, original, expected)
        }
        verify("returned")
        hold()
        tap(close)
        XCTAssertTrue(app.buttons["personal-shelf"].waitForExistence(timeout: 60))
        if imported {
            tap("personal-shelf")
            openOwned()
        } else {
            tap("volume-0")
        }
        verify("reopened")
    }

    func testTimedLibraryEntry() { timedLibraryEntry(early: false) }
    func testEarlyLibraryAction() { timedLibraryEntry(early: true) }

    private func timedLibraryEntry(early: Bool) {
        continueAfterFailure = false
        let app = XCUIApplication()
        app.launchArguments = ["-shelfAudit", "-hingeFeedback"]
        if early { app.launchArguments.append("-earlyEntryProbe") }
        XCUIDevice.shared.orientation = .portrait
        app.launch()
        let enter = app.buttons["enter-library"]
        if !early {
            XCTAssertTrue(enter.waitForExistence(timeout: 45))
            let observed = ProcessInfo.processInfo.systemUptime
            RunLoop.current.run(until: Date().addingTimeInterval(0.5))
            print("ENTRY requested after", ProcessInfo.processInfo.systemUptime - observed)
            enter.tap()
        }
        XCTAssertEqual(app.state, .runningForeground)
        XCTAssertTrue(enter.waitForNonExistence(timeout: 95))
        XCTAssertEqual(app.state, .runningForeground)
        let store = app.buttons["library-store"]
        XCTAssertTrue(store.waitForExistence(timeout: 30))
        let start = ProcessInfo.processInfo.systemUptime
        guard store.wait(for: \.isHittable, toEqual: true, timeout: 15) else {
            XCTContext.runActivity(named: "Store hit test timeout") { activity in
                let shot = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
                shot.lifetime = .keepAlways
                activity.add(shot)
            }
            XCTFail("Store still not hittable. Frame: \(store.frame), enabled: \(store.isEnabled)")
            return
        }
        print("ENTRY store hit test wait", ProcessInfo.processInfo.systemUptime - start)
        store.tap()
        XCTAssertTrue(app.buttons["collection-back"].waitForExistence(timeout: 30))
        print("ENTRY store confirmed", ProcessInfo.processInfo.systemUptime)
    }

    func testLibraryWithoutTap() {
        continueAfterFailure = false
        let app = XCUIApplication()
        app.launchArguments = ["-shelfAudit", "-hingeFeedback"]
        XCUIDevice.shared.orientation = .portrait
        app.launch()
        let enter = app.buttons["enter-library"]
        XCTAssertTrue(enter.waitForExistence(timeout: 45))
        RunLoop.current.run(until: Date().addingTimeInterval(20))
        let still = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        still.lifetime = .keepAlways
        add(still)
        XCTAssertTrue(enter.isHittable)
        XCTAssertFalse(app.buttons["library-store"].exists)
    }

    func testPhoneShelf() { exerciseLibrary(side: false) }
    func testDuoShelf() { exerciseLibrary(side: true) }

    private func exerciseLibrary(side: Bool) {
        continueAfterFailure = false
        let app = XCUIApplication()
        app.launchArguments = ["-shelfAudit", "-hingeFeedback"]
        let device = XCUIDevice.shared
        device.orientation = .portrait
        defer { device.orientation = .portrait }
        app.launch()
        let enter = app.buttons["enter-library"]
        XCTAssertTrue(enter.waitForExistence(timeout: 45))
        enter.tap()
        // Avoid querying the accessibility tree during the 3D scene handoff.
        RunLoop.current.run(until: Date().addingTimeInterval(12))
        XCTAssertTrue(enter.waitForNonExistence(timeout: 95))
        let zones = ["zone-0","zone-1","zone-2","zone-3","library-atlas"]
        let rail = ["library-categories", "library-store", "library-search", "library-settings", "library-atlas"]
        func validate() {
            // Collect every geometry violation in the same recording.
            continueAfterFailure = true
            defer { continueAfterFailure = false }
            let query = app.textFields["book-query"]
            XCTAssertTrue(query.waitForExistence(timeout: 40))
            let first = app.buttons["volume-0"]
            XCTAssertTrue(first.waitForExistence(timeout: 20))
            if side {
                print("NATIVE BAR", (rail + ["archive-rotation", "library-focus"]).map { app.buttons[$0].frame })
                checkTools(app, names: rail, side: true)
                if !app.buttons["zone-0"].exists { app.buttons["library-categories"].tap() }
                XCTAssertTrue(app.buttons["zone-0"].waitForExistence(timeout: 8))
                checkTools(app, names: Array(zones.prefix(4)), side: false)
                for id in ["library-focus", "archive-rotation"] {
                    checkTools(app, names: [id], side: true)
                }
            } else { checkTools(app, names: zones, side: false) }
            let window = app.frame
            let cards = first.frame
            let field = query.frame
            let row = app.buttons["zone-0"].frame
            let atlas = app.buttons["library-atlas"].frame
            print("LIBRARY window=\(window) query=\(field) first=\(cards) row=\(row) atlas=\(atlas)")
            XCTAssertTrue(window.contains(cards) && window.contains(field))
            XCTAssertFalse(field.intersects(row))
            if !side && window.width > window.height {
                XCTAssertLessThan(atlas.maxX, cards.minX)
            } else if !side {
                XCTAssertLessThan(atlas.maxY, cards.minY)
            }
            let focus = app.buttons["library-focus"].frame
            XCTAssertTrue(window.contains(focus) && !focus.intersects(field))
            XCTAssertFalse(focus.intersects(cards))
            if side {
                let ids = rail + ["archive-rotation", "library-focus"]
                let frames = ids.map { app.buttons[$0].frame }
                for (index, rect) in frames.enumerated() {
                    XCTAssertFalse(rect.intersects(field) || rect.intersects(cards))
                    for other in frames.prefix(index) { XCTAssertFalse(rect.insetBy(dx: 1, dy: 1).intersects(other)) }
                }
                print("GALLERY EDGE", frames)
            }
        }
        func touch(_ id: String) {
            let rect = app.buttons[id].frame
            let window = app.frame
            guard !rect.isEmpty, window.contains(rect) else { XCTFail(id); return }
            app.coordinate(withNormalizedOffset: .zero)
                .withOffset(CGVector(dx: rect.midX - window.minX, dy: rect.midY - window.minY)).tap()
        }
        func shelfTap(_ id: String) {
            let button = app.buttons[id]
            XCTAssertTrue(button.waitForExistence(timeout: 30), id)
            button.tap()
        }
        func shelfFilter(_ name: String) {
            let tab = app.segmentedControls.buttons[name]
            XCTAssertTrue(tab.waitForExistence(timeout: 12), name)
            tab.tap()
        }
        let mist = "reader.sample.mist"
        let firstBook = "personal-open-" + mist
        validate()
        shelfTap("library-store")
        XCTAssertTrue(app.buttons["collection-back"].waitForExistence(timeout: 20))
        shelfTap("collection-back")
        XCTAssertTrue(app.buttons["collection-back"].waitForNonExistence(timeout: 20))
        shelfTap("personal-shelf")
        shelfFilter("收藏")
        XCTAssertTrue(app.staticTexts["还没有收藏"].waitForExistence(timeout: 10))
        shelfFilter("全部")
        shelfTap("favorite-" + mist)
        shelfFilter("收藏")
        XCTAssertTrue(app.buttons[firstBook].waitForExistence(timeout: 10))
        XCTAssertFalse(app.buttons["personal-open-reader.sample.river"].exists)
        shelfFilter("最近打开")
        XCTAssertTrue(app.staticTexts["还没有打开过书"].waitForExistence(timeout: 10))
        shelfTap("personal-close")
        XCTAssertTrue(app.buttons["personal-close"].waitForNonExistence(timeout: 12))
        if !side {
            device.orientation = .landscapeLeft
            RunLoop.current.run(until: Date().addingTimeInterval(1.2))
            XCTAssertGreaterThan(app.frame.width, app.frame.height)
            validate()
            touch("zone-1")
            XCTAssertTrue(app.buttons["volume-0"].waitForNonExistence(timeout: 15))
            RunLoop.current.run(until: Date().addingTimeInterval(2))
            touch("zone-1")
            XCTAssertTrue(app.buttons["volume-0"].waitForExistence(timeout: 15))
            device.orientation = .portrait
            RunLoop.current.run(until: Date().addingTimeInterval(1.2))
        }
        touch("飞出")
        XCTAssertTrue(app.staticTexts["search-result"].waitForExistence(timeout: 12))
        touch("library-focus")
        XCTAssertTrue(app.buttons["library-restore"].waitForExistence(timeout: 12))
        XCTAssertTrue(app.textFields["book-query"].waitForNonExistence(timeout: 10))
        touch("library-restore")
        if side && !app.buttons["zone-0"].exists { touch("library-categories") }
        XCTAssertTrue(app.buttons["zone-0"].waitForExistence(timeout: 12))
        let volumes = app.buttons.matching(NSPredicate(format: "identifier BEGINSWITH 'volume-'"))
        for zone in zones.prefix(4) {
            touch(zone)
            RunLoop.current.run(until: Date().addingTimeInterval(2))
            XCTAssertEqual(volumes.count, 1, zone)
            print("FILTER", zone, volumes.firstMatch.label, volumes.firstMatch.frame)
            touch(zone)
            XCTAssertTrue(app.buttons["volume-0"].waitForExistence(timeout: 15))
            XCTAssertTrue(app.buttons["volume-1"].waitForExistence(timeout: 15))
        }
        touch("library-atlas")
        XCTAssertTrue(app.buttons["atlas-close"].waitForExistence(timeout: 20))
        if side {
            continueAfterFailure = true
            checkTools(app, names: ["atlas-星图","atlas-要点","atlas-我的笔记"], side: true)
            continueAfterFailure = false
            touch("atlas-要点")
            touch("atlas-我的笔记")
            touch("atlas-星图")
        }
        app.buttons["atlas-close"].tap()
        XCTAssertTrue(app.buttons["volume-0"].waitForExistence(timeout: 25))
        RunLoop.current.run(until: Date().addingTimeInterval(1))
        touch("volume-0")
        XCTAssertTrue(app.buttons["controls"].waitForExistence(timeout: 60))
        let dot = app.buttons["controls"]
        let state = dot.value as? String ?? ""
        print("LIBRARY READ " + state)
        func verifyFolio(_ index: Int) {
            let page = app.staticTexts["page-\(index)"]
            XCTAssertTrue(page.waitForExistence(timeout: 10))
            let bounds = page.frame
            print("FOLIO BOUNDS", index, bounds)
            XCTAssertGreaterThanOrEqual(bounds.minX, app.frame.minX + 8)
            XCTAssertLessThanOrEqual(bounds.maxX, app.frame.maxX - 8)
            XCTAssertFalse(bounds.intersects(dot.frame))
        }
        continueAfterFailure = true
        verifyFolio(1)
        continueAfterFailure = false
        XCTAssertTrue(state.contains("tools=horizontal"), state)
        if side {
            XCTAssertTrue(state.contains("source=api status=closed"), state)
            XCTAssertTrue(state.contains("bar=trailing"), state)
        }
        XCTAssertFalse(app.buttons["listen-now"].exists)
        app.coordinate(withNormalizedOffset: CGVector(dx: 0.42, dy: 0.5)).press(forDuration: 0.65)
        XCTAssertTrue(app.buttons["listen-now"].waitForExistence(timeout: 8))
        continueAfterFailure = true
        if side {
            checkTools(app, names: ["返回书架","listen-now","page-note","目录","reading-appearance","星图","controls"], side: false)
            touch("reading-appearance")
            XCTAssertTrue(app.buttons["appearance-done"].waitForExistence(timeout: 8))
            let font = app.buttons["desk-font"]
            XCTAssertTrue(font.waitForExistence(timeout: 10))
            let oldSize = font.value as? String
            font.tap()
            XCTAssertNotEqual(font.value as? String, oldSize)
            let stock = app.buttons["desk-stock-暖白"]
            stock.tap()
            XCTAssertTrue(stock.isSelected)
            let light = app.sliders["亮度"]
            XCTAssertTrue(light.waitForExistence(timeout: 10))
            let oldLight = light.value as? String
            light.adjust(toNormalizedSliderPosition: 0.5)
            XCTAssertNotEqual(light.value as? String, oldLight)
            app.buttons["appearance-done"].tap()
            XCTAssertTrue(app.buttons["appearance-done"].waitForNonExistence(timeout: 10))
        } else {
            checkTools(app, names: ["目录","reading-appearance","星图"], side: false)
        }
        continueAfterFailure = false
        touch("目录")
        let slider = app.sliders["阅读进度"]
        XCTAssertTrue(slider.waitForExistence(timeout: 10))
        let endPage = app.staticTexts["第 12 / 12 页"]
        RunLoop.current.run(until: Date().addingTimeInterval(0.6))
        slider.adjust(toNormalizedSliderPosition: 1)
        if !endPage.waitForExistence(timeout: 3) {
            print("SCRUB second drag, current slider", slider.value ?? "unknown")
            slider.adjust(toNormalizedSliderPosition: 1)
        }
        XCTAssertTrue(endPage.waitForExistence(timeout: 10))
        app.buttons["完成"].tap()
        XCTAssertTrue(slider.waitForNonExistence(timeout: 12))
        if !app.buttons["返回书架"].exists { dot.tap() }
        touch("返回书架")
        XCTAssertTrue(dot.waitForNonExistence(timeout: 15), "Reader stayed open")
        XCTAssertEqual(app.state, .runningForeground)
        XCTAssertTrue(app.buttons["volume-0"].waitForExistence(timeout: 50))
        validate()
        shelfTap("personal-shelf")
        shelfFilter("收藏")
        shelfTap("unfavorite-" + mist)
        XCTAssertTrue(app.staticTexts["还没有收藏"].waitForExistence(timeout: 10))
        shelfFilter("最近打开")
        XCTAssertTrue(app.buttons[firstBook].waitForExistence(timeout: 12))
        XCTAssertTrue(app.buttons[firstBook].label.contains("第 12 页"), app.buttons[firstBook].label)
        shelfTap(firstBook)
        XCTAssertTrue(dot.waitForExistence(timeout: 60))
        let reopened = dot.value as? String ?? ""
        print("LIBRARY REOPEN " + reopened)
        verifyFolio(12)
        XCTAssertTrue(reopened.contains("anchor=12 "), reopened)
        if !app.buttons["目录"].exists { dot.tap() }
        app.buttons["目录"].tap()
        XCTAssertTrue(app.buttons["flow-start"].waitForExistence(timeout: 12))
        app.buttons["flow-start"].tap()
        XCTAssertTrue(app.buttons["flow-restore"].waitForExistence(timeout: 30))
        app.buttons["flow-restore"].tap()
        let focus = app.buttons["flow-focus"]
        XCTAssertTrue(focus.waitForExistence(timeout: 30))
        checkTools(app, names: ["flow-shelf","listen-now","flow-pins","flow-original","flow-previous","flow-next","flow-settings","flow-focus"], side: false)
        XCTAssertFalse(focus.frame.intersects(app.buttons["flow-pins"].frame))
        XCTAssertTrue(app.buttons["listen-now"].exists)
        XCTAssertFalse(focus.frame.intersects(app.buttons["listen-now"].frame))
        touch("flow-focus")
        let restore = app.buttons["flow-restore"]
        XCTAssertTrue(restore.waitForExistence(timeout: 10))
        XCTAssertTrue(app.buttons["flow-original"].waitForNonExistence(timeout: 10))
        XCTAssertFalse(app.buttons["listen-now"].exists)
        touch("flow-restore")
        XCTAssertTrue(app.buttons["flow-focus"].waitForExistence(timeout: 10))
        XCTAssertTrue(app.buttons["flow-original"].waitForExistence(timeout: 10))
        app.buttons["flow-original"].tap()
        XCTAssertTrue(dot.waitForExistence(timeout: 20))
        app.terminate()
    }

    func testStandardPhoneControls() {
        continueAfterFailure = false
        let app = XCUIApplication()
        app.launchArguments = ["-reader", "-nosplash", "-hingeFeedback", "-showcontrols"]
        let device = XCUIDevice.shared
        device.orientation = .portrait
        defer { device.orientation = .portrait }
        app.launch()
        let dot = app.buttons["controls"]
        XCTAssertTrue(dot.waitForExistence(timeout: 45))
        for pose in [UIDeviceOrientation.portrait, .landscapeLeft, .landscapeRight, .portrait] {
            device.orientation = pose
            RunLoop.current.run(until: Date().addingTimeInterval(1))
            XCTAssertEqual(app.frame.width > app.frame.height, pose.isLandscape)
            let state = dot.value as? String ?? ""
            print("NATIVE PHONE " + state)
            XCTAssertTrue(state.contains("tools=horizontal") && state.contains("pages=1"))
            checkTools(app, names: ["目录","reading-appearance","星图"], side: false)
        }
        app.buttons["目录"].tap()
        XCTAssertTrue(app.buttons["flow-start"].waitForExistence(timeout: 10))
        app.buttons["flow-start"].tap()
        XCTAssertTrue(app.buttons["flow-restore"].waitForExistence(timeout: 30))
        app.buttons["flow-restore"].tap()
        checkTools(app, names: ["flow-original","flow-previous","flow-next","flow-settings"], side: false)
        app.buttons["flow-next"].tap()
        XCTAssertTrue(app.staticTexts["page-2"].waitForExistence(timeout: 12))
        device.orientation = .landscapeLeft
        RunLoop.current.run(until: Date().addingTimeInterval(1))
        checkTools(app, names: ["flow-original","flow-previous","flow-next","flow-settings"], side: false)
        device.orientation = .portrait
        XCTAssertTrue(app.staticTexts["page-2"].waitForExistence(timeout: 12))
        app.terminate()
    }

    private func verifyPhoneControls() {
        let app = XCUIApplication()
        app.launchArguments = ["-reader","-nosplash","-folioLab","-phoneLayout","-hingeFeedback","-showcontrols","-leftAnchor"]
        app.launch()
        let dot = app.buttons["controls"]
        XCTAssertTrue(dot.waitForExistence(timeout: 45))
        let state = dot.value as? String ?? ""
        print("PHONE LAYOUT " + state)
        XCTAssertTrue(state.contains("source=phoneFixture") && state.contains("tools=horizontal"))
        checkTools(app, names: ["目录","reading-appearance","星图"], side: false)
        app.buttons["目录"].tap()
        XCTAssertTrue(app.buttons["flow-start"].waitForExistence(timeout: 12))
        app.buttons["flow-start"].tap()
        XCTAssertTrue(app.buttons["flow-restore"].waitForExistence(timeout: 30))
        app.buttons["flow-restore"].tap()
        checkTools(app, names: ["flow-original","flow-previous","flow-next","flow-settings"], side: false)
        app.buttons["flow-next"].tap()
        XCTAssertTrue(app.staticTexts["page-2"].waitForExistence(timeout: 12))
        app.terminate()
    }

    // Real shelf, standard persistence and OS viewport on a fresh CI simulator.
    private func verifyShelfContinuity() {
        let app = XCUIApplication()
        app.launchArguments = ["-nosplash", "-hingeFeedback", "-shelfFlow", "-shelfAudit"]
        let position = app.staticTexts["flow-position"]
        func tap(_ name: String) {
            let button = app.buttons[name]
            XCTAssertTrue(button.waitForExistence(timeout: 55), name)
            if name.hasPrefix("volume-") {
                let deadline = Date().addingTimeInterval(60)
                while Date() < deadline {
                    guard app.state == .runningForeground else {
                        XCTFail("Library left foreground before selecting " + name)
                        return
                    }
                    let window = app.frame
                    let frame = button.frame
                    if !frame.isEmpty && frame.midX.isFinite && frame.midY.isFinite &&
                        window.contains(frame) {
                        print("SHELF TOUCH " + name + " " + String(describing: frame))
                        let center = CGVector(dx: frame.midX - window.minX, dy: frame.midY - window.minY)
                        app.coordinate(withNormalizedOffset: .zero).withOffset(center).tap()
                        return
                    }
                    RunLoop.current.run(until: Date().addingTimeInterval(0.3))
                }
                XCTFail("No visible shelf frame for " + name)
                return
            }
            button.tap()
        }
        func start(_ index: Int) {
            tap("volume-\(index)")
            let dot = app.buttons["controls"]
            XCTAssertTrue(dot.waitForExistence(timeout: 45))
            let state = dot.value as? String ?? ""
            print("SHELF SOURCE " + state)
            XCTAssertTrue(state.contains("source=api") && state.contains("status=closed"), state)
            dot.tap()
            XCTAssertTrue(state.contains("tools=horizontal"))
            checkTools(app, names: ["listen-now","page-note","目录","reading-appearance","星图"], side: false)
            tap("目录")
            tap("flow-start")
        }
        @discardableResult func verify(_ expected: [String]) -> [String:String] {
            if app.buttons["flow-restore"].waitForExistence(timeout: 12) { app.buttons["flow-restore"].tap() }
            XCTAssertTrue(position.waitForExistence(timeout: 45))
            let limit = Date().addingTimeInterval(10)
            var fields = [String:String]()
            repeat {
                fields.removeAll()
                let state = position.value as? String ?? ""
                for token in state.split(separator: " ") {
                    let pair = token.split(separator: "=", maxSplits: 1)
                    if pair.count == 2 { fields[String(pair[0])] = String(pair[1]) }
                }
                if Set(state.components(separatedBy: " ")).isSuperset(of: expected + ["spread=false", "posture=closed"]) {
                    print("SHELF FLOW " + state)
                    return fields
                }
                RunLoop.current.run(until: Date().addingTimeInterval(0.25))
            } while Date() < limit
            XCTFail("Expected \(expected), observed \(fields)")
            return fields
        }
        func shelve() {
            tap("flow-shelf")
            XCTAssertTrue(position.waitForNonExistence(timeout: 15))
            XCTAssertTrue(app.buttons["volume-0"].waitForExistence(timeout: 45))
        }
        let mist = ["book=reader.sample.mist"]
        let river = ["book=reader.sample.river"]
        let fresh = ["offset=0","font=20","pins=0","page=1"]
        app.launch()
        XCTAssertTrue(app.buttons["volume-0"].waitForExistence(timeout: 75))
        RunLoop.current.run(until: Date().addingTimeInterval(8))
        start(0)
        verify(mist + fresh + ["tools=horizontal"])
        checkTools(app, names: ["flow-shelf","flow-pins","flow-original","flow-previous","flow-next","flow-settings"], side: false)
        tap("flow-next")
        let turned = verify(mist + ["page=2"])
        guard let anchor = turned["offset"], let original = turned["original"] else {
            XCTFail("Missing first book location"); return
        }
        XCTAssertGreaterThan(Int(anchor) ?? 0, 0)
        tap("flow-pins")
        tap("flow-pin-2")
        XCTAssertTrue(app.buttons["flow-jump-" + anchor].waitForExistence(timeout: 10))
        tap("flow-pins-done")
        tap("flow-settings")
        let saved = mist + ["offset=" + anchor, "original=" + original, "font=22", "pins=1"]
        let resized = verify(saved)
        guard let page = resized["page"], let total = resized["total"] else {
            XCTFail("Missing pagination"); return
        }
        shelve()
        start(1)
        verify(river + fresh)
        tap("flow-next")
        let other = verify(river + ["page=2","font=20","pins=0"])
        XCTAssertGreaterThan(Int(other["offset"] ?? "") ?? 0, 0)
        shelve()
        let restored = saved + ["page=" + page, "total=" + total, "previewOffset=" + anchor,
                                "previewPage=" + page, "previewTotal=" + total]
        tap("volume-0")
        verify(restored)
        shelve()
        app.terminate()
        XCTAssertTrue(app.wait(for: .notRunning, timeout: 30))
        // Launch through the normal title screen so RealityKit is assembled
        // after the application is active and automation has attached.
        app.launchArguments = ["-hingeFeedback", "-shelfFlow", "-shelfAudit"]
        app.launch()
        tap("enter-library")
        XCTAssertTrue(app.buttons["enter-library"].waitForNonExistence(timeout: 75))
        tap("volume-0")
        verify(restored)
        // A persisted menu label alone does not prove that jumping back
        // restores the same character after repagination and cold launch.
        tap("flow-previous")
        verify(mist + ["offset=0", "page=1", "font=22", "pins=1"])
        tap("flow-pins")
        tap("flow-jump-" + anchor)
        verify(saved + ["page=" + page, "total=" + total])
        app.terminate()
    }


    private func verifyContinuousEdition() {
        let app = XCUIApplication()
        let flags = ["-reader", "-nosplash", "-folioLab", "-hingeFeedback", "-flowTest"]
        app.launchArguments = flags + ["-resetFlow", "-showcontrols"]
        app.launch()
        let position = app.staticTexts["flow-position"]
        @discardableResult func check(_ tokens: [String]) -> [String:String] {
            XCTAssertTrue(position.waitForExistence(timeout: 40))
            let until = Date().addingTimeInterval(10)
            var state = ""
            repeat {
                state = position.value as? String ?? ""
                if Set(state.components(separatedBy: " ")).isSuperset(of: tokens) { break }
                RunLoop.current.run(until: Date().addingTimeInterval(0.2))
            } while Date() < until
            print("CONTINUOUS VIDEO " + state)
            XCTAssertTrue(Set(state.components(separatedBy: " ")).isSuperset(of: tokens), state)
            var result: [String:String] = [:]
            for token in state.split(separator: " ") {
                let pair = token.split(separator: "=")
                if pair.count == 2 { result[String(pair[0])] = String(pair[1]) }
            }
            return result
        }

        XCTAssertTrue(app.buttons["目录"].waitForExistence(timeout: 45))
        app.buttons["目录"].tap()
        XCTAssertTrue(app.buttons["flow-start"].waitForExistence(timeout: 12))
        app.buttons["flow-start"].tap()
        XCTAssertTrue(app.buttons["flow-restore"].waitForExistence(timeout: 30))
        app.buttons["flow-restore"].tap()
        check(["page=1", "offset=0", "spread=true", "font=20", "tools=horizontal"])
        checkTools(app, names: ["flow-original","flow-previous","flow-next","flow-settings"], side: false)
        app.buttons["flow-next"].tap()
        let turned = check(["page=3"])
        guard let anchor = turned["offset"], let original = turned["original"] else {
            XCTFail("Missing passage anchor"); return
        }
        XCTAssertGreaterThan(Int(anchor) ?? 0, 0)
        let pins = app.buttons["flow-pins"]
        pins.tap()
        let pin = app.buttons["flow-pin-3"]
        XCTAssertTrue(pin.waitForExistence(timeout: 10))
        pin.tap()
        let jump = app.buttons["flow-jump-" + anchor]
        XCTAssertTrue(jump.waitForExistence(timeout: 10))
        app.buttons["flow-pins-done"].tap()
        check(["pins=1", "offset=" + anchor])
        app.buttons["flow-settings"].tap()
        let same = ["offset=" + anchor, "original=" + original, "font=22"]
        let turnedAfterResize = check(same + ["spread=true"])
        func advance(_ posture: String, stacked: Bool = false) -> [String:String] {
            let next = app.buttons["next-pose"]
            XCTAssertTrue(next.isHittable)
            next.tap()
            let result = check(same + ["posture=" + posture, "stacked=\(stacked)",
                                       "spread=\(posture != "closed")", "pins=1"])
            RunLoop.current.run(until: Date().addingTimeInterval(0.5))
            XCTAssertEqual(result["tools"], "horizontal")
            checkTools(app, names: ["flow-original","flow-previous","flow-next","flow-settings"], side: false)
            return result
        }
        _ = advance("partial")
        _ = advance("open")
        _ = advance("partial", stacked: true)
        let single = advance("closed")
        let currentPage = Int(single["page"] ?? "") ?? 0
        XCTAssertGreaterThan(currentPage, 1)
        app.buttons["flow-previous"].tap()
        let changed = check(["spread=false", "pins=1", "page=" + String(currentPage - 1)])
        XCTAssertNotEqual(changed["offset"], anchor)
        pins.tap()
        XCTAssertTrue(jump.waitForExistence(timeout: 10))
        jump.tap()
        check(same + ["spread=false", "pins=1"])
        _ = advance("open")
        app.terminate()
        app.launchArguments = flags
        app.launch()
        check(same + ["spread=true"])
        let back = app.buttons["flow-shelf"]
        XCTAssertTrue(back.isHittable)
        back.tap()
        XCTAssertTrue(position.waitForNonExistence(timeout: 15))
        XCTAssertEqual(app.state, .runningForeground)
        app.terminate()
        // Reopen through the cover animation, using the same isolated record.
        app.launchArguments = flags + ["-openingLab"]
        app.launch()
        let reopened = check(same + ["spread=true", "pins=1"])
        XCTAssertEqual(reopened["previewOffset"], anchor)
        XCTAssertEqual(reopened["previewPage"], reopened["page"])
        XCTAssertEqual(reopened["previewTotal"], reopened["total"])
        XCTAssertEqual(reopened["page"], turnedAfterResize["page"])
        XCTAssertEqual(reopened["total"], turnedAfterResize["total"])
        app.buttons["flow-original"].tap()
        let dot = app.buttons["controls"]
        XCTAssertTrue(dot.waitForExistence(timeout: 15))
        let state = dot.value as? String ?? ""
        XCTAssertTrue(state.split(separator: " ").map(String.init).contains("anchor=" + original), state)
        dot.tap()
        app.buttons["目录"].tap()
        let saved = app.buttons["contents-passage-" + anchor]
        XCTAssertTrue(saved.waitForExistence(timeout: 12))
        saved.tap()
        let returned = check(same + ["pins=1"])
        pins.tap()
        let remove = app.buttons["flow-pin-" + (returned["page"] ?? "")]
        XCTAssertTrue(remove.waitForExistence(timeout: 10))
        remove.tap()
        XCTAssertTrue(jump.waitForNonExistence(timeout: 10))
        app.buttons["flow-pins-done"].tap()
        check(same + ["pins=0"])
        app.terminate()
    }

    func testChapter() {
        continueAfterFailure = false
        let app = XCUIApplication()
        app.launchArguments = ["-chapterLab"]
        app.launch()
        let status = app.staticTexts["chapter-status"]
        @discardableResult func check(_ expected: [String]) -> [String: Int] {
            XCTAssertTrue(status.waitForExistence(timeout: 45))
            let limit = Date().addingTimeInterval(8)
            var value = ""
            repeat {
                RunLoop.current.run(until: Date().addingTimeInterval(0.35))
                value = status.value as? String ?? ""
                if Set(value.components(separatedBy: " ")).isSuperset(of: expected) { break }
            } while Date() < limit
            print("CHAPTER VIDEO " + value)
            XCTAssertTrue(Set(value.components(separatedBy: " ")).isSuperset(of: expected), value)
            var fields: [String: Int] = [:]
            for field in value.split(separator: " ") {
                let pair = field.split(separator: "=")
                if pair.count == 2 { fields[String(pair[0])] = Int(pair[1]) }
            }
            XCTAssertTrue(app.staticTexts["page-\(fields["page"] ?? 0)"].exists)
            return fields
        }
        func turn() {
            let a = app.coordinate(withNormalizedOffset: CGVector(dx: 0.81, dy: 0.46))
            let b = app.coordinate(withNormalizedOffset: CGVector(dx: 0.10, dy: 0.46))
            a.press(forDuration: 0.15, thenDragTo: b, withVelocity: .slow, thenHoldForDuration: 0.48)
            RunLoop.current.run(until: Date().addingTimeInterval(0.85))
        }
        let atlas = app.buttons["chapter-atlas"]
        let close = app.buttons["atlas-close"]
        let crossing = app.buttons["citation-213"]
        check(["offset=0", "page=1"])
        atlas.tap()
        XCTAssertTrue(close.waitForExistence(timeout: 10))
        XCTAssertFalse(crossing.exists)
        XCTAssertFalse(app.staticTexts["船夫把缆绳从木桩上解下来，隔着水面向我招了招手。"].exists)
        close.tap()
        XCTAssertTrue(close.waitForNonExistence(timeout: 10))
        turn()
        let first = check(["page=2"])
        let saved = first["offset"] ?? 0
        XCTAssertGreaterThan(saved, 0)
        let here = "offset=\(saved)"
        let pin = "pin=\(saved)"
        app.buttons["夹签"].tap()
        RunLoop.current.run(until: Date().addingTimeInterval(1.65))
        check([here, pin])
        app.buttons["字号"].tap()
        check([here, pin, "font=24"])
        app.buttons["双页"].tap()
        let pair = check([here, pin, "spread=true"])
        turn()
        let next = ((pair["page"]! - 1) / 2) * 2 + 3
        let advanced = check(["page=\(next)", pin])
        XCTAssertGreaterThan(advanced["offset"] ?? 0, saved)
        app.terminate()
        app.launch()
        check(["offset=\(advanced["offset"]!)", "lastCue=\(advanced["offset"]!)", pin, "spread=false", "font=20"])
        app.buttons["回到书签"].tap()
        check([here, pin, "page=2", "lastCue=\(saved)"])
        RunLoop.current.run(until: Date().addingTimeInterval(1.6))
        atlas.tap()
        XCTAssertTrue(crossing.waitForExistence(timeout: 10))
        XCTAssertTrue(app.staticTexts["船夫把缆绳从木桩上解下来，隔着水面向我招了招手。"].exists)
        RunLoop.current.run(until: Date().addingTimeInterval(4.5))
        app.buttons["pair-sources"].tap()
        XCTAssertTrue(app.buttons["end-pair"].waitForExistence(timeout: 8))
        XCTAssertTrue(crossing.exists)
        let citations = app.buttons.matching(NSPredicate(format: "identifier BEGINSWITH %@", "citation-"))
        XCTAssertEqual(citations.count, 2)
        let card = app.buttons["atlas-card"]
        XCTAssertTrue(card.waitForExistence(timeout: 8))
        card.tap()
        let done = app.buttons["atlas-card-close"]
        XCTAssertTrue(done.waitForExistence(timeout: 10))
        XCTAssertTrue(app.staticTexts["atlas-source-甲"].waitForExistence(timeout: 6))
        XCTAssertTrue(app.staticTexts["atlas-source-乙"].exists)
        XCTAssertTrue(app.staticTexts["atlas-local-unavailable"].exists || app.buttons["atlas-summarize"].exists)
        RunLoop.current.run(until: Date().addingTimeInterval(3))
        done.tap()
        XCTAssertTrue(done.waitForNonExistence(timeout: 8))
        let other = citations.element(boundBy: 1).identifier
        app.buttons["change-source"].tap()
        XCTAssertTrue(crossing.exists)
        XCTAssertNotEqual(citations.element(boundBy: 1).identifier, other)
        RunLoop.current.run(until: Date().addingTimeInterval(1.2))
        crossing.tap()
        XCTAssertTrue(close.waitForNonExistence(timeout: 10))
        check(["offset=213", pin, "page=1", "lastCue=213"])
        turn()
        check(["offset=235", pin, "page=2", "lastCue=235"])
        atlas.tap()
        XCTAssertTrue(crossing.waitForExistence(timeout: 8))
        crossing.tap()
        XCTAssertTrue(close.waitForNonExistence(timeout: 10))
        check(["offset=213", pin, "page=1", "lastCue=213"])
        app.buttons["字号"].tap()
        check(["offset=213", pin, "font=24", "page=2"])
        app.buttons["双页"].tap()
        check(["offset=213", pin, "spread=true"])
        atlas.tap()
        XCTAssertTrue(close.waitForExistence(timeout: 10))
        RunLoop.current.run(until: Date().addingTimeInterval(1.8))
        XCTAssertGreaterThan(close.frame.midX, app.frame.midX)
        XCTAssertLessThan(app.staticTexts["page-2"].frame.midX, app.frame.midX)
        close.tap()
        XCTAssertTrue(close.waitForNonExistence(timeout: 10))
        app.buttons["回到书签"].tap()
        check([here, pin, "lastCue=\(saved)"])
    }

    func testLeather() {
        continueAfterFailure = false
        let app = XCUIApplication()
        app.launchArguments = ["-nosplash", "-hingeFeedback", "-shelfAudit"]
        app.launch()
        let book = app.buttons["volume-2"]
        let dot = app.buttons["controls"]
        let listen = app.buttons["listen-now"]
        func take() {
            XCTAssertTrue(book.waitForExistence(timeout: 55))
            book.tap()
            XCTAssertTrue(dot.waitForExistence(timeout: 45))
            print("LEATHER VIDEO \(dot.value ?? "")")
        }
        take()
        XCTAssertFalse(listen.exists)
        app.coordinate(withNormalizedOffset: CGVector(dx: 0.4, dy: 0.6)).press(forDuration: 0.65)
        XCTAssertTrue(listen.waitForExistence(timeout: 10))
        app.buttons["目录"].tap()
        let target = app.buttons["jump-7"]
        XCTAssertTrue(app.sliders["阅读进度"].waitForExistence(timeout: 12))
        for _ in 0..<3 {
            if target.exists && target.isHittable { break }
            app.swipeUp(velocity: .slow)
        }
        XCTAssertTrue(target.waitForExistence(timeout: 8) && target.isHittable)
        target.tap()
        XCTAssertTrue(target.waitForNonExistence(timeout: 8))
        if !app.buttons["返回书架"].exists { dot.tap() }
        XCTAssertFalse(app.buttons["bookmark"].exists)
        XCTAssertTrue(listen.waitForExistence(timeout: 12))
        app.buttons["返回书架"].tap()
        XCTAssertTrue(book.waitForExistence(timeout: 35))
        XCTAssertEqual(app.buttons.matching(NSPredicate(format: "identifier BEGINSWITH 'volume-'")).firstMatch.label, "夜行手记")
        RunLoop.current.run(until: Date().addingTimeInterval(2))
        take()
        XCTAssertTrue((dot.value as? String ?? "").contains("anchor=7 pages=7"))
        RunLoop.current.run(until: Date().addingTimeInterval(1.5))
        XCTAssertFalse(app.buttons["bookmark"].exists)
        if !listen.exists { dot.tap() }
        listen.tap()
        let back = app.buttons["lamp-close"]
        XCTAssertTrue(back.waitForExistence(timeout: 25))
        app.buttons["lamp-settings"].tap()
        let finish = app.buttons["listen-return"]
        XCTAssertTrue(finish.waitForExistence(timeout: 12))
        XCTAssertFalse(app.buttons["desk-书馆"].exists || app.buttons["desk-阅读"].exists)
        finish.tap()
        XCTAssertTrue(dot.waitForExistence(timeout: 25))
        let ink = app.staticTexts["ink-6-0"]
        XCTAssertTrue(ink.waitForExistence(timeout: 20))
        ink.doubleTap()
        XCTAssertTrue(app.textViews.firstMatch.waitForExistence(timeout: 20))
        app.buttons["note-priority"].tap()
        XCTAssertTrue(app.buttons["note-save"].isEnabled)
        app.buttons["note-save"].tap()
        XCTAssertTrue(app.textViews["note-text"].waitForNonExistence(timeout: 8))
        ink.doubleTap()
        XCTAssertTrue(app.buttons["note-priority"].waitForExistence(timeout: 8))
        XCTAssertTrue(app.buttons["note-priority"].label.contains("已标为重点"))
        app.buttons["取消"].tap()
        XCTAssertTrue(app.textViews["note-text"].waitForNonExistence(timeout: 8))
        if !app.buttons["返回书架"].exists { dot.tap() }
        app.buttons["返回书架"].tap()
        let atlas = app.buttons["library-atlas"]
        XCTAssertTrue(atlas.waitForExistence(timeout: 45))
        atlas.tap()
        let topics = app.buttons["topic-index"]
        XCTAssertTrue(topics.waitForExistence(timeout: 20))
        topics.tap()
        let item = app.buttons.matching(NSPredicate(format: "identifier BEGINSWITH 'tree-entry-'")).firstMatch
        XCTAssertTrue(item.waitForExistence(timeout: 10))
        let name = String(item.identifier.dropFirst("tree-entry-".count))
        item.tap()
        XCTAssertTrue(item.waitForNonExistence(timeout: 10))
        XCTAssertEqual(app.staticTexts["selected-topic"].firstMatch.label, name)

        // A new process must recover the page and the highlight from disk.
        app.terminate()
        XCTAssertTrue(app.wait(for: .notRunning, timeout: 30))
        app.launch()
        take()
        XCTAssertTrue((dot.value as? String ?? "").contains("anchor=7 pages=7"))
        XCTAssertTrue(ink.waitForExistence(timeout: 20))
        ink.doubleTap()
        XCTAssertTrue(app.buttons["note-priority"].waitForExistence(timeout: 12))
        XCTAssertTrue(app.buttons["note-priority"].label.contains("已标为重点"))
        print("LEATHER RESTORED page=7 priority=1")
    }

    func testTopicFlight() {
        let app = XCUIApplication()
        app.launchArguments = ["-nosplash", "-reader", "-folioLab", "-hingeFeedback", "-leftAnchor"]
        app.launch()
        let dot = app.buttons["controls"]
        guard dot.waitForExistence(timeout: 40) else { XCTFail("Reader missing"); return }
        dot.tap()
        app.buttons["compare-atlas"].tap()
        XCTAssertTrue(app.buttons["atlas-close"].waitForExistence(timeout: 12))
        RunLoop.current.run(until: Date().addingTimeInterval(2))
        // The first line of the 951 x 669 edition contains the lighthouse.
        // Some runtimes expose the paragraph as a single accessibility node.
        let link = app.links["灯塔"].firstMatch
        if link.exists && !link.frame.isEmpty && link.frame.midX > app.frame.midX && link.isHittable {
            link.tap()
        } else {
            // Anchor to the measured title on the reading leaf. The lab footer
            // and window insets can move the entire book without resizing it.
            let title = app.staticTexts["迟到的信"].firstMatch
            guard title.waitForExistence(timeout: 8), title.frame.midX > app.frame.midX else {
                XCTFail("Cannot locate the right-hand chapter heading")
                return
            }
            let heading = title.frame
            let scale = app.frame.width / 951 * 0.972
            // This fixture has eleven full-width characters before 灯塔.
            // The body has 23-point type and starts 13 points below the title.
            let point = CGVector(dx: heading.minX - app.frame.minX + 12 * 23 * scale,
                                 dy: heading.maxY - app.frame.minY + (13 + 14) * scale)
            print("TOPIC HIT heading=\(heading) offset=\(point)")
            app.coordinate(withNormalizedOffset: .zero).withOffset(point).tap()
        }
        RunLoop.current.run(until: Date().addingTimeInterval(2))
        let state = dot.value as? String ?? ""
        print("TOPIC VIDEO \(state)")
        XCTAssertTrue(state.contains("topic=灯塔"))
        XCTAssertTrue(state.contains("anchor=1 pages=1"))
        XCTAssertEqual(app.staticTexts["selected-topic"].firstMatch.label, "灯塔")
    }

    func testStudyInterruption() {
        continueAfterFailure = false
        for flag in ["-foldDuringExit", "-stillLab"] {
            let app = XCUIApplication()
            app.launchArguments = ["-reader", "-nosplash", "-folioLab", "-hingeFeedback", flag]
            app.launch()
            let dot = app.buttons["controls"]
            let close = app.buttons["atlas-close"]
            XCTAssertTrue(dot.waitForExistence(timeout: 40))
            dot.tap()
            app.buttons["compare-atlas"].tap()
            XCTAssertTrue(close.waitForExistence(timeout: 12))
            RunLoop.current.run(until: Date().addingTimeInterval(1.8))
            XCTAssertLessThan(close.frame.maxX, app.staticTexts["page-2"].frame.minX)
            let before = dot.value as? String ?? ""
            XCTAssertTrue(before.contains("mode=atlas anchor=2 pages=2"), before)
            XCTAssertFalse(app.staticTexts["page-1"].exists)
            close.tap()
            XCTAssertTrue(close.waitForNonExistence(timeout: 10))
            RunLoop.current.run(until: Date().addingTimeInterval(1.8))
            let state = dot.value as? String ?? ""
            print("STUDY VIDEO \(flag) \(state)")
            XCTAssertTrue(state.contains("mode=book anchor=2"))
            XCTAssertTrue(app.staticTexts["page-2"].exists)
            let expected = flag == "-foldDuringExit" ? "pages=2" : "pages=1,2"
            XCTAssertTrue(state.split(separator: " ").map(String.init).contains(expected), state)
            if flag == "-foldDuringExit" {
                XCTAssertTrue(state.contains("status=closed"))
                XCTAssertFalse(app.staticTexts["page-1"].exists)
                app.buttons["next-pose"].tap()
                XCTAssertTrue(app.staticTexts["page-1"].waitForExistence(timeout: 10))
                XCTAssertFalse(close.exists)
            } else {
                XCTAssertTrue(state.contains("status=open"))
                XCTAssertTrue(app.staticTexts["page-1"].exists)
            }
            app.terminate()
        }
    }

    func testFacingLeaf() {
        continueAfterFailure = false
        let app = XCUIApplication()
        app.launchArguments = ["-reader", "-nosplash", "-folioLab", "-leftAnchor", "-hingeFeedback"]
        app.launch()
        let dot = app.buttons["controls"]
        let close = app.buttons["atlas-close"]
        let first = app.staticTexts["page-1"]
        let second = app.staticTexts["page-2"]
        XCTAssertTrue(dot.waitForExistence(timeout: 40))
        let original = first.frame
        dot.tap()
        app.buttons["compare-atlas"].tap()
        XCTAssertTrue(close.waitForExistence(timeout: 12))
        RunLoop.current.run(until: Date().addingTimeInterval(1.6))
        XCTAssertLessThan(original.midX, app.frame.midX)
        XCTAssertGreaterThan(first.frame.midX, app.frame.midX)
        XCTAssertLessThan(close.frame.maxX, app.frame.midX)
        XCTAssertFalse(second.exists)
        func pull(_ start: CGFloat, _ end: CGFloat) {
            let from = app.coordinate(withNormalizedOffset: CGVector(dx: start, dy: 0.47))
            let to = app.coordinate(withNormalizedOffset: CGVector(dx: end, dy: 0.47))
            from.press(forDuration: 0.15, thenDragTo: to, withVelocity: .slow, thenHoldForDuration: 0.4)
            RunLoop.current.run(until: Date().addingTimeInterval(0.9))
        }
        pull(0.95, 0.55)
        XCTAssertTrue(second.waitForExistence(timeout: 8))
        XCTAssertGreaterThan(second.frame.midX, app.frame.midX)
        XCTAssertLessThan(close.frame.maxX, app.frame.midX)
        pull(0.56, 0.94)
        XCTAssertTrue(first.waitForExistence(timeout: 8))
        XCTAssertGreaterThan(first.frame.midX, app.frame.midX)
        pull(0.95, 0.55)
        XCTAssertTrue(second.waitForExistence(timeout: 8))
        print("FACING VIDEO \(dot.value ?? "")")
        close.tap()
        XCTAssertTrue(first.waitForExistence(timeout: 10))
        RunLoop.current.run(until: Date().addingTimeInterval(1.6))
        XCTAssertGreaterThan(second.frame.midX, app.frame.midX)
        XCTAssertTrue((dot.value as? String ?? "").contains("anchor=2 pages=1,2"))

        // Re-enter at page 2, turn to an odd page and restore the next spread.
        let third = app.staticTexts["page-3"]
        let fourth = app.staticTexts["page-4"]
        dot.tap()
        app.buttons["compare-atlas"].tap()
        XCTAssertTrue(close.waitForExistence(timeout: 12))
        RunLoop.current.run(until: Date().addingTimeInterval(1.6))
        XCTAssertLessThan(close.frame.maxX, app.frame.midX)
        XCTAssertGreaterThan(second.frame.midX, app.frame.midX)
        let right = app.coordinate(withNormalizedOffset: CGVector(dx: 0.95, dy: 0.47))
        let middle = app.coordinate(withNormalizedOffset: CGVector(dx: 0.55, dy: 0.47))
        right.press(forDuration: 0.15, thenDragTo: middle, withVelocity: .slow, thenHoldForDuration: 0.4)
        XCTAssertTrue(third.waitForExistence(timeout: 8))
        RunLoop.current.run(until: Date().addingTimeInterval(1.3))
        XCTAssertGreaterThan(third.frame.midX, app.frame.midX)
        XCTAssertLessThan(close.frame.maxX, app.frame.midX)
        XCTAssertFalse(fourth.exists)
        print("MIRROR VIDEO \(dot.value ?? "")")
        close.tap()
        XCTAssertTrue(fourth.waitForExistence(timeout: 10))
        RunLoop.current.run(until: Date().addingTimeInterval(1.6))
        XCTAssertLessThan(third.frame.midX, app.frame.midX)
        XCTAssertGreaterThan(fourth.frame.midX, app.frame.midX)
        XCTAssertTrue((dot.value as? String ?? "").contains("anchor=3 pages=3,4"))
    }
}
