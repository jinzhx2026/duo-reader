import XCTest

@MainActor
final class FilesRootTests: XCTestCase {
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
    private func pick(_ host: XCUIApplication, _ stage: String, returned: XCUIElement) {
        root(host, stage)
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

    func testExportPickSearchAndRead() throws {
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
        let owned = reader.buttons["owned-OrbitHarbor"]
        ready(reader.buttons["collection-local"], "local")
        XCTAssertFalse(owned.exists)
        tap(reader.buttons["collection-local"], "local")
        XCTAssertTrue(reader.buttons["personal-close"].waitForNonExistence(timeout: 15),
                      "Inventory sheet did not dismiss before document selection")
        mark("inventory-dismissed")
        pick(reader, "reader", returned: owned)
        ready(reader.buttons["collection-local"], "inventory-restored")
        mark("inventory-restored")
        // Search immediately after the real Files selection; never seed a shelf,
        // index or reading destination, and never open the owned title directly.
        tap(reader.buttons["passage-search"], "search-open")
        let field = reader.textFields["passage-query"]
        let allHits = reader.descendants(matching: .any).matching(
            NSPredicate(format: "identifier BEGINSWITH %@", "passage-hit-"))
        let pending = reader.descendants(matching: .any)["passage-pending"].firstMatch
        let warning = reader.staticTexts["passage-warning"]
        let empty = reader.staticTexts["passage-empty"]
        let impossible = "D09NoSuchPhrase"
        tap(field, "search-negative")
        field.typeText(impossible)
        XCTAssertEqual(field.value as? String, impossible)
        field.typeText("\n")
        ready(empty, "negative-result", timeout: 40)
        XCTAssertFalse(pending.exists)
        XCTAssertFalse(warning.exists)
        XCTAssertEqual(allHits.count, 0)
        mark("negative-verified")

        // Real input of the unique literal from the second imported paragraph.
        let phrase = "木船绕过浅滩"
        tap(field, "search-positive")
        field.typeText(String(repeating: XCUIKeyboardKey.delete.rawValue, count: impossible.count))
        field.typeText(phrase)
        XCTAssertEqual(field.value as? String, phrase, "Exact Unicode query not entered")
        field.typeText("\n")
        let hit = reader.descendants(matching: .any)["passage-hit-1"].firstMatch
        ready(hit, "exact-hit", timeout: 45)
        XCTAssertEqual(field.value as? String, phrase)
        XCTAssertFalse(pending.exists)
        XCTAssertFalse(warning.exists)
        XCTAssertFalse(empty.exists)
        XCTAssertEqual(allHits.count, 1, "The literal must return exactly one paragraph")
        let source = "木船绕过浅滩，驶向灯塔。"
        let adjacent = "落潮时分，白鹭停在石桥尽头。"
        XCTAssertTrue(hit.label.contains("OrbitHarbor") && hit.label.contains("第 2 段") &&
                      hit.label.contains(source), hit.label)
        mark("unique-second-paragraph")

        tap(hit, "search-context")
        let original = reader.staticTexts["passage-original-1"]
        ready(original, "original-second", timeout: 35)
        XCTAssertEqual(original.label, source)
        XCTAssertTrue(reader.frame.contains(original.frame))
        let nearby = reader.staticTexts.matching(NSPredicate(format: "label == %@", adjacent))
        ready(nearby.firstMatch, "original-adjacent")
        XCTAssertEqual(nearby.count, 1)
        XCTAssertTrue(reader.navigationBars["OrbitHarbor"].exists)
        mark("context-verified")

        // The actual source-context button supplies the book digest and paragraph.
        tap(reader.buttons["passage-read"], "source-navigate")
        XCTAssertTrue(original.waitForNonExistence(timeout: 30))
        let ink = reader.staticTexts["owned-ink-1"]
        ready(ink, "source-reader-second", timeout: 45)
        XCTAssertEqual(ink.label, source)
        XCTAssertTrue(reader.frame.contains(ink.frame))
        mark("source-reader-verified")

        // VolumeText implements real paragraph annotation via a double tap.
        // Use the identified source, not a coordinate, seed or direct store call.
        ink.doubleTap()
        let editor = reader.textViews["note-text"]
        ready(editor, "note-open")
        let heading = reader.staticTexts.matching(NSPredicate(
            format: "label CONTAINS %@ AND label CONTAINS %@", "《OrbitHarbor》", "第 2 段"))
        ready(heading.firstMatch, "note-heading")
        let quote = reader.staticTexts.matching(NSPredicate(format: "label == %@", source))
        ready(quote.firstMatch, "note-exact-quote")
        let message = "OrbitHarbor source note D09"
        tap(editor, "note-type")
        editor.typeText(message)
        XCTAssertEqual(editor.value as? String, message)
        tap(reader.buttons["note-save"], "note-save")
        XCTAssertTrue(editor.waitForNonExistence(timeout: 20))
        ready(ink, "note-return")
        XCTAssertEqual(ink.label, source)
        ink.doubleTap()
        ready(editor, "note-reopen")
        XCTAssertEqual(editor.value as? String, message)
        ready(heading.firstMatch, "note-heading-reopened")
        ready(quote.firstMatch, "note-exact-quote")
        tap(named(reader.buttons, ["取消", "Cancel"]), "note-close")
        XCTAssertTrue(editor.waitForNonExistence(timeout: 20))
        ready(ink, "reader-returned")
        XCTAssertEqual(ink.label, source)
        XCTAssertTrue(reader.frame.contains(ink.frame))
        mark("note-and-reader-verified")
        try signal("02-import", "end")
    }
}
