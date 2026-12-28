import Foundation
import CryptoKit
import XCTest

/// Preliminary actual ordinary-phone fixed-page interaction. No seeded notes,
/// test-only reader routes, Canvas, injected defaults, or synthetic hinge pose.
/// Originals/record/optical admission belongs to the future independent host.
@MainActor
final class E02FixedPageNoteTests: XCTestCase {
    private let blockSHA = "74f5a44fcffaa270693d4fcecee166f0f2c2aac4bef36ca967821f31fd4d1b7e"
    private let quoteSHA = "8f51f577b0d8c5fb3dd53347ac9e706c5e42d95b893c713ef57faf60964ff4df"
    private let message = "E02 fixed original note"
    private let book = "雾港来信"
    private let blockBytes = 81
    private let quoteBytes = 51

    private func fail(_ reason: String) -> NSError { NSError(domain: "E02 FIXED " + reason, code: 1) }
    private func need(_ ok: Bool, _ reason: String) throws { if !ok { throw fail(reason) } }
    private func exact(_ text: String, _ digest: String, _ bytes: Int) -> Bool {
        let value = Data(text.utf8)
        return value.count == bytes && SHA256.hash(data: value).map { String(format: "%02x", $0) }.joined() == digest
    }
    private func finite(_ frame: CGRect) -> Bool {
        frame.minX.isFinite && frame.minY.isFinite && frame.width.isFinite && frame.height.isFinite &&
        frame.width > 0 && frame.height > 0 && !frame.isNull && !frame.isInfinite
    }
    private func unique(_ query: XCUIElementQuery, _ reason: String, timeout: TimeInterval = 40) throws -> XCUIElement {
        let item = query.firstMatch
        try need(item.waitForExistence(timeout: timeout), reason + " exists")
        try need(query.count == 1, reason + " unique")
        return item
    }
    private func ready(_ item: XCUIElement, in app: XCUIApplication, _ reason: String) throws {
        try need(item.waitForExistence(timeout: 40) &&
                 item.wait(for: \.isHittable, toEqual: true, timeout: 12), reason + " hit")
        try need(item.isEnabled && finite(item.frame) && finite(app.frame) && app.frame.contains(item.frame),
                 reason + " actual frame")
    }
    private func tap(_ item: XCUIElement, in app: XCUIApplication, _ reason: String) throws {
        try ready(item, in: app, reason); item.tap()
    }
    private func button(_ app: XCUIApplication, _ id: String) throws -> XCUIElement {
        try unique(app.buttons.matching(identifier: id), "button " + id)
    }
    private func waitValue(_ item: XCUIElement, _ expected: String, timeout: TimeInterval) -> Bool {
        let end = ProcessInfo.processInfo.systemUptime + timeout
        repeat {
            if item.exists && item.value as? String == expected { return true }
            RunLoop.current.run(until: Date().addingTimeInterval(0.15))
        } while ProcessInfo.processInfo.systemUptime < end
        return false
    }
    private func hashedElement(_ query: XCUIElementQuery, _ digest: String, _ bytes: Int, _ reason: String) throws -> XCUIElement {
        let end = ProcessInfo.processInfo.systemUptime + 30
        repeat {
            let items = query.allElementsBoundByIndex.filter { $0.exists && exact($0.label, digest, bytes) }
            if items.count == 1 { return items[0] }
            if items.count > 1 { throw fail(reason + " ambiguous actual nodes") }
            RunLoop.current.run(until: Date().addingTimeInterval(0.15))
        } while ProcessInfo.processInfo.systemUptime < end
        throw fail(reason + " exact bytes missing")
    }
    private func preliminaryQuote(_ app: XCUIApplication, _ digest: String, _ bytes: Int, _ reason: String) throws {
        let item = try hashedElement(app.staticTexts, digest, bytes, reason)
        let frame = item.frame
        try need(finite(frame) && finite(app.frame) && app.frame.contains(frame), reason + " AX containment")
        let scrolls = app.scrollViews.allElementsBoundByIndex.filter {
            $0.exists && $0.isHittable && finite($0.frame) && app.frame.contains($0.frame) && $0.frame.contains(frame)
        }
        try need(scrolls.count == 1, reason + " sole visible scroll AX frame")
        // Static AX full label and frame do NOT establish glyph or lineLimit visibility.
    }
    private func editor(_ app: XCUIApplication) throws -> XCUIElement {
        let header = app.staticTexts.matching(NSPredicate(format: "label CONTAINS %@ AND label CONTAINS %@", book, "第 1 页"))
        _ = try unique(header, "actual note page heading")
        let e = try unique(app.textViews.matching(identifier: "note-text"), "actual editor")
        try ready(e, in: app, "actual editor")
        return e
    }
    private func fixedPage(_ app: XCUIApplication) throws -> XCUIElement {
        let page = try unique(app.staticTexts.matching(identifier: "page-1"), "actual fixed page one")
        try need(page.label == "1 / 12" && finite(page.frame) && app.frame.contains(page.frame), "actual page label/frame")
        try need(!app.staticTexts["page-2"].exists && !app.buttons["flow-restore"].exists &&
                 !app.staticTexts["flow-position"].exists, "ordinary single fixed page only")
        let title = try unique(app.staticTexts.matching(NSPredicate(format: "label == %@", "《雾港来信》·林晚舟")), "actual edition")
        try need(finite(title.frame) && app.frame.contains(title.frame), "actual edition frame")
        let ink = try unique(app.staticTexts.matching(identifier: "ink-0-1"), "actual second printed block")
        try need(exact(ink.label, blockSHA, blockBytes), "actual block original bytes")
        try need(finite(ink.frame) && app.frame.contains(ink.frame), "actual block frame")
        return ink
    }
    private func secondFixedPage(_ app: XCUIApplication) throws {
        let page = try unique(app.staticTexts.matching(identifier: "page-2"), "actual fixed page two")
        try need(page.label == "2 / 12" && finite(page.frame) && app.frame.contains(page.frame),
                 "actual fixed page two label/frame")
        try need(!app.staticTexts["page-1"].exists && !app.buttons["flow-restore"].exists &&
                 !app.staticTexts["flow-position"].exists, "actual distinct single fixed page")
        let heading = try unique(app.staticTexts.matching(NSPredicate(format: "label == %@", "回信地址")),
                                 "actual page two heading")
        let ink = try unique(app.staticTexts.matching(identifier: "ink-1-1"), "actual page two second block")
        try need(finite(heading.frame) && app.frame.contains(heading.frame) &&
                 finite(ink.frame) && app.frame.contains(ink.frame), "actual page two ink geometry")
        try need(exact(ink.label, "e35bc06de262e129cd21c4cdf232e419a4981145b8476c6aee82ab838c8eeede", 108),
                 "actual page two block bytes")
    }

    private func turnOffAnnotatedPage(_ app: XCUIApplication) throws {
        _ = try fixedPage(app)
        // One deliberate physical page drag on the ordinary portrait paper;
        // not a coordinate fallback for a button, page-set API, or scroll.
        try need(app.state == .runningForeground && finite(app.frame) &&
                 app.frame.height > app.frame.width, "actual portrait turn surface")
        let start = app.coordinate(withNormalizedOffset: CGVector(dx: 0.76, dy: 0.57))
        let finish = app.coordinate(withNormalizedOffset: CGVector(dx: 0.24, dy: 0.57))
        start.press(forDuration: 0.05, thenDragTo: finish)
        try secondFixedPage(app)
    }

    private func controls(_ app: XCUIApplication, for id: String) throws -> XCUIElement {
        if !app.buttons[id].exists || !app.buttons[id].isHittable {
            try tap(try button(app, "controls"), in: app, "ordinary reveal controls")
        }
        return try button(app, id)
    }
    private func settings(_ app: XCUIApplication, expected: String, increase: Bool = false) throws {
        try tap(try controls(app, for: "reading-appearance"), in: app, "ordinary reading appearance")
        let font = try button(app, "desk-font")
        try need(font.value as? String == expected, "actual fixed font value")
        if increase {
            try need(expected == "20", "font change starts twenty")
            try tap(font, in: app, "actual single font increase")
            try need(waitValue(font, "22", timeout: 12), "actual font twenty-two")
        }
        // This read-only mode row may be below the fold. Only scroll the actual
        // settings form; do not scroll/adjust the reader or change mode.
        let flow = app.buttons["desk-current-flow"]
        for _ in 0..<4 {
            if flow.exists { break }
            let forms = (app.collectionViews.allElementsBoundByIndex + app.scrollViews.allElementsBoundByIndex).filter {
                $0.exists && $0.isHittable && finite($0.frame) && app.frame.contains($0.frame)
            }
            try need(forms.count == 1, "actual settings form uniquely accessible")
            forms[0].swipeUp()
        }
        _ = try button(app, "desk-current-flow")
        try need(flow.value as? String == "关闭", "actual fixed mode retained")
        try tap(try button(app, "appearance-done"), in: app, "close appearance")
        _ = try fixedPage(app)
    }
    private func openBook(_ app: XCUIApplication) throws {
        let entrance = try unique(app.buttons.matching(identifier: "enter-library"), "normal cold entrance", timeout: 45)
        try tap(entrance, in: app, "normal enter library")
        try need(entrance.waitForNonExistence(timeout: 95), "normal entrance completed")
        try need(finite(app.frame) && app.frame.height > app.frame.width, "ordinary phone portrait viewport")
        if !app.buttons["volume-0"].waitForExistence(timeout: 20) {
            // Normal category selection, never a coordinate fallback.
            try tap(try button(app, "zone-0"), in: app, "normal literature hall")
            let hall = app.buttons["zone-0"]
            try need(waitValue(hall, "已到馆", timeout: 20), "actual literature hall")
        }
        let volume = try button(app, "volume-0")
        try need(volume.label == book, "actual sample book identity")
        try tap(volume, in: app, "normal sample open")
        _ = try fixedPage(app)
    }
    private func returnShelf(_ app: XCUIApplication) throws {
        try tap(try controls(app, for: "返回书架"), in: app, "normal return shelf")
        let volume = try button(app, "volume-0")
        try ready(volume, in: app, "actual returned sample shelf")
        try need(volume.label == book && !app.staticTexts["page-1"].exists, "actual reader gone")
    }
    private func captureFolder() throws -> URL {
        let folder = FileManager.default.urls(for: .documentDirectory, in: .userDomainMask)[0]
            .appendingPathComponent("phone-layout-" + UUID().uuidString, isDirectory: true)
        try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
        return folder
    }
    private func signal(_ folder: URL, _ clip: String, _ phase: String) throws {
        let file = folder.appendingPathComponent(clip + "." + phase)
        let epoch = Date().timeIntervalSince1970
        try Data(String(epoch).utf8).write(to: file, options: .atomic)
        print("E02_FIXED_CAPTURE_ARM", clip, phase, epoch)
        let deadline = ProcessInfo.processInfo.systemUptime + 55
        while !FileManager.default.fileExists(atPath: file.appendingPathExtension("ack").path) {
            if ProcessInfo.processInfo.systemUptime > deadline { throw fail("actual recorder ACK unavailable") }
            RunLoop.current.run(until: Date().addingTimeInterval(0.1))
        }
    }

    func testActualFixedNoteSelectColdRefontAtlasReturn() throws {
        continueAfterFailure = false
        let app = XCUIApplication()
        // The host must attest exact new ordinary simulator/install and
        // unchanged app data across the two arms. No launch/test seed flags.
        app.launchArguments = []
        XCUIDevice.shared.orientation = .portrait
        let folder = try captureFolder()
        try signal(folder, "01-fixed-note", "start")
        app.launch()
        try openBook(app)
        try settings(app, expected: "20")
        let ink = try fixedPage(app)
        try ready(ink, in: app, "actual painted block double tap")
        ink.doubleTap()
        let e = try editor(app)
        try preliminaryQuote(app, blockSHA, blockBytes, "actual initially tapped block")
        try need((e.value as? String ?? "") == "", "fresh empty note")
        try need(!ink.isHittable, "covered reader must not receive taps")
        print("E02_FIXED_INITIAL_BLOCK_AX_ONLY page=1 offset=160 bytes=81")
        try tap(try button(app, "选择本页原句"), in: app, "ordinary original sentence menu")
        let item = try hashedElement(app.buttons, quoteSHA, quoteBytes, "actual menu exact line3")
        try tap(item, in: app, "ordinary exact sentence selection")
        try preliminaryQuote(app, quoteSHA, quoteBytes, "selected original sentence")
        print("E02_FIXED_SELECTED_QUOTE_AX_ONLY page=1 line=3 offset=190 bytes=51")
        let priority = try button(app, "note-priority")
        try need(priority.label.contains("标为重点") && !priority.label.contains("已标为重点"), "fresh priority state")
        try tap(priority, in: app, "actual important note")
        try need(priority.label.contains("已标为重点"), "actual priority selected")
        // Preserve the exact selected quote visibly before keyboard focus.
        // A legitimate keyboard may cover the static quote while saving.
        try preliminaryQuote(app, quoteSHA, quoteBytes, "exact sentence before editor focus")
        try tap(e, in: app, "actual editor focus")
        e.typeText(message)
        try need(e.value as? String == message, "actual typed note")
        try tap(try button(app, "note-save"), in: app, "actual save")
        try need(e.waitForNonExistence(timeout: 15), "actual editor closed after save")
        _ = try fixedPage(app)
        print("E02_FIXED_SAVED page=1 line=3 font=20 optical=pending")
        try settings(app, expected: "20", increase: true)
        _ = try fixedPage(app)
        print("E02_FIXED_REFONT page=1 font=22 optical=pending")
        try returnShelf(app)
        app.terminate()
        try need(app.wait(for: .notRunning, timeout: 30), "actual first process terminated")
        print("E02_FIXED_ARM1_TERMINATED")
        try signal(folder, "01-fixed-note", "end")

        try signal(folder, "02-fixed-reopen", "start")
        app.launch()
        try openBook(app)
        try settings(app, expected: "22")
        print("E02_FIXED_COLD_READER page=1 font=22 optical=pending")
        // Page-note must recover the existing stored quote BEFORE any new
        // double tap: ReaderScreen.tappedQuote otherwise masks persistence.
        try tap(try controls(app, for: "page-note"), in: app, "normal cold saved-note button")
        let reopened = try editor(app)
        try preliminaryQuote(app, quoteSHA, quoteBytes, "cold persisted exact quote")
        try need(reopened.value as? String == message, "cold persisted note text")
        try need((try button(app, "note-priority")).label.contains("已标为重点"), "cold persisted priority")
        print("E02_FIXED_COLD_QUOTE_AX_ONLY page=1 line=3 offset=190 bytes=51")
        try tap(try button(app, "取消"), in: app, "ordinary cancel readback")
        try need(reopened.waitForNonExistence(timeout: 15), "cold note readback closed")
        _ = try fixedPage(app)
        try turnOffAnnotatedPage(app)
        print("E02_FIXED_ATLAS_START_PAGE2 optical=pending")
        try tap(try controls(app, for: "星图"), in: app, "ordinary reader Atlas")
        try tap(try button(app, "atlas-我的笔记"), in: app, "ordinary Atlas notes tab")
        _ = try unique(app.staticTexts.matching(NSPredicate(format: "label == %@", message)), "actual unique Atlas note")
        _ = try unique(app.staticTexts.matching(NSPredicate(format: "label == %@", "《雾港来信》 · 第 1 页")), "actual Atlas edition page")
        try preliminaryQuote(app, quoteSHA, quoteBytes, "actual Atlas exact original sentence")
        let source = try button(app, "source-1")
        try need(source.label == "回到第 1 页", "actual Atlas source destination")
        print("E02_FIXED_ATLAS_QUOTE_AX_ONLY page=1 line=3 offset=190 bytes=51")
        try tap(source, in: app, "ordinary Atlas original-return button")
        try need(app.buttons["atlas-close"].waitForNonExistence(timeout: 20), "actual Atlas dismissed")
        let restored = try fixedPage(app)
        try ready(restored, in: app, "actual original returned block")
        // The saved note paints over a same-range citation. These observations
        // establish navigation from page 2, not the propagated citation range.
        print("E02_FIXED_ATLAS_PAGE_NAVIGATION from=2 to=1 optical=pending")
        try returnShelf(app)
        app.terminate()
        try need(app.wait(for: .notRunning, timeout: 30), "actual cold process terminated")
        print("E02_FIXED_ARM2_TERMINATED")
        try signal(folder, "02-fixed-reopen", "end")
    }
}
