import XCTest

@MainActor
final class NativeShareTests: XCTestCase {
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
    private func atRoot(_ host: XCUIApplication, timeout: TimeInterval) -> Bool {
        let bars = host.navigationBars
        let title = bars.matching(NSPredicate(format: "identifier IN %@ OR label IN %@",
                                              local as NSArray, local as NSArray)).firstMatch
        // The iOS 27.3 remote export sheet can surface its title and empty-state
        // message as static text without exposing a NavigationBar in the host.
        let labels = named(host.staticTexts, local + [
            "On My iPhone is Empty", "“我的 iPhone”为空", "我的 iPhone 为空"
        ])
        let deadline = ProcessInfo.processInfo.systemUptime + timeout
        repeat {
            if title.exists || named(bars.staticTexts, local).exists || labels.exists { return true }
            RunLoop.current.run(until: Date().addingTimeInterval(0.25))
        } while ProcessInfo.processInfo.systemUptime < deadline
        return false
    }
    private func root(_ host: XCUIApplication, _ stage: String) {
        // Allow the system export sheet to finish loading before navigating.
        if !atRoot(host, timeout: stage == "save" ? 18 : 5) {
            let location = host.cells.matching(NSPredicate(
                format: "label BEGINSWITH %@ OR label BEGINSWITH %@ OR label BEGINSWITH %@",
                local[0], local[1], local[2])).firstMatch
            if !location.exists {
                let browse = named(host.buttons, ["Browse", "浏览"])
                let tab = named(host.tabBars.buttons, ["Browse", "浏览"])
                if tab.exists && tab.isHittable { tap(tab, stage + "-browse-tab") }
                else if browse.exists && browse.isHittable { tap(browse, stage + "-browse") }
                else {
                    print("D09 picker hierarchy", stage, String(host.debugDescription.prefix(18_000)))
                    XCTFail(stage + "-system-picker controls inaccessible")
                    return
                }
            }
            if !atRoot(host, timeout: 1) {
                if location.waitForExistence(timeout: 4) { tap(location, stage + "-device") }
                else { tap(named(host.descendants(matching: .any), local), stage + "-location") }
            }
        }
        XCTAssertTrue(atRoot(host, timeout: 12), stage + " missing local root title")
        mark(stage + "-root")
    }
    private func document(_ host: XCUIApplication) -> XCUIElementQuery {
        // Exact basename, optional hidden extension and VoiceOver metadata.
        host.cells.matching(NSPredicate(format: "label MATCHES %@ OR identifier MATCHES %@",
            #"^OrbitHarbor(\.txt)?([,，\n].*)?$"#, #"^OrbitHarbor(\.txt)?$"#))
    }
    private func actionable(_ query: XCUIElementQuery, _ labels: [String]) -> XCUIElement? {
        let match = named(query, labels)
        return match.exists && match.isHittable && match.isEnabled ? match : nil
    }

    private func showShareSheet(_ files: XCUIApplication) {
        root(files, "files")
        let candidates = document(files)
        let item = candidates.firstMatch
        ready(item, "share-file")
        XCTAssertEqual(candidates.count, 1)
        mark("share-file")
        item.press(forDuration: 1.2)
        // Files' actual contextual menu, no coordinates or deep links.
        let labels = ["Share", "共享", "分享", "Share…", "共享…"]
        let share = named(files.descendants(matching: .any), labels)
        XCTAssertTrue(share.waitForExistence(timeout: 18), "Files Share menu")
        tap(share, "share-sheet")
    }

    private func chooseExtension(_ files: XCUIApplication) {
        let appNames = ["知树阅读", "DuoReader"]
        let choice = named(files.descendants(matching: .any), appNames)
        if !(choice.exists && choice.isHittable) {
            // The system horizontal applications strip may expose More first.
            let moreLabels = ["More", "更多"]
            if let more = actionable(files.buttons, moreLabels) {
                tap(more, "share-more")
            } else {
                print("SHARE AX", "sheet", String(files.debugDescription.prefix(20_000)))
            }
        }
        let exactApp = named(files.descendants(matching: .any), appNames)
        XCTAssertTrue(exactApp.waitForExistence(timeout: 20), "Share destination absent")
        tap(exactApp, "share-extension")
        // Inspect the extension UI hosted by the real Files process; do not
        // attempt to launch an extension as an application.
        let receipt = files.staticTexts["share-receipt"]
        let receiptText = "图书已接收。打开知树阅读后自动入馆。"
        let deadline = ProcessInfo.processInfo.systemUptime + 35
        repeat {
            if receipt.exists && receipt.label == receiptText { break }
            RunLoop.current.run(until: Date().addingTimeInterval(0.25))
        } while ProcessInfo.processInfo.systemUptime < deadline
        guard receipt.exists && receipt.label == receiptText else {
            print("SHARE AX", "extension", String(files.debugDescription.prefix(20_000)))
            XCTFail("Actual share extension did not show an accepted receipt")
            return
        }
        mark("share-receipt")
        tap(files.buttons["share-done"], "share-complete")
        XCTAssertTrue(receipt.waitForNonExistence(timeout: 15), "Share extension still visible")
    }

    func testFilesShareTXTAndRead() throws {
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
        root(donor, "save")
        XCTAssertFalse(document(donor).firstMatch.exists, "Refuse overwrite")
        tap(named(donor.buttons, ["Save", "存储", "保存"]), "save")
        let saved = named(donor.staticTexts, ["saved"])
        XCTAssertTrue(saved.waitForExistence(timeout: 25), "Missing export callback")
        // Real system Files application, not donor UIActivityViewController,
        // direct URL injection, or the app-local document picker.
        let reader = XCUIApplication()
        XCTAssertEqual(reader.state, .notRunning, "Reader must not drain before staging is checked")
        let files = XCUIApplication(bundleIdentifier: "com.apple.DocumentsApp")
        files.launch()
        XCTAssertEqual(files.state, .runningForeground)
        showShareSheet(files)
        chooseExtension(files)
        XCTAssertEqual(reader.state, .notRunning, "Share extension unexpectedly launched the reader")
        try signal("01-export", "end")

        // Host independently checks the still-staged group file while blocked
        // at this signal. Only then does normal reader cold launch collect it.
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
        let owned = reader.buttons["owned-OrbitHarbor"]
        ready(owned, "share-collected", timeout: 45)
        XCTAssertEqual(reader.buttons.matching(identifier: "owned-OrbitHarbor").count, 1, "Duplicate catalog UI")
        mark("share-collected")
        tap(owned, "read")
        for (i, text) in ["落潮时分，白鹭停在石桥尽头。", "木船绕过浅滩，驶向灯塔。"].enumerated() {
            let ink = reader.staticTexts["owned-ink-\(i)"]
            ready(ink, "paragraph-\(i)")
            XCTAssertEqual(ink.label, text)
            XCTAssertTrue(reader.frame.contains(ink.frame))
        }
        mark("original-text")
        tap(reader.buttons["owned-tools"], "tools")
        ready(reader.buttons["listen-now"], "listen")
        mark("listen-enabled")
        try signal("02-import", "end")
    }

    func testFilesOpenTXTAndRead() throws {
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
        root(donor, "save")
        XCTAssertFalse(document(donor).firstMatch.exists, "Refuse overwrite")
        tap(named(donor.buttons, ["Save", "存储", "保存"]), "save")
        let saved = named(donor.staticTexts, ["saved"])
        XCTAssertTrue(saved.waitForExistence(timeout: 25), "Missing export callback")
        try signal("01-export", "end")
        let reader = XCUIApplication()
        XCTAssertEqual(reader.state, .notRunning, "Cold OS-open must launch the reader")
        try signal("02-import", "start")
        let files = XCUIApplication(bundleIdentifier: "com.apple.DocumentsApp")
        files.launch()
        XCTAssertEqual(files.state, .runningForeground)
        root(files, "open-files")
        let candidates = document(files)
        let item = candidates.firstMatch
        ready(item, "open-file")
        XCTAssertEqual(candidates.count, 1)
        mark("open-file")
        item.press(forDuration: 1.2)
        // Require an actual system Open With/In menu, not a Share extension,
        // simctl openurl, direct receive, or explicit reader.launch().
        let labels = ["Open With", "Open With…", "Open in", "Open In", "打开方式", "使用其他 App 打开", "用其他应用打开"]
        let menu = named(files.descendants(matching: .any), labels)
        guard menu.waitForExistence(timeout: 18) else {
            print("OPEN AX", String(files.debugDescription.prefix(20_000)))
            XCTFail("No genuine Files Open With/In entry exposed")
            return
        }
        tap(menu, "open-with-menu")
        let target = named(files.descendants(matching: .any), ["知树阅读", "DuoReader"])
        tap(target, "open-reader")
        XCTAssertTrue(reader.wait(for: .runningForeground, timeout: 75), "OS did not foreground target reader")
        mark("open-reader-foreground")
        let gate = reader.buttons["enter-library"]
        XCTAssertTrue(gate.waitForExistence(timeout: 60))
        mark("enter")
        reader.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.5)).tap()
        XCTAssertTrue(gate.waitForNonExistence(timeout: 95))
        XCTAssertEqual(reader.state, .runningForeground)
        ready(reader.buttons["volume-0"], "first-book", timeout: 60)
        tap(reader.buttons["personal-shelf"], "inventory")
        ready(reader.buttons["personal-close"], "inventory-open")
        let owned = reader.buttons["owned-OrbitHarbor"]
        ready(owned, "open-collected", timeout: 45)
        XCTAssertEqual(reader.buttons.matching(identifier: "owned-OrbitHarbor").count, 1, "Duplicate catalog UI")
        mark("open-collected")
        tap(owned, "read")
        for (i, text) in ["落潮时分，白鹭停在石桥尽头。", "木船绕过浅滩，驶向灯塔。"].enumerated() {
            let ink = reader.staticTexts["owned-ink-\(i)"]
            ready(ink, "paragraph-\(i)")
            XCTAssertEqual(ink.label, text)
            XCTAssertTrue(reader.frame.contains(ink.frame))
        }
        mark("original-text")
        tap(reader.buttons["owned-tools"], "tools")
        ready(reader.buttons["listen-now"], "listen")
        mark("listen-enabled")
        try signal("02-import", "end")
    }
}
