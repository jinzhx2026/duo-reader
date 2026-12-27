import XCTest

@MainActor
final class E01ImportedAnnotationUITests: XCTestCase {
    private let local = ["On My iPhone", "我的 iPhone", "我的iPhone"]
    private func mark(_ stage: String) {
        print("D09", stage, Date().timeIntervalSince1970)
    }
    private func named(_ query: XCUIElementQuery, _ labels: [String]) -> XCUIElement {
        query.matching(NSPredicate(format: "label IN %@", labels as NSArray)).firstMatch
    }
    private func ready(_ item: XCUIElement, _ stage: String, timeout: TimeInterval = 25) {
        XCTAssertTrue(item.waitForExistence(timeout: timeout), stage)
        XCTAssertTrue(item.wait(for: \.isHittable, toEqual: true, timeout: 15), stage)
        XCTAssertTrue(item.isEnabled, stage)
    }
    private func tap(_ item: XCUIElement, _ stage: String) {
        ready(item, stage)
        mark(stage)
        item.tap()
    }
    private func hasNavigationTitle(_ host: XCUIApplication, _ labels: [String]) -> Bool {
        let bars = host.navigationBars
        let title = bars.matching(NSPredicate(format: "identifier IN %@ OR label IN %@",
                                               labels as NSArray, labels as NSArray)).firstMatch
        return title.exists || named(bars.staticTexts, labels).exists
    }

    // The actual 27.3 Duo remote Files modal can draw before its controls
    // enter the accessibility tree. Poll actionable semantic controls, not a
    // fixed delay or a coordinate. Do not treat Recents or Browse location
    // text as the real local root, and never infer a document selection.
    private func readerRoot(_ host: XCUIApplication, _ stage: String) -> Bool {
        let began = ProcessInfo.processInfo.systemUptime
        let hardDeadline = began + 225
        var deadline = began + 80
        var phase = "initial-load"
        var browsed = false
        var enteredLocation = false
        var beganFileWait = false
        var lastLocalTitle = false
        var lastForeignTitle = false
        var lastFileExists = false
        var lastLocationExists = false

        let items = document(host)
        let item = items.firstMatch
        let location = host.cells.matching(NSPredicate(
            format: "label BEGINSWITH %@ OR label BEGINSWITH %@ OR label BEGINSWITH %@",
            local[0], local[1], local[2])).firstMatch
        let locationButton = named(host.buttons, local)
        let browseLabels = ["Browse", "浏览"]
        let foreignLabels = browseLabels + ["Recents", "最近项目", "Shared", "共享"]
        let browse = named(host.buttons, browseLabels)
        let tab = named(host.tabBars.buttons, browseLabels)

        func actionable(_ element: XCUIElement) -> Bool {
            element.exists && element.isHittable && element.isEnabled
        }
        func withinDeadline() -> Bool {
            ProcessInfo.processInfo.systemUptime < min(deadline, hardDeadline)
        }

        while withinDeadline() {
            let localNavigation = hasNavigationTitle(host, local)
            let foreignNavigation = hasNavigationTitle(host, foreignLabels)
            let locationExists = location.exists || locationButton.exists
            // Static-text fallback is allowed only if no foreign navigation
            // title or location-row/control exists, and still requires the
            // exact unique actionable E01HarborLong file below. A standalone
            // "On My iPhone" location row is never evidence of the root.
            let localStatic = named(host.staticTexts, local).exists
            let localTitle = !foreignNavigation &&
                (localNavigation || (localStatic && !locationExists))
            let fileExists = localTitle && item.exists
            lastLocalTitle = localTitle
            lastForeignTitle = foreignNavigation
            lastFileExists = fileExists
            lastLocationExists = locationExists
            if fileExists {
                let matches = items.count
                guard matches == 1 else {
                    print("D09 picker hierarchy", stage, String(host.debugDescription.prefix(18_000)))
                    XCTFail(stage + "-duplicate-document: " + String(matches))
                    return false
                }
                if actionable(item) && withinDeadline() {
                    print("D09 picker root and exact file readiness", stage, phase,
                          ProcessInfo.processInfo.systemUptime - began)
                    mark(stage + "-root")
                    return true
                }
            }
            guard withinDeadline() else { break }

            // A real local navigation title grants one bounded file-loading
            // phase. Never navigate away from that title while it settles.
            if localNavigation && !foreignNavigation && !beganFileWait {
                beganFileWait = true
                phase = "local-file"
                deadline = ProcessInfo.processInfo.systemUptime + 60
                mark(stage + "-local-title")
            }

            // At most one actual location tap and one actual Browse tap.
            // Never use the generic descendants fallback for navigation.
            let mayNavigate = !localTitle
            if mayNavigate && !enteredLocation && actionable(location) && withinDeadline() {
                mark(stage + "-device")
                location.tap()
                enteredLocation = true
                phase = "location-transition"
                deadline = ProcessInfo.processInfo.systemUptime + 40
            } else if mayNavigate && !enteredLocation && actionable(locationButton) && withinDeadline() {
                mark(stage + "-location")
                locationButton.tap()
                enteredLocation = true
                phase = "location-transition"
                deadline = ProcessInfo.processInfo.systemUptime + 40
            } else if mayNavigate && !browsed && !enteredLocation {
                if actionable(tab) && withinDeadline() {
                    mark(stage + "-browse-tab")
                    tab.tap()
                    browsed = true
                    phase = "browse-transition"
                    deadline = ProcessInfo.processInfo.systemUptime + 45
                } else if actionable(browse) && withinDeadline() {
                    mark(stage + "-browse")
                    browse.tap()
                    browsed = true
                    phase = "browse-transition"
                    deadline = ProcessInfo.processInfo.systemUptime + 45
                }
            }
            if withinDeadline() {
                RunLoop.current.run(until: Date().addingTimeInterval(0.25))
            }
        }
        print("D09 picker hierarchy", stage, String(host.debugDescription.prefix(18_000)))
        print("D09 picker timeout", stage, phase, ProcessInfo.processInfo.systemUptime - began,
              "local-title", lastLocalTitle, "foreign-navigation", lastForeignTitle,
              "location-row", lastLocationExists, "exact-file", lastFileExists,
              "browsed", browsed, "entered-location", enteredLocation)
        XCTFail(stage + "-system-picker exact file not ready: " + phase)
        return false
    }

    // Donor export is intentionally different from import readiness: an
    // empty local directory is valid only with actual Save and root evidence.
    private func saveRoot(_ host: XCUIApplication) -> Bool {
        let began = ProcessInfo.processInfo.systemUptime
        let hard = began + 190
        var deadline = began + 80
        var browsed = false
        var enteredLocation = false
        var localWait = false
        let foreign = ["Browse", "浏览", "Recents", "最近项目", "Shared", "共享"]
        let empty = ["On My iPhone is Empty", "“我的 iPhone”为空", "我的 iPhone 为空"]
        let location = host.cells.matching(NSPredicate(
            format: "label BEGINSWITH %@ OR label BEGINSWITH %@ OR label BEGINSWITH %@",
            local[0], local[1], local[2])).firstMatch
        let locationButton = named(host.buttons, local)
        let tab = named(host.tabBars.buttons, ["Browse", "浏览"])
        let browse = named(host.buttons, ["Browse", "浏览"])
        let save = named(host.buttons, ["Save", "存储", "保存"])
        func active(_ item: XCUIElement) -> Bool {
            item.exists && item.isHittable && item.isEnabled
        }
        while ProcessInfo.processInfo.systemUptime < min(hard, deadline) {
            let localNav = hasNavigationTitle(host, local)
            let foreignNav = hasNavigationTitle(host, foreign)
            let locationHere = location.exists || locationButton.exists
            // A location row named On My iPhone is NOT a local root.
            // The genuine empty-state text is a separate fallback for export.
            let localTitle = !foreignNav &&
                (localNav || (named(host.staticTexts, empty).exists && !locationHere))
            if localTitle && active(save) {
                guard !document(host).firstMatch.exists else {
                    XCTFail("save-root refusal: existing exact source")
                    return false
                }
                mark("save-root")
                return true
            }
            if localTitle && !localWait {
                localWait = true
                deadline = ProcessInfo.processInfo.systemUptime + 45
            }
            if !localTitle && !enteredLocation && active(location) {
                tap(location, "save-device")
                enteredLocation = true
                deadline = ProcessInfo.processInfo.systemUptime + 40
            } else if !localTitle && !enteredLocation && active(locationButton) {
                tap(locationButton, "save-location")
                enteredLocation = true
                deadline = ProcessInfo.processInfo.systemUptime + 40
            } else if !localTitle && !browsed && !enteredLocation {
                if active(tab) {
                    tap(tab, "save-browse-tab")
                    browsed = true
                    deadline = ProcessInfo.processInfo.systemUptime + 45
                } else if active(browse) {
                    tap(browse, "save-browse")
                    browsed = true
                    deadline = ProcessInfo.processInfo.systemUptime + 45
                }
            }
            RunLoop.current.run(until: Date().addingTimeInterval(0.25))
        }
        print("D09 save-root hierarchy", String(host.debugDescription.prefix(18000)))
        XCTFail("save-root actionable empty/local export directory not ready")
        return false
    }

    private func document(_ host: XCUIApplication) -> XCUIElementQuery {
        // Exact basename, optional hidden extension and VoiceOver metadata.
        host.cells.matching(NSPredicate(format: "label MATCHES %@ OR identifier MATCHES %@",
            #"^E01HarborLong(\.txt)?([,，\n].*)?$"#, #"^E01HarborLong(\.txt)?$"#))
    }
    private func pick(_ host: XCUIApplication, _ stage: String, returned: XCUIElement) {
        guard readerRoot(host, stage) else { return }
        let items = document(host)
        let item = items.firstMatch
        ready(item, stage + "-document")
        XCTAssertEqual(items.count, 1, "Duplicate file candidates")
        mark(stage + "-select")
        item.tap()
        if !returned.waitForExistence(timeout: 3) && item.exists {
            let confirm = named(host.buttons, ["Open", "打开", "Add", "添加", "Done", "完成"])
            if confirm.exists && confirm.isHittable && confirm.identifier != "personal-close" {
                tap(confirm, stage + "-confirm")
            }
        }
        XCTAssertTrue(returned.waitForExistence(timeout: 45), stage + "-no-return")
        XCTAssertTrue(item.waitForNonExistence(timeout: 10), stage + "-picker-still-open")
        mark(stage + "-returned")
    }

    private let texts = ["海风掠过岸边，渔船在清晨靠泊。海风掠过岸边，渔船在清晨靠泊。海风掠过岸边，渔船在清晨靠泊。海风掠过岸边，渔船在清晨靠泊。海风掠过岸边，渔船在清晨靠泊。海风掠过岸边，渔船在清晨靠泊。海风掠过岸边，渔船在清晨靠泊。",
        "灯塔记录每一阵潮汐，石阶通往旧港。灯塔记录每一阵潮汐，石阶通往旧港。灯塔记录每一阵潮汐，石阶通往旧港。灯塔记录每一阵潮汐，石阶通往旧港。灯塔记录每一阵潮汐，石阶通往旧港。灯塔记录每一阵潮汐，石阶通往旧港。灯塔记录每一阵潮汐，石阶通往旧港。灯塔记录每一阵潮汐，石阶通往旧港。灯塔记录每一阵潮汐，石阶通往旧港。灯塔记录每一阵潮汐，石阶通往旧港。灯塔记录每一阵潮汐，石阶通往旧港。灯塔记录每一阵潮汐，石阶通往旧港。灯塔记录每一阵潮汐，石阶通往旧港。灯塔记录每一阵潮汐，石阶通往旧港。灯塔记录每一阵潮汐，石阶通往旧港。灯塔记录每一阵潮汐，石阶通往旧港。灯塔记录每一阵潮汐，石阶通往旧港。灯塔记录每一阵潮汐，石阶通往旧港。灯塔记录每一阵潮汐，石阶通往旧港。灯塔记录每一阵潮汐，石阶通往旧港。",
        "远处白帆穿过浅蓝海面，岸上的人慢慢回家。远处白帆穿过浅蓝海面，岸上的人慢慢回家。远处白帆穿过浅蓝海面，岸上的人慢慢回家。远处白帆穿过浅蓝海面，岸上的人慢慢回家。远处白帆穿过浅蓝海面，岸上的人慢慢回家。远处白帆穿过浅蓝海面，岸上的人慢慢回家。远处白帆穿过浅蓝海面，岸上的人慢慢回家。远处白帆穿过浅蓝海面，岸上的人慢慢回家。远处白帆穿过浅蓝海面，岸上的人慢慢回家。"]
    private let message = "E01 exact second paragraph note"
    private struct Pair: Equatable {
        var viewport: CGRect
        var earlier: CGRect
        var target: CGRect
    }

    private func pair(_ reader: XCUIApplication) -> Pair? {
        let a = reader.staticTexts.matching(identifier: "owned-ink-0")
        let b = reader.staticTexts.matching(identifier: "owned-ink-1")
        guard a.count == 1, b.count == 1, a.firstMatch.label == texts[0],
              b.firstMatch.label == texts[1] else { return nil }
        let earlier = a.firstMatch.frame, target = b.firstMatch.frame
        let candidates = reader.scrollViews.allElementsBoundByIndex.filter {
            $0.exists && $0.isHittable && !$0.frame.intersection(earlier).isEmpty &&
                !$0.frame.intersection(target).isEmpty
        }
        guard candidates.count == 1 else { return nil }
        let viewport = candidates[0].frame.intersection(reader.frame)
        let av = viewport.intersection(earlier), bv = viewport.intersection(target)
        guard !viewport.isEmpty, av.height >= 32, bv.height >= 64, bv.width >= 44,
              earlier.maxY <= target.minY + 1 else { return nil }
        return Pair(viewport: viewport, earlier: earlier, target: target)
    }

    private func rectClose(_ a: CGRect, _ b: CGRect) -> Bool {
        abs(a.minX - b.minX) <= 1 && abs(a.minY - b.minY) <= 1 &&
        abs(a.width - b.width) <= 1 && abs(a.height - b.height) <= 1
    }

    private func settledPair(_ reader: XCUIApplication, timeout: TimeInterval = 15) -> Pair? {
        let deadline = ProcessInfo.processInfo.systemUptime + timeout
        var old: Pair?, samples = 0
        repeat {
            if let next = pair(reader) {
                if let previous = old, rectClose(previous.viewport, next.viewport),
                   rectClose(previous.earlier, next.earlier), rectClose(previous.target, next.target) {
                    samples += 1
                    if samples >= 3 { return next }
                } else { samples = 1 }
                old = next
            } else { old = nil; samples = 0 }
            RunLoop.current.run(until: Date().addingTimeInterval(0.25))
        } while ProcessInfo.processInfo.systemUptime < deadline
        return nil
    }

    private func coordinate(_ reader: XCUIApplication, _ point: CGPoint) -> XCUICoordinate {
        XCTAssertTrue(reader.frame.contains(point))
        return reader.coordinate(withNormalizedOffset: CGVector(dx: 0, dy: 0))
            .withOffset(CGVector(dx: point.x - reader.frame.minX, dy: point.y - reader.frame.minY))
    }

    private func targetPoint(_ pair: Pair) -> CGPoint {
        // Do not doubleTap the XCUI element center: only its displayed intersection.
        // Stay above the bottom system/footer controls and outside the earlier row.
        let visible = pair.target.intersection(pair.viewport)
        let p = CGPoint(x: visible.midX, y: visible.minY + min(48, visible.height / 2))
        XCTAssertTrue(visible.insetBy(dx: 12, dy: 12).contains(p))
        XCTAssertFalse(pair.earlier.contains(p))
        return p
    }

    private func emitGeometry(_ stage: String, _ pair: Pair, _ point: CGPoint) throws {
        func array(_ r: CGRect) -> [Double] {
            [Double(r.minX), Double(r.minY), Double(r.width), Double(r.height)]
        }
        let row: [String: Any] = ["stage": stage, "epoch": Date().timeIntervalSince1970,
            "viewport": array(pair.viewport), "earlier": array(pair.earlier),
            "target": array(pair.target), "point": [Double(point.x), Double(point.y)],
            "index": 1, "earlierIndex": 0]
        let bytes = try JSONSerialization.data(withJSONObject: row, options: [.sortedKeys])
        print("E01_GEOMETRY", String(decoding: bytes, as: UTF8.self))
    }

    private func noEditor(_ reader: XCUIApplication, seconds: TimeInterval = 2) {
        let editor = reader.textViews["note-text"]
        let title = reader.navigationBars["我的笔记"]
        let deadline = ProcessInfo.processInfo.systemUptime + seconds
        repeat {
            XCTAssertFalse(editor.exists)
            XCTAssertFalse(title.exists)
            RunLoop.current.run(until: Date().addingTimeInterval(0.2))
        } while ProcessInfo.processInfo.systemUptime < deadline
    }

    private func assertEditor(_ reader: XCUIApplication, expected: String?) {
        let editor = reader.textViews["note-text"]
        ready(editor, "e01-editor")
        XCTAssertTrue(reader.navigationBars["我的笔记"].exists)
        let heading = reader.staticTexts.matching(NSPredicate(format:
            "label CONTAINS %@ AND label CONTAINS %@", "《E01HarborLong》", "第 2 段"))
        let wrong = reader.staticTexts.matching(NSPredicate(format:
            "label CONTAINS %@ AND label CONTAINS %@", "《E01HarborLong》", "第 1 段"))
        let fullQuote = reader.staticTexts.matching(NSPredicate(format: "label == %@", texts[1]))
        let visibleHeading = heading.allElementsBoundByIndex.filter { $0.exists && $0.isHittable }
        let visibleQuote = fullQuote.allElementsBoundByIndex.filter { $0.exists && $0.isHittable }
        XCTAssertEqual(visibleHeading.count, 1)
        XCTAssertEqual(visibleQuote.count, 1)
        XCTAssertFalse(wrong.allElementsBoundByIndex.contains { $0.exists && $0.isHittable })
        if let expected { XCTAssertEqual(editor.value as? String, expected) }
    }

    func testActualFilesLongParagraphExactDoubleTap() throws {
        continueAfterFailure = false
        let dir = FileManager.default.urls(for: .documentDirectory, in: .userDomainMask)[0]
            .appendingPathComponent("phone-layout-" + UUID().uuidString, isDirectory: true)
        try FileManager.default.createDirectory(at: dir, withIntermediateDirectories: true)
        func signal(_ clip: String, _ phase: String) throws {
            let file = dir.appendingPathComponent(clip + "." + phase)
            try Data(String(Date().timeIntervalSince1970).utf8).write(to: file, options: .atomic)
            let limit = ProcessInfo.processInfo.systemUptime + 55
            while !FileManager.default.fileExists(atPath: file.appendingPathExtension("ack").path) {
                if ProcessInfo.processInfo.systemUptime > limit { throw NSError(domain: "D09Recorder", code: 1) }
                RunLoop.current.run(until: Date().addingTimeInterval(0.1))
            }
        }
        XCUIDevice.shared.orientation = .portrait
        let donor = XCUIApplication(bundleIdentifier: "com.jin.orbitcourier")
        donor.launch()
        ready(donor.buttons["courier-export"], "donor")
        try signal("01-export", "start")
        tap(donor.buttons["courier-export"], "export")
        guard saveRoot(donor) else { return }
        XCTAssertFalse(document(donor).firstMatch.exists, "Refuse overwrite")
        tap(named(donor.buttons, ["Save", "存储", "保存"]), "save")
        let saved = named(donor.staticTexts, ["saved"])
        XCTAssertTrue(saved.waitForExistence(timeout: 25), "Missing export callback")
        // Product selection and exact catalog bytes are checked separately.
        try signal("01-export", "end")

        let reader = XCUIApplication()
        XCUIDevice.shared.orientation = .portrait
        try signal("02-import", "start")
        reader.launch()
        let gate = reader.buttons["enter-library"]
        XCTAssertTrue(gate.waitForExistence(timeout: 60))
        mark("enter")
        reader.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.5)).tap()
        XCTAssertTrue(gate.waitForNonExistence(timeout: 95))
        XCTAssertEqual(reader.state, .runningForeground)
        ready(reader.buttons["volume-0"], "first-book", timeout: 60)
        tap(reader.buttons["personal-shelf"], "inventory")
        ready(reader.buttons["personal-close"], "inventory-open")
        let owned = reader.buttons["owned-E01HarborLong"]
        ready(reader.buttons["collection-local"], "local")
        XCTAssertFalse(owned.exists)
        tap(reader.buttons["collection-local"], "local")
        XCTAssertTrue(reader.buttons["personal-close"].waitForNonExistence(timeout: 15),
                      "Inventory sheet did not dismiss before document selection")
        mark("inventory-dismissed")
        pick(reader, "reader", returned: owned)
        ready(reader.buttons["collection-local"], "inventory-restored")
        mark("inventory-restored")
        tap(owned, "read")
        XCTAssertEqual(texts.map(\.count), [105, 340, 180])
        let initial = try XCTUnwrap(settledPair(reader, timeout: 45), "Both actual rows must be visible")
        let point = targetPoint(initial)
        try emitGeometry("before-long-press", initial, point)
        coordinate(reader, point).press(forDuration: 0.7)
        ready(reader.buttons["owned-close"], "e01-long-press-tools")
        mark("e01-long-press-tools")
        noEditor(reader)
        mark("e01-long-press-no-editor")

        // Actual long-press overlay currently exists. Touch the same text
        // coordinate behind it; either normal overlay dismissal or retention
        // is allowed, but a note editor must never appear for this gesture.
        XCTAssertTrue(reader.buttons["owned-close"].isHittable)
        coordinate(reader, point).doubleTap()
        noEditor(reader)
        mark("e01-overlay-double-tap-no-editor")
        if reader.buttons["owned-close"].exists {
            tap(named(reader.buttons, ["收起"]), "e01-dismiss-tools")
        }
        ready(reader.buttons["owned-tools"], "e01-tools-dismissed")
        let before = try XCTUnwrap(settledPair(reader))
        let dragStart = targetPoint(before)
        let earlierVisible = before.earlier.intersection(before.viewport).height
        let delta = min(80, min(earlierVisible - 40, dragStart.y - before.viewport.minY - 35))
        XCTAssertGreaterThanOrEqual(delta, 40, "Actual drag room unavailable")
        let dragEnd = CGPoint(x: dragStart.x, y: dragStart.y - delta)
        XCTAssertTrue(before.viewport.contains(dragEnd))
        try emitGeometry("before-scroll", before, dragStart)
        coordinate(reader, dragStart).press(forDuration: 0.05, thenDragTo: coordinate(reader, dragEnd),
            withVelocity: .slow, thenHoldForDuration: 0.15)
        noEditor(reader)
        let moved = try XCTUnwrap(settledPair(reader), "Both rows must remain after measured scroll")
        XCTAssertGreaterThan(before.target.minY - moved.target.minY, 12, "Actual target must move up after drag")
        try emitGeometry("after-scroll", moved, targetPoint(moved))
        XCTAssertTrue(reader.buttons["owned-tools"].exists, "Real drag must not expose long-press tools")
        mark("e01-scroll-no-editor")

        // Use actual settled geometry even when the first row remains visible.
        // Do not imply an active scroll callback or unclipped offscreen center.
        let actual = try XCTUnwrap(settledPair(reader))
        let actualPoint = targetPoint(actual)
        try emitGeometry("before-note", actual, actualPoint)
        coordinate(reader, actualPoint).doubleTap()
        assertEditor(reader, expected: nil)
        mark("e01-exact-note-open")
        let editor = reader.textViews["note-text"]
        tap(editor, "e01-note-type")
        editor.typeText(message)
        XCTAssertEqual(editor.value as? String, message)
        tap(reader.buttons["note-save"], "e01-note-save")
        XCTAssertTrue(editor.waitForNonExistence(timeout: 20))
        let reopened = try XCTUnwrap(settledPair(reader))
        let reopenPoint = targetPoint(reopened)
        try emitGeometry("before-reopen", reopened, reopenPoint)
        coordinate(reader, reopenPoint).doubleTap()
        assertEditor(reader, expected: message)
        mark("e01-exact-note-reopened")
        tap(named(reader.buttons, ["取消", "Cancel"]), "e01-note-close")
        XCTAssertTrue(editor.waitForNonExistence(timeout: 20))
        let returned = try XCTUnwrap(settledPair(reader))
        try emitGeometry("returned", returned, targetPoint(returned))
        mark("e01-note-returned")
        try signal("02-import", "end")
    }
}
