import XCTest

@MainActor
final class A04TraceTests: XCTestCase {
    func testOneEPUBEntry() { exercise(entries: 1) }

    func testEPUBReentryInSameProcess() { exercise(entries: 2) }

    private func exercise(entries: Int) {
        continueAfterFailure = false
        let app = XCUIApplication()
        app.launchArguments = ["-storeProbe", "-audioEPUB"]
        app.launch()
        func tap(_ id: String) {
            let b = app.buttons[id].firstMatch
            XCTAssertTrue(b.waitForExistence(timeout: 45), id)
            XCTAssertTrue(b.wait(for: \.isHittable, toEqual: true, timeout: 20), id)
            b.tap()
        }
        let ink = app.staticTexts["owned-ink-2"].firstMatch
        XCTAssertTrue(ink.waitForExistence(timeout: 75))
        XCTAssertTrue(ink.frame.intersects(app.frame))
        let original = ink.label
        XCTAssertFalse(original.isEmpty)
        tap("owned-tools")
        tap("listen-now")
        let play = app.buttons["lamp-play"].firstMatch
        let position = app.staticTexts["lamp-position"].firstMatch
        let line = app.staticTexts["lamp-line"].firstMatch
        XCTAssertTrue(play.waitForExistence(timeout: 40))
        XCTAssertTrue(position.wait(for: \.label, toEqual: "语音已中断，点击播放继续", timeout: 330))
        XCTAssertNotEqual(play.label, "暂停")
        XCTAssertTrue((position.value as? String)?.hasPrefix("第 3 页，第 1 句") == true)
        tap("lamp-play")
        XCTAssertTrue(play.wait(for: \.label, toEqual: "重读本页", timeout: 180))
        func completed() -> Bool {
            play.label == "重读本页" && (play.value as? String) == "本页 100%" &&
            position.label == "本页已读完" && (position.value as? String)?.hasPrefix("第 3 页，第 2 句") == true &&
            line.label == "傍晚的渔船回到安静的港湾，岸上的人们收起缆绳，沿着铺满落叶的小路走回温暖的家。"
        }
        XCTAssertTrue(completed(), "CANCEL_UI missing completion before settings")
        func settings() {
            tap("lamp-settings")
            tap("lamp-done")
            XCTAssertTrue(play.wait(for: \.isHittable, toEqual: true, timeout: 30))
        }
        settings()
        let retained = completed()
        print("CANCEL_UI reset=retained", retained)
        tap("lamp-play")
        XCTAssertTrue(play.wait(for: \.label, toEqual: "暂停", timeout: 12))
        let first = line.label == "清晨的小船沿着河岸慢慢前行，船上的孩子看着一群白鹭飞过石桥，远处的灯塔还亮着微弱的灯光。"
        settings()
        RunLoop.current.run(until: Date().addingTimeInterval(3))
        XCTAssertEqual(play.label, "朗读")
        XCTAssertTrue((position.value as? String)?.hasPrefix("第 3 页，") == true)
        tap("lamp-close")
        XCTAssertTrue(ink.waitForExistence(timeout: 15))
        XCTAssertEqual(ink.label, original)
        RunLoop.current.run(until: Date().addingTimeInterval(2))
        XCTAssertTrue(retained && first, "CANCEL_UI reset=missing completed state or first sentence")
    }
}
