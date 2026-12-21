import XCTest

@MainActor
final class SharedDeskTests: XCTestCase {
    func testRoundTrip() { exercise(checkBeforeRestart: true) }
    func testPersistenceOnly() { exercise(checkBeforeRestart: false) }

    private func exercise(checkBeforeRestart: Bool) {
        continueAfterFailure = false
        let app = XCUIApplication()
        func button(_ key: String) -> XCUIElement { app.buttons[key].firstMatch }
        func tap(_ key: String, scroll: Bool = false) {
            print("A06 seeking", key)
            let item = button(key)
            if scroll {
                for _ in 0..<3 {
                    if item.waitForExistence(timeout: 3) && item.isHittable { break }
                    app.swipeUp()
                }
            }
            XCTAssertTrue(item.waitForExistence(timeout: 65), key)
            if key == "library-settings" {
                let shelf = button("personal-shelf")
                XCTAssertTrue(shelf.waitForExistence(timeout: 45))
                XCTAssertTrue(shelf.wait(for: \.isEnabled, toEqual: true, timeout: 45))
                let end = Date().addingTimeInterval(35)
                var last = CGRect.null
                var stable = 0
                while Date() < end && stable < 3 {
                    let now = button(key).frame
                    let visible = !now.isEmpty && app.frame.contains(now)
                    stable = visible && now == last && button(key).isEnabled ? stable + 1 : 0
                    print("A06 shelf geometry", now, stable)
                    last = now
                    RunLoop.current.run(until: Date().addingTimeInterval(0.25))
                }
                XCTAssertEqual(stable, 3)
            }
            print("A06 found", key, item.frame, item.isEnabled)
            XCTAssertTrue(item.wait(for: \.isHittable, toEqual: true, timeout: 45), key)
            item.tap()
        }
        func check(_ key: String) {
            let item = button(key)
            for _ in 0..<3 {
                if item.waitForExistence(timeout: 3) { break }
                app.swipeUp()
            }
            XCTAssertTrue(item.waitForExistence(timeout: 12), key)
            XCTAssertTrue(item.wait(for: \.isSelected, toEqual: true, timeout: 8), key)
            print("A06 selected", key)
        }
        func desk(_ title: String, _ sections: [String]) {
            let header = app.staticTexts["desk-title"].firstMatch
            XCTAssertTrue(header.waitForExistence(timeout: 15))
            XCTAssertEqual(header.label, title)
            for key in ["阅读", "听读", "书馆"] {
                XCTAssertEqual(button("desk-" + key).exists, sections.contains(key), title + key)
            }
            XCTAssertEqual(button("listen-return").exists, title == "听书设置")
            print("A06 scope", title, sections)
        }
        func library() {
            app.launch()
            tap("enter-library")
            XCTAssertTrue(button("library-settings").waitForExistence(timeout: 100))
        }
        func hall(_ initial: Bool) {
            tap("library-settings")
            desk("读者服务台", ["阅读", "听读", "书馆"])
            tap("desk-阅读")
            if initial { tap("desk-stock-暖白", scroll: true) }
            check(initial ? "desk-stock-暖白" : "desk-stock-薄荷")
            tap("desk-听读")
            if initial { tap("lamp-tempo-calm", scroll: true) }
            check(initial ? "lamp-tempo-calm" : "lamp-tempo-brisk")
            tap("appearance-done")
            XCTAssertTrue(app.staticTexts["desk-title"].waitForNonExistence(timeout: 15))
        }
        library()
        hall(true)
        tap("volume-0")
        let controls = button("controls")
        XCTAssertTrue(controls.waitForExistence(timeout: 75))
        let ink = app.staticTexts["ink-0-0"].firstMatch
        XCTAssertTrue(ink.waitForExistence(timeout: 15))
        let paragraph = ink.label
        XCTAssertFalse(paragraph.isEmpty)
        XCTAssertTrue(ink.frame.intersects(app.frame))
        let original = controls.value as? String
        XCTAssertEqual(original, "第 1 页")
        tap("controls")
        tap("reading-appearance")
        desk("阅读设置", ["阅读"])
        check("desk-stock-暖白")
        XCTAssertFalse(button("lamp-preview").exists)
        tap("desk-stock-薄荷", scroll: true)
        check("desk-stock-薄荷")
        tap("appearance-done")
        XCTAssertTrue(app.staticTexts["desk-title"].waitForNonExistence(timeout: 15))
        if !button("listen-now").exists { tap("controls") }
        tap("listen-now")
        let line = app.staticTexts["lamp-line"].firstMatch
        XCTAssertTrue(line.waitForExistence(timeout: 20))
        let sentence = line.label
        XCTAssertFalse(sentence.isEmpty)
        XCTAssertTrue(paragraph.contains(sentence), "Listening sentence outside original paragraph")
        let position = app.staticTexts["lamp-position"].firstMatch
        XCTAssertTrue(position.waitForExistence(timeout: 10))
        XCTAssertTrue((position.value as? String)?.hasPrefix("第 1 页，") == true)
        print("A06 lamp", position.value ?? "", button("lamp-play").label)
        tap("lamp-settings")
        desk("听书设置", ["听读"])
        XCTAssertFalse(button("desk-font").exists)
        check("lamp-tempo-calm")
        tap("lamp-tempo-brisk", scroll: true)
        check("lamp-tempo-brisk")
        tap("listen-return")
        XCTAssertTrue(controls.waitForExistence(timeout: 25))
        XCTAssertEqual(controls.label, "展开阅读工具")
        XCTAssertEqual(controls.value as? String, original)
        XCTAssertTrue(ink.waitForExistence(timeout: 15))
        XCTAssertTrue(ink.frame.intersects(app.frame))
        XCTAssertTrue(ink.label == paragraph)
        print("A06 original paragraph and listening sentence verified")
        for id in ["listen-now", "reading-appearance", "lamp-play", "lamp-settings", "listen-return"] {
            XCTAssertFalse(button(id).exists, id)
        }
        print("A06 reader restored, controls hidden")
        tap("controls")
        tap("返回书架")
        if checkBeforeRestart {
            hall(false)
            print("A06 reverse verified, restarting from shelf")
        } else {
            XCTAssertTrue(controls.waitForNonExistence(timeout: 30))
            let shelf = button("personal-shelf")
            XCTAssertTrue(shelf.waitForExistence(timeout: 45))
            XCTAssertTrue(shelf.wait(for: \.isEnabled, toEqual: true, timeout: 45))
            XCTAssertTrue(button("library-settings").waitForExistence(timeout: 45))
            print("A06 persistence only, no same-process desk claim")
        }
        app.terminate()
        XCTAssertTrue(app.wait(for: .notRunning, timeout: 20))
        library()
        hall(false)
        print("A06 PASS persisted across launch")
        app.terminate()
    }
}
