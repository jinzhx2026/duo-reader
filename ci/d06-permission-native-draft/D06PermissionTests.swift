import XCTest

@MainActor
final class D06PermissionTests: XCTestCase {
    private let app = XCUIApplication()
    private let scopes = ["本地典藏", "中国大陆", "通用书源", "美国"]
    private func tap(_ item: XCUIElement, _ label: String) throws {
        guard item.waitForExistence(timeout: 35),
              item.wait(for: \.isHittable, toEqual: true, timeout: 20),
              item.isEnabled, !item.frame.isEmpty else {
            XCTFail("Missing real hittable control: " + label)
            throw NSError(domain: "D06Permission", code: 1)
        }
        item.tap()
    }
    private func mark(_ name: String) {
        print("D06_PERMISSION_MARK", name, Date().timeIntervalSince1970)
    }
    private func state(_ permission: String, _ name: String) throws -> [String: String] {
        let deadline = ProcessInfo.processInfo.systemUptime + 90
        repeat {
            let rows = scopes.map { ($0, app.staticTexts["scope-" + $0]) }.filter { $0.1.exists }
            if app.state == .runningForeground, rows.count == 1,
               let value = rows[0].1.value as? String {
                let pairs = value.split(separator: ";").map { $0.split(separator: "=", maxSplits: 1) }
                if pairs.allSatisfy({ $0.count == 2 }) {
                    var v: [String: String] = [:]
                    for pair in pairs { v[String(pair[0])] = String(pair[1]) }
                    let expected = v["net"] == "online" && v["mainland"] == "true" ? "中国大陆" : "本地典藏"
                    if v.count == 11, pairs.count == 11,
                       v["auth"] == permission, v["phase"] == "true",
                       v["ready"] == "true", ["online", "offline"].contains(v["net"] ?? ""),
                       ["true", "false"].contains(v["mainland"] ?? ""),
                       v["country"] == "false", v["checking"] == "false", v["request"] == "false",
                       UUID(uuidString: v["instance"] ?? "") != nil,
                       (Int(v["session"] ?? "") ?? 0) > 0, (Int(v["generation"] ?? "") ?? 0) > 0 {
                        XCTAssertEqual(rows[0].0, expected, "Real denied/unrequested scope must not expand")
                        XCTAssertEqual(rows[0].1.label, "自动书源 · " + expected)
                        print("D06_PERMISSION_STATE", name, Date().timeIntervalSince1970, expected, value)
                        v["scope"] = expected
                        return v
                    }
                }
            }
            RunLoop.current.run(until: Date().addingTimeInterval(0.2))
        } while ProcessInfo.processInfo.systemUptime < deadline
        XCTFail("Actual permission, real store/network observations, or source row not ready")
        throw NSError(domain: "D06Permission", code: 2)
    }
    private func reveal(_ item: XCUIElement) {
        for _ in 0..<6 {
            if item.exists && item.isHittable { return }
            app.swipeUp()
        }
        XCTAssertTrue(item.exists && item.isHittable, "Missing actual source row")
    }
    private func verifyEntries(_ value: [String: String]) {
        reveal(app.staticTexts["source-rights"])
        if value["scope"] == "本地典藏" {
            reveal(app.buttons["classic-陋室铭"])
            XCTAssertFalse(app.descendants(matching: .any)["source-cn"].exists)
        } else {
            reveal(app.descendants(matching: .any)["source-cn"])
        }
        XCTAssertFalse(app.descendants(matching: .any)["direct-Python for Everybody"].exists)
        XCTAssertFalse(app.descendants(matching: .any)["us-detail-11"].exists)
        for _ in 0..<6 {
            if app.buttons["source-language"].exists && app.buttons["source-language"].isHittable { break }
            app.swipeDown()
        }
        XCTAssertTrue(app.buttons["source-language"].exists && app.buttons["source-language"].isHittable)
    }
    private func close(_ name: String) throws {
        mark(name + "-tap")
        try tap(app.buttons["collection-back"], "source back")
        XCTAssertTrue(app.buttons["source-language"].waitForNonExistence(timeout: 35))
        XCTAssertTrue(app.buttons["collection-back"].waitForNonExistence(timeout: 20))
        XCTAssertTrue(app.buttons["library-store"].wait(for: \.isHittable, toEqual: true, timeout: 35))
        mark(name + "-returned")
    }
    func testRealOSLocationDenialAndSourceReopen() throws {
        continueAfterFailure = false
        // Both flags are read-only passive audit in this disposable test source.
        // No fake location, storefront, network, locale, catalog or source route.
        app.launchArguments = ["-shelfAudit", "-d06PermissionAudit"]
        app.launch()
        let enter = app.buttons["enter-library"]
        try tap(enter, "entrance")
        XCTAssertTrue(enter.waitForNonExistence(timeout: 100))
        try tap(app.buttons["library-store"], "real store")
        _ = try state("notDetermined", "before")
        mark("permission-tap")
        try tap(app.buttons["使用大致位置判断地区"], "actual approximate-location permission")
        let springboard = XCUIApplication(bundleIdentifier: "com.apple.springboard")
        let alerts = springboard.alerts
        let alert = alerts.firstMatch
        XCTAssertTrue(alert.waitForExistence(timeout: 45), "Fresh real OS location prompt required")
        XCTAssertEqual(alerts.count, 1)
        let text = alert.staticTexts.allElementsBoundByIndex.map(\.label).joined(separator: " ")
        XCTAssertTrue(text.localizedCaseInsensitiveContains("location") || text.contains("位置"), "Not an OS location prompt")
        XCTAssertTrue(text.contains("知树阅读"), "Prompt is not for actual DuoReader")
        let denied = alert.buttons.matching(NSPredicate(format: "label IN %@", ["Don’t Allow", "Don't Allow", "不允许"]))
        XCTAssertEqual(denied.count, 1, "Exact native denial button required")
        mark("native-deny-tap")
        try tap(denied.firstMatch, "native location denial")
        XCTAssertTrue(alert.waitForNonExistence(timeout: 30))
        let deniedState = try state("denied", "denied")
        try tap(app.buttons["source-language"], "source language")
        try tap(app.buttons["English"], "English")
        let picker = app.buttons["source-language"]
        XCTAssertTrue(picker.label.contains("English") || (picker.value as? String)?.contains("English") == true)
        let english = try state("denied", "english")
        XCTAssertEqual(deniedState["instance"], english["instance"])
        XCTAssertEqual(deniedState["session"], english["session"])
        XCTAssertEqual(deniedState["scope"], english["scope"], "Language must not expand source scope")
        XCTAssertEqual(deniedState["net"], english["net"])
        XCTAssertEqual(deniedState["mainland"], english["mainland"])
        verifyEntries(english)
        try close("first-close")
        try tap(app.buttons["library-store"], "actual store reopen")
        let reopened = try state("denied", "reopened")
        if reopened["instance"] == english["instance"] {
            XCTAssertGreaterThan(Int(reopened["session"] ?? "") ?? -1, Int(english["session"] ?? "") ?? -1)
        }
        XCTAssertTrue(picker.label.contains("English") || (picker.value as? String)?.contains("English") == true)
        verifyEntries(reopened)
        // Ask again through the actual UI: denied OS state must remain and
        // a second permission sheet must not appear.
        try tap(app.buttons["使用大致位置判断地区"], "denied permission recheck")
        let recheck = try state("denied", "recheck")
        XCTAssertEqual(reopened["instance"], recheck["instance"])
        XCTAssertEqual(reopened["session"], recheck["session"])
        XCTAssertGreaterThan(Int(recheck["generation"] ?? "") ?? -1, Int(reopened["generation"] ?? "") ?? -1)
        XCTAssertFalse(alert.exists)
        try close("second-close")
    }
}
