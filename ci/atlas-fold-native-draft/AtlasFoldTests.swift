import XCTest
#if HAS_XCUI_HINGE
import XCUIAutomation
#endif

// Isolated candidate only. One actual fixed-book session; the host must
// retain the native XCTest cover and the uninterrupted native LCD-1 movie.
@MainActor
final class AtlasFoldTests: XCTestCase {
    func testAtlasFoldRoundTrip() throws {
        #if targetEnvironment(simulator) && HAS_XCUI_HINGE
        continueAfterFailure = false
        let app = XCUIApplication()
        let device = XCUIDevice.shared
        let hinge = try XCTUnwrap(device.hinge, "Requires actual native Duo hinge")
        let clock = ProcessInfo.processInfo
        let logicalCover = CGRect(x: 0, y: 0, width: 466, height: 678)
        let logicalInner = CGRect(x: 0, y: 0, width: 951, height: 669)
        let leftPane = CGRect(x: 0, y: 0, width: 475.5, height: 669)
        let rightPane = leftPane.offsetBy(dx: leftPane.width, dy: 0)
        let firstText = "雾从港口漫进来的时候，灯塔的光一圈一圈扫过水面。林晚舟站在栈桥尽头，手里捏着一封迟到了三年的信。"
        let secondText = "雾港的最后一班渡船刚走，栈桥上只剩下替人看行李的老陈。"
        let dir = FileManager.default.urls(for: .documentDirectory, in: .userDomainMask)[0]
            .appendingPathComponent("atlas-fold-" + UUID().uuidString, isDirectory: true)
        try FileManager.default.createDirectory(at: dir, withIntermediateDirectories: false)

        func stamp() -> Double { Date().timeIntervalSince1970 }
        func mark(_ name: String) { print("ATLAS_FOLD", name, stamp()) }
        func write(_ name: String, _ value: Any) throws {
            let url = dir.appendingPathComponent(name + ".json")
            XCTAssertFalse(FileManager.default.fileExists(atPath: url.path), "Duplicate endpoint " + name)
            try JSONSerialization.data(withJSONObject: value, options: .sortedKeys).write(to: url, options: .atomic)
        }
        func waitUntil(_ seconds: TimeInterval, _ check: () -> Bool) -> Bool {
            let end = clock.systemUptime + seconds
            repeat {
                if check() { return true }
                RunLoop.current.run(until: Date().addingTimeInterval(0.2))
            } while clock.systemUptime < end
            return false
        }
        func tap(_ id: String) throws {
            let query = app.buttons.matching(identifier: id)
            let item = query.firstMatch
            guard item.waitForExistence(timeout: 60), query.count == 1,
                  item.wait(for: \.isHittable, toEqual: true, timeout: 20),
                  item.isEnabled, !item.frame.isEmpty else {
                XCTFail("Missing unique hittable native button " + id)
                throw NSError(domain: "AtlasFold", code: 1)
            }
            mark("tap-" + id)
            item.tap()
        }
        func signal(_ phase: String) throws {
            let file = dir.appendingPathComponent("atlas-fold-inner." + phase)
            XCTAssertFalse(FileManager.default.fileExists(atPath: file.path))
            try Data(String(stamp()).utf8).write(to: file, options: .atomic)
            guard waitUntil(55, { FileManager.default.fileExists(atPath: file.appendingPathExtension("ack").path) }) else {
                XCTFail("Paired recorder did not acknowledge " + phase)
                throw NSError(domain: "AtlasFold", code: 2)
            }
            mark("capture-" + phase)
        }
        func rect(_ frame: CGRect) -> [Double] {
            [Double(frame.minX), Double(frame.minY), Double(frame.width), Double(frame.height)]
        }
        enum Endpoint: String {
            case cover, spread, atlas
            var open: Bool { self != .cover }
            var pages: [String] { self == .spread ? ["page-1", "page-2"] : ["page-2"] }
        }
        let controls = app.buttons["controls"]
        let close = app.buttons["atlas-close"]
        let title = app.staticTexts["atlas-title"]
        let pageQuery = app.staticTexts.matching(NSPredicate(format: "identifier MATCHES %@", "^page-[0-9]+$"))
        let leftBody = app.staticTexts.matching(NSPredicate(format: "identifier BEGINSWITH %@", "ink-0-"))
        func snapshot(_ expected: Endpoint) -> [String: Any]? {
            guard app.state == .runningForeground,
                  abs(hinge.angle - (expected.open ? .pi : 0)) < 0.05,
                  controls.exists, let feedback = controls.value as? String else { return nil }
            var fields: [String: String] = [:]
            for token in feedback.split(separator: " ") {
                let item = token.split(separator: "=", maxSplits: 1)
                guard item.count == 2, fields[String(item[0])] == nil else { return nil }
                fields[String(item[0])] = String(item[1])
            }
            guard fields["source"] == "api", fields["anchor"] == "2",
                  fields["mode"] == (expected == .atlas ? "atlas" : "book"),
                  fields["status"] == (expected.open ? "open" : "closed"),
                  fields["size"] == (expected.open ? "951x669" : "466x678"),
                  fields["axis"] == (expected.open ? "vertical" : "none"),
                  fields["pages"] == (expected == .spread ? "1,2" : "2"),
                  let degrees = fields["deg"].flatMap(Double.init),
                  abs(degrees - (expected.open ? 180 : 0)) <= 5,
                  let seam = fields["seam"].flatMap(Double.init),
                  seam == (expected.open ? 475.5 : 0),
                  fields["tools"] == "horizontal" else { return nil }
            let actual = app.frame
            if expected.open {
                guard abs(min(actual.width, actual.height) - 669) <= 1,
                      abs(max(actual.width, actual.height) - 951) <= 1 else { return nil }
            } else {
                guard abs(actual.width - 466) <= 1, abs(actual.height - 678) <= 1 else { return nil }
            }
            let pages = pageQuery.allElementsBoundByIndex.map(\.identifier).sorted()
            guard pages == expected.pages else { return nil }
            let rightBounds = expected.open ? rightPane : logicalCover
            let leftInk = app.staticTexts.matching(identifier: "ink-0-0")
            let rightInk = app.staticTexts.matching(identifier: "ink-1-0")
            let rightPage = app.staticTexts.matching(identifier: "page-2")
            guard rightInk.count == 1, rightPage.count == 1,
                  rightInk.firstMatch.label == secondText, !rightInk.firstMatch.frame.isEmpty,
                  !rightPage.firstMatch.frame.isEmpty,
                  rightBounds.contains(rightInk.firstMatch.frame),
                  rightBounds.contains(rightPage.firstMatch.frame) else { return nil }
            var ink: [[String: Any]] = [
                ["id": "ink-1-0", "text": rightInk.firstMatch.label, "frame": rect(rightInk.firstMatch.frame)]
            ]
            var pageFrames: [[String: Any]] = [
                ["id": "page-2", "frame": rect(rightPage.firstMatch.frame)]
            ]
            if expected == .spread {
                let firstPage = app.staticTexts.matching(identifier: "page-1")
                guard firstPage.count == 1, leftInk.count == 1,
                      leftInk.firstMatch.label == firstText, !leftInk.firstMatch.frame.isEmpty,
                      !firstPage.firstMatch.frame.isEmpty,
                      leftPane.contains(leftInk.firstMatch.frame), leftPane.contains(firstPage.firstMatch.frame) else { return nil }
                ink.insert(["id": "ink-0-0", "text": leftInk.firstMatch.label, "frame": rect(leftInk.firstMatch.frame)], at: 0)
                pageFrames.insert(["id": "page-1", "frame": rect(firstPage.firstMatch.frame)], at: 0)
            } else if leftBody.count != 0 { return nil }
            let toolsHidden = !app.buttons["listen-now"].exists && !app.buttons["page-note"].exists &&
                !app.buttons["reading-appearance"].exists && !app.buttons["compare-atlas"].exists &&
                !app.buttons["目录"].exists
            guard toolsHidden else { return nil }
            var panel: Any = NSNull()
            if expected == .atlas {
                guard app.buttons.matching(identifier: "atlas-close").count == 1,
                      app.staticTexts.matching(identifier: "atlas-title").count == 1,
                      close.isHittable, close.isEnabled, title.label == "知识星图",
                      !close.frame.isEmpty, !title.frame.isEmpty,
                      leftPane.contains(close.frame), leftPane.contains(title.frame) else { return nil }
                panel = ["title": title.label, "titleFrame": rect(title.frame), "closeFrame": rect(close.frame)]
            } else {
                guard !close.exists, !title.exists, controls.isHittable, controls.isEnabled else { return nil }
            }
            return ["epoch": stamp(), "nativeRadians": Double(hinge.angle), "viewport": feedback,
                    "appFrame": rect(actual), "pages": pages, "pageFrames": pageFrames,
                    "ink": ink, "panel": panel, "toolsHidden": toolsHidden]
        }
        func settled(_ phase: String, _ endpoint: Endpoint) throws {
            let limit = clock.systemUptime + 35
            var rows: [[String: Any]] = []
            repeat {
                if let row = snapshot(endpoint) { rows.append(row) } else { rows.removeAll() }
                if rows.count == 2 {
                    try write("atlas-fold-" + phase, rows)
                    mark(phase)
                    // Capture dwell begins only after actual geometry is stable.
                    // It is not a readiness sleep; fail if the endpoint changes.
                    let hold = clock.systemUptime + 1.2
                    while clock.systemUptime < hold {
                        guard snapshot(endpoint) != nil else {
                            XCTFail("Endpoint changed during recording hold: " + phase)
                            throw NSError(domain: "AtlasFold", code: 5)
                        }
                        RunLoop.current.run(until: Date().addingTimeInterval(0.2))
                    }
                    return
                }
                RunLoop.current.run(until: Date().addingTimeInterval(0.2))
            } while clock.systemUptime < limit
            XCTFail("No two consecutive actual endpoint samples: \(phase)")
            throw NSError(domain: "AtlasFold", code: 3)
        }
        func request(_ phase: String, from: Endpoint, to angle: CGFloat) throws {
            // This checks the live Atlas immediately before the fold request.
            // There is no atlas-close tap before the actual hinge closes.
            guard let source = snapshot(from) else {
                XCTFail("Source endpoint changed before actual hinge request " + phase)
                throw NSError(domain: "AtlasFold", code: 4)
            }
            try write("atlas-fold-" + phase + "-request",
                      ["epoch": stamp(), "fromRadians": Double(hinge.angle), "toRadians": Double(angle), "source": source])
            mark(phase + "-request")
            hinge.angle = angle
            XCTAssertEqual(hinge.angle, angle, accuracy: 0.05)
            mark(phase + "-returned")
        }
        func openAtlas() throws {
            try tap("controls")
            try tap("compare-atlas")
        }

        XCUIDevice.shared.orientation = .portrait
        hinge.angle = 0
        XCTAssertTrue(waitUntil(20) { abs(hinge.angle) < 0.05 })
        // Read-only feedback is the sole test launch argument. No seed, fixture,
        // -nosplash, simulated hinge or direct reader-navigation launch flags.
        app.launchArguments = ["-hingeFeedback"]
        app.launch()
        try tap("enter-library")
        XCTAssertTrue(app.buttons["enter-library"].waitForNonExistence(timeout: 95))
        XCTAssertEqual(app.state, .runningForeground)
        let zone = app.buttons["zone-0"]
        if !zone.exists || !zone.isHittable { try tap("library-categories") }
        try tap("zone-0")
        XCTAssertTrue(waitUntil(25) { zone.value as? String == "已到馆" })
        let book = app.buttons["volume-0"]
        XCTAssertTrue(book.waitForExistence(timeout: 60))
        XCTAssertEqual(book.label, "雾港来信")
        try tap("volume-0")
        XCTAssertTrue(app.staticTexts["page-1"].waitForExistence(timeout: 30))
        XCTAssertFalse(app.staticTexts["page-2"].exists)
        XCTAssertEqual(app.frame.width, logicalCover.width, accuracy: 1)
        XCTAssertEqual(app.frame.height, logicalCover.height, accuracy: 1)

        // Actual paper turn, not a coordinate activation bypass or a page jump.
        // Same start/end gesture as ShelfAtlasTests before its native unfold.
        let start = app.coordinate(withNormalizedOffset: CGVector(dx: 0.76, dy: 0.48))
        let end = app.coordinate(withNormalizedOffset: CGVector(dx: 0.12, dy: 0.48))
        mark("page-turn")
        start.press(forDuration: 0.15, thenDragTo: end, withVelocity: .slow, thenHoldForDuration: 0.2)
        try settled("outer-ready", .cover)
        try signal("start")
        try settled("outer-before", .cover)
        try request("unfold", from: .cover, to: .pi)
        try settled("inner-before", .spread)
        try openAtlas()
        try settled("atlas-before-fold", .atlas)
        try request("fold", from: .atlas, to: 0)
        try settled("outer-after-fold", .cover)
        try request("reexpand", from: .cover, to: .pi)
        try settled("inner-after-reexpand", .spread)
        try openAtlas()
        try settled("atlas-reopened", .atlas)
        try tap("atlas-close")
        try settled("inner-final", .spread)
        try signal("end")
        try settled("inner-post-record", .spread)
        #else
        XCTFail("Requires native Duo simulator and HAS_XCUI_HINGE")
        #endif
    }
}
