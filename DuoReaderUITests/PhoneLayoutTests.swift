import XCTest

@MainActor
final class PhoneLayoutTests: XCTestCase {
    // A fresh portrait iPhone 17, driven only by ci/record_phone_layout.py.
    func testCategoriesAndPaper() throws {
        continueAfterFailure = false
        let folder = FileManager.default.urls(for: .documentDirectory, in: .userDomainMask)[0]
            .appendingPathComponent("phone-layout-" + UUID().uuidString, isDirectory: true)
        try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
        func signal(_ name: String, _ phase: String) throws {
            let file = folder.appendingPathComponent(name + "." + phase)
            try Data(String(Date().timeIntervalSince1970).utf8).write(to: file, options: .atomic)
            let ack = file.appendingPathExtension("ack")
            let deadline = ProcessInfo.processInfo.systemUptime + 55
            while !FileManager.default.fileExists(atPath: ack.path) {
                guard ProcessInfo.processInfo.systemUptime < deadline else {
                    throw NSError(domain: "PhoneRecorder", code: 1, userInfo: [
                        NSLocalizedDescriptionKey: "Recorder did not acknowledge \(name).\(phase)"
                    ])
                }
                RunLoop.current.run(until: Date().addingTimeInterval(0.1))
            }
        }
        let app = XCUIApplication()
        XCUIDevice.shared.orientation = .portrait
        app.launchArguments = ["-shelfAudit"]
        app.launch()
        let entry = app.buttons["enter-library"]
        XCTAssertTrue(entry.waitForExistence(timeout: 60))
        app.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.5)).tap()
        XCTAssertTrue(entry.waitForNonExistence(timeout: 95))
        let frame = app.frame
        XCTAssertGreaterThan(frame.height, frame.width)
        func ready(_ name: String) -> XCUIElement {
            let item = app.buttons[name]
            XCTAssertTrue(item.waitForExistence(timeout: 30), name)
            XCTAssertTrue(item.wait(for: \.isHittable, toEqual: true, timeout: 20), name)
            XCTAssertTrue(item.isEnabled, name)
            return item
        }
        func tap(_ name: String) {
            let item = ready(name)
            print("PHONE TAP", name, Date().timeIntervalSince1970, item.frame)
            item.tap()
        }
        func row(_ ids: [String]) -> CGRect {
            var box = CGRect.null
            for id in ids {
                let r = ready(id).frame
                print("PHONE RECT", id, r)
                XCTAssertTrue(frame.contains(r), id)
                XCTAssertGreaterThanOrEqual(min(r.width, r.height), 43.9, id)
                if !box.isNull {
                    XCTAssertEqual(box.midY, r.midY, accuracy: 3, id)
                    XCTAssertLessThanOrEqual(box.maxX, r.minX + 0.5, id)
                }
                box = box.union(r)
            }
            return box
        }
        let volumes = app.buttons.matching(NSPredicate(format: "identifier BEGINSWITH 'volume-'"))
        func visit(_ index: Int, _ title: String) {
            let zone = "zone-\(index)"
            tap(zone)
            // A visually selected collection is proved by the other sample
            // disappearing; generic XCUI value did not mirror the settled camera.
            let other = app.buttons["volume-\(index == 0 ? 1 : 0)"]
            XCTAssertTrue(other.waitForNonExistence(timeout: 35), "Category did not filter: \(zone)")
            let card = ready("volume-\(index)")
            XCTAssertEqual(card.label, title)
            XCTAssertEqual(volumes.count, 1)
            XCTAssertTrue(frame.contains(card.frame))
            XCTAssertLessThanOrEqual(app.buttons[zone].frame.maxY, card.frame.minY)
            print("PHONE FILTERED", title, card.frame, Date().timeIntervalSince1970)
        }
        XCTAssertTrue(app.buttons["volume-0"].waitForExistence(timeout: 60))
        _ = ready("volume-0")
        XCTAssertFalse(app.buttons["library-categories"].exists)
        let zones = row(["zone-0", "zone-1", "zone-2", "zone-3", "library-store", "library-atlas"])
        let field = app.textFields["book-query"]
        XCTAssertTrue(field.waitForExistence(timeout: 10))
        XCTAssertTrue(frame.contains(field.frame) && field.frame.maxY <= zones.minY)
        XCTAssertLessThanOrEqual(zones.maxY, app.buttons["volume-0"].frame.minY)
        try signal("01-categories", "start")
        visit(1, "长河落日")
        visit(0, "雾港来信")
        tap("volume-0")
        let controls = app.buttons["controls"]
        XCTAssertTrue(controls.waitForExistence(timeout: 60))
        func paper() -> [CGRect] {
            XCTAssertEqual(app.state, .runningForeground)
            XCTAssertTrue(app.staticTexts["page-1"].waitForExistence(timeout: 20))
            XCTAssertFalse(app.staticTexts["page-2"].exists)
            let pages = app.staticTexts.matching(NSPredicate(format: "identifier MATCHES %@", "page-[0-9]+"))
            XCTAssertEqual(pages.count, 1)
            let expected = ["雾从港口漫进来的时候，灯塔的光一圈一圈扫过水面。林晚舟站在栈桥尽头，手里捏着一封迟到了三年的信。",
                            "信封上是她自己的字。收信的地址却是一座早已停用的灯塔。"]
            return expected.enumerated().map { index, text in
                let matches = app.staticTexts.matching(identifier: "ink-0-\(index)")
                let p = matches.firstMatch
                XCTAssertTrue(p.waitForExistence(timeout: 12))
                XCTAssertEqual(matches.count, 1)
                XCTAssertEqual(p.label, text)
                let rect = p.frame
                XCTAssertTrue(!rect.isEmpty && frame.contains(rect))
                print("PHONE INK", index, rect)
                return rect
            }
        }
        let original = paper()
        func unchanged(_ frames: [CGRect]) {
            XCTAssertEqual(frames.count, original.count)
            for (a, b) in zip(frames, original) {
                XCTAssertEqual(a.minX, b.minX, accuracy: 1)
                XCTAssertEqual(a.minY, b.minY, accuracy: 1)
                XCTAssertEqual(a.maxX, b.maxX, accuracy: 1)
                XCTAssertEqual(a.maxY, b.maxY, accuracy: 1)
            }
        }
        XCTAssertFalse(app.buttons["listen-now"].exists)
        for rect in original { XCTAssertFalse(controls.frame.intersects(rect)) }
        try signal("01-categories", "end")
        try signal("02-tools", "start")
        print("PHONE PRESS", Date().timeIntervalSince1970)
        app.coordinate(withNormalizedOffset: CGVector(dx: 0.42, dy: 0.5)).press(forDuration: 0.7)
        _ = ready("listen-now")
        XCTAssertFalse(app.buttons["compare-atlas"].exists || app.buttons["compare-notes"].exists)
        let tools = row(["返回书架", "listen-now", "page-note", "目录", "reading-appearance", "星图", "controls"])
        // PaperTools adds 7pt around a 48pt row of 46pt commands.
        let panel = tools.insetBy(dx: -7, dy: -8)
        XCTAssertTrue(frame.contains(panel) && panel.minY > frame.midY)
        let opened = paper()
        unchanged(opened)
        for ink in opened { XCTAssertLessThanOrEqual(ink.maxY, panel.minY) }
        tap("reading-appearance")
        XCTAssertTrue(app.buttons["desk-font"].waitForExistence(timeout: 20))
        tap("appearance-done")
        XCTAssertTrue(app.buttons["appearance-done"].waitForNonExistence(timeout: 20))
        _ = ready("listen-now")
        tap("controls")
        XCTAssertTrue(app.buttons["listen-now"].waitForNonExistence(timeout: 15))
        XCTAssertTrue(controls.waitForExistence(timeout: 10))
        XCTAssertEqual(controls.label, "展开阅读工具")
        unchanged(paper())
        try signal("02-tools", "end")
    }
}
