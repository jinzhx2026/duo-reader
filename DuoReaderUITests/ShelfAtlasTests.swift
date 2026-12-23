import XCTest

// Fresh install, portrait, Duo closed first, then iPhone 17. Require Xcode,
// simulator SDK and booted iOS 27.3. After xcodegen and build-for-testing:
// python3 ci/record_citation.py xcodebuild test-without-building -project DuoReader.xcodeproj -scheme DuoReader -destination "platform=iOS Simulator,id=$DUO_UDID" -parallel-testing-enabled NO -derivedDataPath build -only-testing:DuoReaderUITests/ShelfAtlasTests/testFixedPageRoundTrip
// Export DUO_UDID and EXPECTED_MODEL first. Keep citation-proof/continuous.mp4
// per device and commit. Review the full take at 1x, log timestamps for each
// action, legibility, jumps and black frames. XCTest alone cannot certify it.
@MainActor
final class ShelfAtlasTests: XCTestCase {
    func testFixedPageRoundTrip() throws {
        continueAfterFailure = false
        let app = XCUIApplication()
        XCUIDevice.shared.orientation = .portrait
        app.launchArguments.append("-shelfAudit")
        app.launchArguments.append("-turnAudit")
        app.launch()

        func tap(_ id: String) {
            let button = app.buttons[id]
            XCTAssertTrue(button.waitForExistence(timeout: 60), "找不到按钮 \(id)")
            XCTAssertTrue(button.wait(for: \.isHittable, toEqual: true, timeout: 20),
                          "按钮不可点击 \(id) \(button.frame)")
            button.tap()
        }

        let cover = app.buttons["enter-library"]
        XCTAssertTrue(cover.waitForExistence(timeout: 60), "未进入书馆开屏")
        XCTAssertEqual(app.state, .runningForeground)
        // Same full-window entry gesture as ReadingModeVideoTests.listeningRoundTrip.
        app.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.5)).tap()
        XCTAssertTrue(cover.waitForNonExistence(timeout: 95), "开屏未退场")

        let controls = app.buttons["controls"]
        let first = app.staticTexts["page-1"]
        let second = app.staticTexts["page-2"]
        let ink = app.staticTexts["ink-1-0"]
        let sentence = "雾港的最后一班渡船刚走，栈桥上只剩下替人看行李的老陈。"

        func openBook() {
            XCTAssertEqual(app.state, .runningForeground)
            let book = app.buttons["volume-0"]
            XCTAssertTrue(book.waitForExistence(timeout: 60), "书架没有显示第一本书")
            XCTAssertEqual(book.label, "雾港来信", "书架顺序改变，不能替换测试书")
            tap("volume-0")
            XCTAssertTrue(controls.waitForExistence(timeout: 60), "固定版阅读页未出现")
        }

        func verifyText(_ stage: String) {
            XCTAssertTrue(second.waitForExistence(timeout: 30), "\(stage) 第 2 页未出现")
            XCTAssertTrue(first.waitForNonExistence(timeout: 10), "\(stage) 未恢复单页")
            XCTAssertTrue(ink.waitForExistence(timeout: 20), "\(stage) 无可查询的 ink-1-0")
            XCTAssertTrue(ink.wait(for: \.label, toEqual: sentence, timeout: 10),
                          "\(stage) 第二页首段不匹配：\(ink.label)")
            XCTAssertFalse(ink.frame.isEmpty, stage)
            XCTAssertTrue(app.frame.contains(ink.frame), "\(stage) 首段超出窗口")
            print("SHELF ATLAS", stage, second.label, ink.frame)
        }

        func tool(_ id: String) {
            if !app.buttons[id].exists {
                app.coordinate(withNormalizedOffset: CGVector(dx: 0.42, dy: 0.5))
                    .press(forDuration: 0.7)
                XCTAssertTrue(app.buttons["listen-now"].waitForExistence(timeout: 15),
                              "长按未显示阅读工具：\(id)")
            }
            tap(id)
        }

        openBook()
        XCTAssertTrue(first.waitForExistence(timeout: 30), "需全新安装，从固定版第 1 页开始")
        XCTAssertFalse(second.exists, "当前为双页，请确认 Duo 已折叠且手机竖屏")
        XCTAssertTrue(app.frame.height > app.frame.width, "需要竖屏")
        let start = app.coordinate(withNormalizedOffset: CGVector(dx: 0.85, dy: 0.48))
        let end = app.coordinate(withNormalizedOffset: CGVector(dx: 0.12, dy: 0.48))
        start.press(forDuration: 0.15, thenDragTo: end, withVelocity: .slow, thenHoldForDuration: 0.2)
        verifyText("翻页后")

        tool("reading-appearance")
        let font = app.buttons["desk-font"]
        XCTAssertTrue(font.waitForExistence(timeout: 15), "字号按钮未出现")
        let old = try XCTUnwrap(font.value as? String, "字号没有暴露字符串值")
        XCTAssertEqual(old, "20", "需要默认字号 20 磅")
        tap("desk-font")
        let updated = XCTNSPredicateExpectation(predicate: NSPredicate(format: "value == %@", "22"),
                                                object: font)
        XCTAssertEqual(XCTWaiter.wait(for: [updated], timeout: 15), .completed,
                       "字号未变为 22 磅：\(String(describing: font.value))")
        tap("appearance-done")
        XCTAssertTrue(app.buttons["appearance-done"].waitForNonExistence(timeout: 15),
                      "阅读设置未关闭")
        verifyText("字号调整后")

        tool("星图")
        tap("atlas-close")
        XCTAssertTrue(app.buttons["atlas-close"].waitForNonExistence(timeout: 20),
                      "星图未关闭")
        verifyText("星图关闭后")
        tool("返回书架")
        XCTAssertTrue(controls.waitForNonExistence(timeout: 30), "阅读页未退出")
        openBook()
        verifyText("归架重开后")
    }
}
