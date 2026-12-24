import XCTest
#if HAS_XCUI_HINGE
import XCUIAutomation
#endif

// Fresh install, portrait, Duo closed first, then iPhone 17. Require Xcode,
// simulator SDK and booted iOS 27.3. After xcodegen and build-for-testing:
// python3 ci/record_citation.py xcodebuild test-without-building -project DuoReader.xcodeproj -scheme DuoReader -destination "platform=iOS Simulator,id=$DUO_UDID" -parallel-testing-enabled NO -derivedDataPath build -only-testing:DuoReaderUITests/ShelfAtlasTests/testFixedPageRoundTrip
// Export DUO_UDID and EXPECTED_MODEL first. Keep citation-proof/continuous.mp4
// per device and commit. Review the full take at 1x, log timestamps for each
// action, legibility, jumps and black frames. XCTest alone cannot certify it.
@MainActor
final class ShelfAtlasTests: XCTestCase {
    func testFixedPageRoundTrip() throws {
        try exerciseShelf(recordTurnOnly: false)
    }

    #if SHELF76
    // Only run through ci/record_shelf76.py on a fresh, closed Duo simulator.
    func testShelfNaturalOpen() throws {
        try runOnClosedDuo(reopenOnly: false, openingOnly: true)
    }

    // Fresh Duo only. This path never opens the book on the cover display.
    func testShelfInnerFirstOpen() throws {
        #if targetEnvironment(simulator) && HAS_XCUI_HINGE
        continueAfterFailure = false
        let device = XCUIDevice.shared
        let hinge = try XCTUnwrap(device.hinge, "需要原生 Duo 铰链")
        let app = XCUIApplication()
        let clock = ProcessInfo.processInfo
        func waitUntil(_ seconds: TimeInterval, _ ready: () -> Bool) -> Bool {
            let deadline = clock.systemUptime + seconds
            repeat {
                if ready() { return true }
                RunLoop.current.run(until: Date().addingTimeInterval(0.15))
            } while clock.systemUptime < deadline
            return false
        }
        func onInner() -> Bool {
            let frame = app.frame
            return app.state == .runningForeground && abs(hinge.angle - .pi) < 0.05
                && abs(min(frame.width, frame.height) - 669) <= 1
                && abs(max(frame.width, frame.height) - 951) <= 1
        }
        func tap(_ name: String) {
            let button = app.buttons[name]
            XCTAssertTrue(button.waitForExistence(timeout: 60), name)
            XCTAssertTrue(button.wait(for: \.isHittable, toEqual: true, timeout: 20), name)
            button.tap()
        }
        let directory = FileManager.default.urls(for: .documentDirectory, in: .userDomainMask)[0]
            .appendingPathComponent("shelf76-" + UUID().uuidString, isDirectory: true)
        try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: true)
        func signal(_ phase: String, clip: String = "13-inner-book") throws {
            let file = directory.appendingPathComponent(clip + "." + phase)
            let timestamp = Date().timeIntervalSince1970
            try Data(String(timestamp).utf8).write(to: file, options: .atomic)
            print("INNER-OPEN", clip, phase, timestamp, hinge.angle)
            if phase == "tap" { return }
            let ack = file.appendingPathExtension("ack")
            XCTAssertTrue(waitUntil(55) { FileManager.default.fileExists(atPath: ack.path) },
                          "内屏录制器未确认 \(phase)")
        }

        hinge.angle = .pi
        XCTAssertTrue(waitUntil(20) { abs(hinge.angle - .pi) < 0.05 }, "启动前未展开")
        print("INNER-OPEN before-launch", Date().timeIntervalSince1970, hinge.angle)
        app.launchArguments += ["-shelfAudit", "-openingTimelineAudit", "-hingeFeedback"]
        app.launch()
        let gate = app.buttons["enter-library"]
        XCTAssertTrue(waitUntil(25, onInner), "开屏未进入 Duo 内屏 \(app.frame)")
        let entry = "13-inner-gate"
        try signal("start", clip: entry)
        let found = gate.waitForExistence(timeout: 60)
        let hittable = found && gate.wait(for: \.isHittable, toEqual: true, timeout: 20)
        print("INNER-GATE", Date().timeIntervalSince1970, hinge.angle, app.frame,
              "found", found, "hittable", hittable, gate.exists ? gate.frame : .zero)
        guard hittable, onInner(), gate.isEnabled, !gate.frame.isEmpty else {
            try signal("end", clip: entry)
            XCTFail("内屏 enter-library 未就绪，未发出点击")
            return
        }
        // Let XCTest resolve the button's native hit point on the active display.
        try signal("tap", clip: entry)
        gate.tap()
        let dismissed = gate.waitForNonExistence(timeout: 95)
        print("INNER-GATE dismissed", dismissed, Date().timeIntervalSince1970, hinge.angle)
        try signal("end", clip: entry)
        XCTAssertTrue(dismissed, "已实点 enter-library，开屏未退场，请核对 threshold-tap")
        XCTAssertTrue(onInner(), "入馆后离开内屏")
        let book = app.buttons["volume-0"]
        let zone = app.buttons["zone-0"]
        XCTAssertTrue(book.waitForExistence(timeout: 60))
        if !zone.exists || !zone.isHittable { tap("library-categories") }
        tap("zone-0")
        XCTAssertTrue(waitUntil(25) { (zone.value as? String) == "已到馆" }, "文学馆未就绪")
        XCTAssertTrue(book.wait(for: \.isHittable, toEqual: true, timeout: 20))
        XCTAssertEqual(book.label, "雾港来信")
        XCTAssertTrue(onInner())
        try signal("start")
        XCTAssertTrue(onInner() && book.isHittable)
        XCTAssertEqual(book.label, "雾港来信")
        try signal("tap")
        book.tap()

        let controls = app.buttons["controls"]
        let pages = app.staticTexts.matching(NSPredicate(format: "identifier MATCHES %@", "^page-[0-9]+$"))
        let expected = [
            ("ink-0-0", "雾从港口漫进来的时候，灯塔的光一圈一圈扫过水面。林晚舟站在栈桥尽头，手里捏着一封迟到了三年的信。", true),
            ("ink-0-1", "信封上是她自己的字。收信的地址却是一座早已停用的灯塔。", true),
            ("ink-1-0", "雾港的最后一班渡船刚走，栈桥上只剩下替人看行李的老陈。", false)
        ]
        var last = "未出现阅读控件"
        func validSpread() -> Bool {
            guard onInner(), controls.exists, let raw = controls.value as? String else { return false }
            let ids = pages.allElementsBoundByIndex.map { $0.identifier }.sorted()
            last = "\(raw) ids=\(ids)"
            guard ids == ["page-1", "page-2"], controls.isHittable else { return false }
            let fields = raw.split(separator: " ")
            func token(_ key: String) -> String {
                let matches = fields.filter { $0.hasPrefix(key + "=") }
                return matches.count == 1 ? String(matches[0].dropFirst(key.count + 1)) : ""
            }
            guard token("source") == "api", token("status") == "open",
                  token("mode") == "book", token("anchor") == "1", token("pages") == "1,2",
                  token("axis") == "vertical", token("size") == "951x669",
                  let angle = Double(token("deg")), abs(angle - 180) <= 5,
                  let seam = Double(token("seam")), seam == 475.5 else { return false }
            // XCUI's app frame can be portrait. Text uses the verified reader viewport.
            let viewport = CGRect(x: 0, y: 0, width: 951, height: 669)
            for (id, text, left) in expected {
                let query = app.staticTexts.matching(identifier: id)
                guard query.count == 1 else { last += " 缺失或重复 \(id)"; return false }
                let item = query.firstMatch
                let frame = item.frame
                last += " \(id)=\(frame)"
                guard item.label == text, !frame.isEmpty, viewport.contains(frame),
                      left ? frame.maxX <= CGFloat(seam) : frame.minX >= CGFloat(seam)
                else { return false }
            }
            return app.staticTexts["page-1"].frame.midX < viewport.midX
                && app.staticTexts["page-2"].frame.midX > viewport.midX && onInner()
        }
        var consecutive = 0
        let stable = waitUntil(65) {
            consecutive = validSpread() ? consecutive + 1 : 0
            return consecutive == 2
        }
        print("INNER-OPEN result", Date().timeIntervalSince1970, hinge.angle, app.frame, last)
        guard stable else {
            let actual = pages.allElementsBoundByIndex.map { $0.identifier }
            let state = controls.exists ? controls.value as? String : nil
            XCTFail("内屏双页不稳定 \(actual) \(state ?? "无版式反馈") \(last)")
            return
        }
        try signal("end")
        XCTAssertTrue(onInner(), "录制结束前离开内屏")
        #else
        XCTFail("需要 HAS_XCUI_HINGE 和 Duo 模拟器")
        #endif
    }

    func testShelfTurn76() throws {
        try runOnClosedDuo(reopenOnly: false)
    }

    func testShelfPaperLandings() throws {
        try runOnClosedDuo(reopenOnly: false, paperLandings: true)
    }

    func testShelfPaperStack() throws {
        try runOnClosedDuo(reopenOnly: false, paperStack: true)
    }

    func testShelfReopenPage2() throws {
        try runOnClosedDuo(reopenOnly: true)
    }

    func testShelfColdReopenPage2() throws {
        try runOnClosedDuo(reopenOnly: true, coldStart: true)
    }

    func testShelfRibbonCloseup() throws {
        try runOnClosedDuo(reopenOnly: true, shelfRibbon: true)
    }

    func testShelfRibbonMaterialAudit() throws {
        try runOnClosedDuo(reopenOnly: true, shelfRibbon: true, ribbonDiagnostic: true)
    }

    // Use a fresh disposable Duo. Keep the hinge open through the final capture.
    func testShelfUnfoldPage2() throws {
        #if targetEnvironment(simulator) && HAS_XCUI_HINGE
        let hinge = try XCTUnwrap(XCUIDevice.shared.hinge, "Requires a native Duo hinge")
        hinge.angle = 0
        try exerciseShelf(recordTurnOnly: false, unfold: true)
        XCTAssertEqual(hinge.angle, .pi, accuracy: 0.05)
        #else
        XCTFail("Requires Duo simulator with HAS_XCUI_HINGE")
        #endif
    }

    func testShelfInnerAtlasPage2() throws {
        #if targetEnvironment(simulator) && HAS_XCUI_HINGE
        let hinge = try XCTUnwrap(XCUIDevice.shared.hinge)
        hinge.angle = 0
        try exerciseShelf(recordTurnOnly: false, unfold: true, innerAtlas: true)
        XCTAssertEqual(hinge.angle, .pi, accuracy: 0.05)
        #else
        XCTFail("Native Duo hinge required")
        #endif
    }

    // The setup unfold is not the tested action; record the return to the cover.
    func testShelfFoldPage2() throws {
        #if targetEnvironment(simulator) && HAS_XCUI_HINGE
        let hinge = try XCTUnwrap(XCUIDevice.shared.hinge, "Requires a native Duo hinge")
        hinge.angle = 0
        try exerciseShelf(recordTurnOnly: false, unfold: true, foldBack: true)
        XCTAssertEqual(hinge.angle, 0, accuracy: 0.05)
        #else
        XCTFail("Requires Duo simulator with HAS_XCUI_HINGE")
        #endif
    }

    // Native half-fold from a stable open book on a fresh disposable Duo.
    func testShelfHalfFoldPage2() throws {
        #if targetEnvironment(simulator) && HAS_XCUI_HINGE
        let hinge = try XCTUnwrap(XCUIDevice.shared.hinge, "Requires a native Duo hinge")
        hinge.angle = 0
        try exerciseShelf(recordTurnOnly: false, unfold: true, halfFold: true)
        XCTAssertEqual(hinge.angle, .pi / 2, accuracy: 0.05)
        #else
        XCTFail("Requires Duo simulator with HAS_XCUI_HINGE")
        #endif
    }

    private func runOnClosedDuo(reopenOnly: Bool, coldStart: Bool = false, shelfRibbon: Bool = false, ribbonDiagnostic: Bool = false,
                                openingOnly: Bool = false, paperLandings: Bool = false, paperStack: Bool = false) throws {
        #if targetEnvironment(simulator) && HAS_XCUI_HINGE
        let device = XCUIDevice.shared
        let hinge = try XCTUnwrap(device.hinge, "Duo hinge unavailable")
        let original = hinge.angle
        defer { hinge.angle = original }
        hinge.angle = 0
        try exerciseShelf(recordTurnOnly: !reopenOnly, reopenOnly: reopenOnly, coldStart: coldStart, shelfRibbon: shelfRibbon, ribbonDiagnostic: ribbonDiagnostic,
                          openingOnly: openingOnly, paperLandings: paperLandings, paperStack: paperStack)
        XCTAssertEqual(hinge.angle, 0, accuracy: 0.05)
        #else
        XCTFail("Requires Duo simulator with HAS_XCUI_HINGE")
        #endif
    }
    #endif

    private func exerciseShelf(recordTurnOnly: Bool, reopenOnly: Bool = false, unfold: Bool = false, foldBack: Bool = false, halfFold: Bool = false, coldStart: Bool = false, shelfRibbon: Bool = false, ribbonDiagnostic: Bool = false,
                               innerAtlas: Bool = false, openingOnly: Bool = false, paperLandings: Bool = false, paperStack: Bool = false) throws {
        // Runner sandbox only. No changes to the application under test.
        let folder = FileManager.default.urls(for: .documentDirectory, in: .userDomainMask)[0]
            .appendingPathComponent("shelf76-" + UUID().uuidString, isDirectory: true)
        func signal(_ name: String, _ phase: String) throws {
            if openingOnly && name != "02-book" { return }
            if (paperLandings || paperStack) && name != "03-turn76" { return }
            guard recordTurnOnly || (innerAtlas && name == "12-atlas-inner")
                    || (unfold && !innerAtlas && name == (halfFold ? "09-inner" : (foldBack ? "08-inner" : "07-inner")))
                    || (reopenOnly && !shelfRibbon && ["05-return", "06-reopen"].contains(name))
                    || (shelfRibbon && ["10-shelf-before", "11-shelf-after"].contains(name)) else { return }
            try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
            let path = folder.appendingPathComponent(name + "." + phase)
            try Data(String(Date().timeIntervalSince1970).utf8).write(to: path, options: .atomic)
            let ack = path.appendingPathExtension("ack")
            let limit = ProcessInfo.processInfo.systemUptime + 55
            while !FileManager.default.fileExists(atPath: ack.path) {
                guard ProcessInfo.processInfo.systemUptime < limit else {
                    throw NSError(domain: "Shelf76", code: 1, userInfo: [
                        NSLocalizedDescriptionKey: "Recorder timeout: \(name).\(phase)"
                    ])
                }
                RunLoop.current.run(until: Date().addingTimeInterval(0.1))
            }
            print("SHELF76 \(name) \(phase) \(Date().timeIntervalSince1970)")
        }
        continueAfterFailure = false
        let app = XCUIApplication()
        XCUIDevice.shared.orientation = .portrait
        app.launchArguments.append("-shelfAudit")
        if openingOnly { app.launchArguments.append("-openingTimelineAudit") }
        if !openingOnly { app.launchArguments.append("-turnAudit") }
        if ribbonDiagnostic { app.launchArguments.append("-ribbonMaterialAudit") }
        if unfold { app.launchArguments.append("-hingeFeedback") }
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
        if recordTurnOnly || reopenOnly || unfold {
            #if HAS_XCUI_HINGE
            let hinge = try XCTUnwrap(XCUIDevice.shared.hinge)
            XCTAssertEqual(hinge.angle, 0, accuracy: 0.05)
            #endif
            XCTAssertEqual(app.frame.width, 466, accuracy: 1)
            XCTAssertEqual(app.frame.height, 678, accuracy: 1)
        }
        try signal("01-enter", "start")
        // Same full-window entry gesture as ReadingModeVideoTests.listeningRoundTrip.
        app.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.5)).tap()
        XCTAssertTrue(cover.waitForNonExistence(timeout: 95), "开屏未退场")

        let controls = app.buttons["controls"]
        let first = app.staticTexts["page-1"]
        let second = app.staticTexts["page-2"]
        let ink = app.staticTexts["ink-1-0"]
        let sentence = "雾港的最后一班渡船刚走，栈桥上只剩下替人看行李的老陈。"

        func openBook() throws {
            XCTAssertEqual(app.state, .runningForeground)
            let book = app.buttons["volume-0"]
            XCTAssertTrue(book.waitForExistence(timeout: 60), "书架没有显示第一本书")
            XCTAssertEqual(book.label, "雾港来信", "书架顺序改变，不能替换测试书")
            if recordTurnOnly {
                XCTAssertTrue(book.wait(for: \.isHittable, toEqual: true, timeout: 20))
                try signal("01-enter", "end")
                try signal("02-book", "start")
            }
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

        if shelfRibbon || openingOnly {
            let volume = app.buttons["volume-0"]
            XCTAssertTrue(volume.waitForExistence(timeout: 60), "未进入可操作的书架")
            let gallery = app.buttons["zone-0"]
            if !gallery.exists || !gallery.isHittable { tap("library-categories") }
            tap("zone-0")
            let arrived = XCTNSPredicateExpectation(predicate: NSPredicate(format: "value == %@", "已到馆"),
                                                    object: gallery)
            XCTAssertEqual(XCTWaiter.wait(for: [arrived], timeout: 20), .completed, "文学书架近景未就绪")
            XCTAssertTrue(volume.wait(for: \.isHittable, toEqual: true, timeout: 20))
            XCTAssertEqual(volume.label, "雾港来信")
            try signal("10-shelf-before", "start")
            XCTAssertEqual(app.state, .runningForeground)
            try signal("10-shelf-before", "end")
        }

        try openBook()
        XCTAssertTrue(first.waitForExistence(timeout: 30), "需全新安装，从固定版第 1 页开始")
        XCTAssertFalse(second.exists, "当前为双页，请确认 Duo 已折叠且手机竖屏")
        XCTAssertTrue(app.frame.height > app.frame.width, "需要竖屏")
        if openingOnly {
            let paragraphs = [
                "雾从港口漫进来的时候，灯塔的光一圈一圈扫过水面。林晚舟站在栈桥尽头，手里捏着一封迟到了三年的信。",
                "信封上是她自己的字。收信的地址却是一座早已停用的灯塔。"
            ]
            for (index, text) in paragraphs.enumerated() {
                let query = app.staticTexts.matching(identifier: "ink-0-\(index)")
                let body = query.firstMatch
                XCTAssertTrue(body.waitForExistence(timeout: 20), "缺少第 1 页段落 \(index)")
                XCTAssertEqual(query.count, 1)
                XCTAssertEqual(body.label, text)
                XCTAssertFalse(body.frame.isEmpty)
                XCTAssertTrue(app.frame.contains(body.frame), "第 1 页段落超出外屏")
            }
            XCTAssertTrue(controls.wait(for: \.isHittable, toEqual: true, timeout: 20))
            XCTAssertEqual(app.state, .runningForeground)
            XCTAssertEqual(app.frame.width, 466, accuracy: 1)
            XCTAssertEqual(app.frame.height, 678, accuracy: 1)
            XCTAssertTrue(first.exists && !second.exists)
        }
        try signal("02-book", "end")
        if openingOnly { return }
        try signal("03-turn76", "start")
        let start = app.coordinate(withNormalizedOffset: CGVector(dx: 0.76, dy: 0.48))
        let end = app.coordinate(withNormalizedOffset: CGVector(dx: 0.12, dy: 0.48))
        if paperStack {
            func checkpoint(_ position: Int, previous: Int?) {
                let page = app.staticTexts["page-\(position)"]
                XCTAssertTrue(page.waitForExistence(timeout: 16), "Expected page \(position)")
                if let previous {
                    XCTAssertTrue(app.staticTexts["page-\(previous)"].waitForNonExistence(timeout: 10))
                }
                XCTAssertEqual(page.label, "\(position) / 12")
                XCTAssertTrue(app.staticTexts["ink-\(position - 1)-0"].exists)
                XCTAssertEqual(app.frame.width, 466, accuracy: 1)
                XCTAssertEqual(app.frame.height, 678, accuracy: 1)
                print("PAPER STACK \(position)/12 \(Date().timeIntervalSince1970)")
                RunLoop.current.run(until: Date().addingTimeInterval(1.2))
            }
            checkpoint(1, previous: nil)
            for position in 2...7 {
                start.press(forDuration: 0.15, thenDragTo: end,
                            withVelocity: .slow, thenHoldForDuration: 0.2)
                let nextPage = app.staticTexts["page-\(position)"]
                XCTAssertTrue(nextPage.waitForExistence(timeout: 16))
                XCTAssertTrue(app.staticTexts["page-\(position - 1)"].waitForNonExistence(timeout: 10))
                if position == 3 || position == 7 { checkpoint(position, previous: position - 1) }
            }
            let backStart = app.coordinate(withNormalizedOffset: CGVector(dx: 0.13, dy: 0.62))
            let backEnd = app.coordinate(withNormalizedOffset: CGVector(dx: 0.81, dy: 0.62))
            backStart.press(forDuration: 0.15, thenDragTo: backEnd,
                            withVelocity: .slow, thenHoldForDuration: 0.2)
            checkpoint(6, previous: 7)
            try signal("03-turn76", "end")
            return
        }
        start.press(forDuration: 0.15, thenDragTo: end, withVelocity: .slow, thenHoldForDuration: 0.2)
        verifyText("翻页后")
        if paperLandings {
            let shortStop = app.coordinate(withNormalizedOffset: CGVector(dx: 0.68, dy: 0.48))
            start.press(forDuration: 0.15, thenDragTo: shortStop,
                        withVelocity: .slow, thenHoldForDuration: 0.6)
            let third = app.staticTexts["page-3"]
            XCTAssertTrue(third.waitForNonExistence(timeout: 10), "短拖后不应停在第 3 页")
            verifyText("短拖回弹后")

            let nextStart = app.coordinate(withNormalizedOffset: CGVector(dx: 0.76, dy: 0.73))
            let nextEnd = app.coordinate(withNormalizedOffset: CGVector(dx: 0.12, dy: 0.73))
            nextStart.press(forDuration: 0.15, thenDragTo: nextEnd,
                            withVelocity: .slow, thenHoldForDuration: 0.2)
            XCTAssertTrue(third.waitForExistence(timeout: 20))
            XCTAssertTrue(second.waitForNonExistence(timeout: 10))
            XCTAssertTrue(app.staticTexts["ink-2-0"].wait(for: \.label,
                toEqual: "老陈指着栈桥下那道深色的水线。潮汐每天两次把海水送进旧邮局的院门，信箱只好搬到船上。",
                timeout: 15))

            let backStart = app.coordinate(withNormalizedOffset: CGVector(dx: 0.13, dy: 0.62))
            let backEnd = app.coordinate(withNormalizedOffset: CGVector(dx: 0.81, dy: 0.62))
            backStart.press(forDuration: 0.15, thenDragTo: backEnd,
                            withVelocity: .slow, thenHoldForDuration: 0.2)
            XCTAssertTrue(third.waitForNonExistence(timeout: 10))
            verifyText("回翻后")
            XCTAssertEqual(app.state, .runningForeground)
            XCTAssertEqual(app.frame.width, 466, accuracy: 1)
            XCTAssertEqual(app.frame.height, 678, accuracy: 1)
            try signal("03-turn76", "end")
            return
        }
        if recordTurnOnly {
            try signal("03-turn76", "end")
            return
        }

        #if targetEnvironment(simulator) && HAS_XCUI_HINGE
        if unfold {
            let hinge = try XCTUnwrap(XCUIDevice.shared.hinge)
            let leftInk = app.staticTexts["ink-0-0"]
            let leftText = "雾从港口漫进来的时候，灯塔的光一圈一圈扫过水面。林晚舟站在栈桥尽头，手里捏着一封迟到了三年的信。"
            let before = ink.label
            XCTAssertEqual(before, sentence)

            func matches(_ open: Bool, half: Bool = false) -> Bool {
                guard app.state == .runningForeground, controls.exists,
                      let value = controls.value as? String else { return false }
                let tokens = value.split(separator: " ")
                let fields = Set(tokens.map(String.init))
                let expected: Set<String> = [
                    "source=api", "mode=book", "anchor=2",
                    half ? "status=partial" : (open ? "status=open" : "status=closed"),
                    open ? "pages=1,2" : "pages=2"
                ]
                let vertical = fields.contains("axis=vertical")
                let horizontal = fields.contains("axis=horizontal")
                let validAxis = half ? (vertical != horizontal) : fields.contains(open ? "axis=vertical" : "axis=none")
                let expectedDegrees = half ? 90.0 : (open ? 180.0 : 0.0)
                let expectedAngle = half ? CGFloat.pi / 2 : (open ? CGFloat.pi : 0)
                guard expected.isSubset(of: fields), validAxis,
                      let deg = fields.first(where: { $0.hasPrefix("deg=") }),
                      let angle = Double(deg.dropFirst(4)), abs(angle - expectedDegrees) <= 5,
                      abs(hinge.angle - expectedAngle) < 0.05,
                      second.exists, ink.exists, ink.label == before else { return false }
                let frame = app.frame
                let right = ink.frame
                guard !right.isEmpty else { return false }
                if !open {
                    return frame.contains(right) && !first.exists && !leftInk.exists
                        && abs(frame.width - 466) <= 1 && abs(frame.height - 678) <= 1
                }
                // XCUI may report the panel in portrait while both text frames
                // use the reader's landscape coordinates. Check each separately.
                guard abs(min(frame.width, frame.height) - 669) <= 1,
                      abs(max(frame.width, frame.height) - 951) <= 1,
                      first.exists, leftInk.exists, leftInk.label == leftText else { return false }
                let sizes = tokens.filter { $0.hasPrefix("size=") }
                let seams = tokens.filter { $0.hasPrefix("seam=") }
                guard sizes.count == 1, seams.count == 1 else { return false }
                let dimensions = sizes[0].dropFirst(5).split(separator: "x", omittingEmptySubsequences: false)
                guard dimensions.count == 2, let width = Int(dimensions[0]), let height = Int(dimensions[1]),
                      half ? (min(width, height) == 669 && max(width, height) == 951)
                           : (width == 951 && height == 669),
                      let seam = Double(seams[0].dropFirst(5)), seam.isFinite else { return false }
                let logical = CGRect(x: 0, y: 0, width: CGFloat(width), height: CGFloat(height))
                let split = CGFloat(seam)
                let left = leftInk.frame
                guard !left.isEmpty, logical.contains(left), logical.contains(right) else { return false }
                if half && horizontal {
                    return abs(split - logical.midY) <= 1
                        && left.maxY <= split && right.minY >= split
                        && first.frame.midY < split && second.frame.midY > split
                }
                return abs(split - logical.midX) <= (half ? 1 : 0)
                    && left.maxX <= split && right.minX >= split
                    && first.frame.midX < split && second.frame.midX > split
            }

            func settled(_ open: Bool, half: Bool = false) -> Bool {
                let limit = ProcessInfo.processInfo.systemUptime + 35
                var consecutive = 0
                repeat {
                    consecutive = matches(open, half: half) ? consecutive + 1 : 0
                    if consecutive == 2 { return true }
                    RunLoop.current.run(until: Date().addingTimeInterval(0.2))
                } while ProcessInfo.processInfo.systemUptime < limit
                return false
            }

            func mark(_ phase: String) {
                let state = controls.exists ? controls.value as? String : nil
                print(halfFold ? "HALF" : (foldBack ? "FOLD" : "UNFOLD"), phase, Date().timeIntervalSince1970, hinge.angle, app.frame,
                      state ?? "no controls", first.exists, second.exists,
                      leftInk.exists ? leftInk.label : "-", ink.exists ? ink.label : "-")
                if leftInk.exists && ink.exists { print(halfFold ? "HALF ink" : (foldBack ? "FOLD ink" : "UNFOLD ink"), leftInk.frame, ink.frame) }
            }

            guard settled(false) else {
                mark("bad-cover")
                XCTFail("外屏第 2 页或原句不稳定")
                return
            }
            if innerAtlas {
                hinge.angle = .pi
                guard settled(true) else { XCTFail("展开后的原始双页未就绪"); return }
                let close = app.buttons["atlas-close"]
                let title = app.staticTexts["atlas-title"]
                let paragraphs = app.staticTexts.matching(identifier: "ink-1-0")
                let paragraph = paragraphs.firstMatch
                let leftBody = app.staticTexts.matching(NSPredicate(format: "identifier BEGINSWITH %@", "ink-0-"))
                let leftPane = CGRect(x: 0, y: 0, width: 475.5, height: 669)
                let rightPane = leftPane.offsetBy(dx: leftPane.width, dy: 0)

                func atlasMatches() -> Bool {
                    guard app.state == .runningForeground, abs(hinge.angle - .pi) < 0.05,
                          controls.exists, let state = controls.value as? String,
                          close.exists, close.isHittable, title.exists, title.label == "知识星图",
                          !first.exists, !leftInk.exists, leftBody.count == 0, second.exists,
                          paragraphs.count == 1, paragraph.label == before else { return false }
                    let fields = Set(state.split(separator: " ").map(String.init))
                    let required: Set<String> = ["source=api", "status=open", "deg=180", "mode=atlas",
                        "size=951x669", "axis=vertical", "anchor=2", "pages=2"]
                    guard required.isSubset(of: fields),
                          let token = fields.first(where: { $0.hasPrefix("seam=") }),
                          Double(token.dropFirst(5)) == 475.5 else { return false }
                    return [title.frame, close.frame].allSatisfy { !$0.isEmpty && leftPane.contains($0) }
                        && [second.frame, paragraph.frame].allSatisfy { !$0.isEmpty && rightPane.contains($0) }
                }

                try signal("12-atlas-inner", "start")
                print("ATLAS before", Date().timeIntervalSince1970, ink.frame)
                tap("controls")
                print("ATLAS open", Date().timeIntervalSince1970)
                tap("compare-atlas")
                guard close.waitForExistence(timeout: 15),
                      close.wait(for: \.isHittable, toEqual: true, timeout: 15) else {
                    try signal("12-atlas-inner", "end")
                    XCTFail("对照星图关闭按钮不可用")
                    return
                }
                let limit = ProcessInfo.processInfo.systemUptime + 12
                var count = 0
                repeat {
                    count = atlasMatches() ? count + 1 : 0
                    if count == 2 { break }
                    RunLoop.current.run(until: Date().addingTimeInterval(0.2))
                } while ProcessInfo.processInfo.systemUptime < limit
                print("ATLAS shown", Date().timeIntervalSince1970, controls.exists ? controls.value as? String ?? "-" : "-",
                      "leftInk", leftBody.count, "close", close.frame, "title", title.exists ? title.frame : .zero,
                      "page2", second.exists ? second.frame : .zero, "rightInkCount", paragraphs.count,
                      "ink", paragraph.exists ? paragraph.frame : .zero,
                      "sentence", paragraph.exists ? paragraph.label : "-")
                // Save closure evidence even if the open layout is reversed.
                print("ATLAS close", Date().timeIntervalSince1970)
                close.tap()
                let gone = close.waitForNonExistence(timeout: 15) && !title.exists
                let restored = settled(true)
                print("ATLAS after", Date().timeIntervalSince1970, gone, restored, ink.exists ? ink.frame : .zero)
                try signal("12-atlas-inner", "end")
                XCTAssertTrue(gone && restored && matches(true), "关闭后未恢复双页和第 2 页原句")
                XCTAssertEqual(count, 2, "打开时应左侧星图、无第 1 页正文，右侧第 2 页原句；检查 ATLAS shown 和原片")
                return
            }
            if halfFold {
                hinge.angle = .pi
                guard settled(true) else {
                    mark("bad-setup-inner")
                    XCTFail("半折前未到达稳定内屏双页")
                    return
                }
                try signal("09-inner", "start")
                mark("inner")
                print("HALF request", Date().timeIntervalSince1970)
                hinge.angle = .pi / 2
                print("HALF returned", Date().timeIntervalSince1970, hinge.angle)
                let partial = settled(true, half: true)
                mark(partial ? "partial" : "bad-partial")
                try signal("09-inner", "end")
                XCTAssertTrue(partial, "未确认原生 90° 半折与原句保留")
                XCTAssertTrue(matches(true, half: true), "录屏结束时半折状态已变化")
                return
            }
            if foldBack {
                hinge.angle = .pi
                guard settled(true) else {
                    mark("bad-setup-inner")
                    XCTFail("折回前未到达稳定内屏双页")
                    return
                }
                try signal("08-inner", "start")
                mark("inner")
                print("FOLD request", Date().timeIntervalSince1970)
                hinge.angle = 0
                print("FOLD returned", Date().timeIntervalSince1970, hinge.angle)
                let closed = settled(false)
                mark(closed ? "cover" : "bad-cover")
                try signal("08-inner", "end")
                XCTAssertTrue(closed, "折回后，外屏未稳定保留第 2 页原句")
                XCTAssertTrue(matches(false), "录屏结束时外屏状态已变化")
                return
            }
            try signal("07-inner", "start")
            mark("cover")
            print("UNFOLD request", Date().timeIntervalSince1970)
            hinge.angle = .pi
            print("UNFOLD returned", Date().timeIntervalSince1970, hinge.angle)
            let opened = settled(true)
            mark(opened ? "inner" : "bad-inner")
            try signal("07-inner", "end")
            XCTAssertTrue(opened, "内屏未稳定显示左页正文和右页原句，检查系统回调、版式及原片")
            XCTAssertTrue(matches(true), "录屏结束时已离开内屏原阅读位置")
            return
        }
        #endif

        if reopenOnly {
            let pageBefore = second.label
            let textBefore = ink.label
            XCTAssertEqual(app.state, .runningForeground)
            try signal(ribbonDiagnostic ? "11-shelf-after" : "05-return", "start")
            print("REOPEN_BEFORE", pageBefore, textBefore)
            tool("返回书架")
            XCTAssertTrue(controls.waitForNonExistence(timeout: 30), "阅读工具未退出")
            XCTAssertTrue(second.waitForNonExistence(timeout: 15), "第 2 页仍在前台")
            XCTAssertTrue(ink.waitForNonExistence(timeout: 15), "原正文未退场")
            let shelfBook = app.buttons["volume-0"]
            XCTAssertTrue(shelfBook.waitForExistence(timeout: 60), "未返回真实书架")
            XCTAssertTrue(shelfBook.wait(for: \.isHittable, toEqual: true, timeout: 30),
                          "书架书目仍不可点击")
            XCTAssertEqual(shelfBook.label, "雾港来信")
            XCTAssertEqual(app.state, .runningForeground)
            print("REOPEN_SHELF", shelfBook.label)
            if shelfRibbon {
                if !ribbonDiagnostic { try signal("11-shelf-after", "start") }
                XCTAssertTrue(shelfBook.isHittable)
                XCTAssertEqual(app.state, .runningForeground)
                try signal("11-shelf-after", "end")
                return
            }
            try signal("05-return", "end")

            try signal("06-reopen", "start")
            if coldStart {
                app.terminate()
                XCTAssertTrue(app.wait(for: .notRunning, timeout: 20), "App 进程没有退出")
                print("COLD stopped", Date().timeIntervalSince1970)
                app.launch()
                XCTAssertEqual(app.state, .runningForeground)
                print("COLD launched", Date().timeIntervalSince1970)
                XCTAssertTrue(cover.waitForExistence(timeout: 60), "没有进入新的开屏")
                app.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.5)).tap()
                XCTAssertTrue(cover.waitForNonExistence(timeout: 95), "新启动开屏未退场")
                XCTAssertEqual(app.frame.width, 466, accuracy: 1)
                XCTAssertEqual(app.frame.height, 678, accuracy: 1)
            }
            try openBook()
            verifyText("书架重开后")
            XCTAssertEqual(second.label, pageBefore)
            XCTAssertEqual(ink.label, textBefore)
            XCTAssertEqual(app.state, .runningForeground)
            print("REOPEN_AFTER", second.label, ink.label)
            try signal("06-reopen", "end")
            return
        }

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
        try openBook()
        verifyText("归架重开后")
    }
}
