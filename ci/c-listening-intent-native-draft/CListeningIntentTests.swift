import XCTest

@MainActor
final class CListeningIntentTests: XCTestCase {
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
            // exact unique actionable OrbitHarbor file below. A standalone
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
            #"^PocketOrbit(\.epub)?([,，\n].*)?$"#, #"^PocketOrbit(\.epub)?$"#))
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

    func testRealFilesEPUBPauseResumeAndBothExits() throws {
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
        let owned = reader.buttons["owned-潮汐回声"]
        ready(reader.buttons["collection-local"], "local")
        XCTAssertFalse(owned.exists)
        tap(reader.buttons["collection-local"], "local")
        XCTAssertTrue(reader.buttons["personal-close"].waitForNonExistence(timeout: 15),
                      "Inventory sheet did not dismiss before document selection")
        mark("inventory-dismissed")
        pick(reader, "reader", returned: owned)
        ready(reader.buttons["collection-local"], "inventory-restored")
        mark("inventory-restored")
        tap(owned, "c-owned-read")
        let first = "第01段潮汐回声：晨光照着石桥和木船，记录员沿着旧码头逐一核对标牌。远处的灯塔闪了一下，眼前的蓝色小旗在河风里轻轻摆动。这是合成阅读校验段01。"
        let original = reader.staticTexts["owned-ink-0"]
        func paper(_ stage: String) {
            ready(original, stage)
            XCTAssertEqual(original.label, first)
            XCTAssertTrue(reader.frame.intersects(original.frame))
            XCTAssertFalse(reader.buttons["lamp-close"].exists)
            mark(stage)
        }
        paper("c-original-before")
        func enterLamp(_ stage: String) {
            tap(reader.buttons["owned-tools"], stage + "-tools")
            tap(reader.buttons["listen-now"], stage + "-listen")
            ready(reader.buttons["lamp-play"], stage + "-lamp")
            let source = reader.staticTexts["lamp-source"]
            XCTAssertTrue(source.waitForExistence(timeout: 40))
            XCTAssertEqual(source.label, "朗读路径：系统语音（未使用录音）")
            let line = reader.staticTexts["lamp-line"]
            XCTAssertTrue(line.waitForExistence(timeout: 20))
            XCTAssertTrue(first.contains(line.label) && !line.label.isEmpty)
            let position = reader.staticTexts["lamp-position"]
            let heard = NSPredicate(format: "value CONTAINS %@", "已跟读")
            XCTAssertTrue(XCTWaiter.wait(for: [XCTNSPredicateExpectation(predicate: heard, object: position)], timeout: 40) == .completed,
                          "Actual system range callback was not observed")
            XCTAssertTrue(reader.buttons["lamp-play"].wait(for: \.label, toEqual: "暂停", timeout: 10))
            mark(stage + "-range-visible")
        }
        enterLamp("c-first")
        let play = reader.buttons["lamp-play"], position = reader.staticTexts["lamp-position"]
        tap(play, "c-pause")
        XCTAssertTrue(play.wait(for: \.label, toEqual: "朗读", timeout: 12))
        let frozenPosition = position.value as? String
        let frozenProgress = play.value as? String
        XCTAssertNotNil(frozenPosition); XCTAssertNotNil(frozenProgress)
        // Bounded paused-state observation, not a latency/audio assertion.
        for _ in 0..<6 {
            RunLoop.current.run(until: Date().addingTimeInterval(0.2))
            XCTAssertEqual(play.label, "朗读")
            XCTAssertEqual(position.value as? String, frozenPosition)
            XCTAssertEqual(play.value as? String, frozenProgress)
        }
        mark("c-pause-stable")
        tap(play, "c-resume")
        XCTAssertTrue(play.wait(for: \.label, toEqual: "暂停", timeout: 20))
        let resumedProgress = NSPredicate(format: "value != %@", frozenProgress ?? "")
        XCTAssertTrue(XCTWaiter.wait(for: [XCTNSPredicateExpectation(predicate: resumedProgress, object: play)], timeout: 40) == .completed)
        mark("c-resume-visible")
        tap(reader.buttons["lamp-close"], "c-direct-close")
        XCTAssertTrue(play.waitForNonExistence(timeout: 30))
        paper("c-original-after-close")
        enterLamp("c-second")
        tap(reader.buttons["lamp-settings"], "c-settings")
        tap(reader.buttons["listen-return"], "c-settings-return")
        XCTAssertTrue(play.waitForNonExistence(timeout: 30))
        paper("c-original-after-settings")
        try signal("02-import", "end")
    }
}
