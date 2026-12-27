import XCTest

@MainActor
final class D06CurrentOSRevokeTests: XCTestCase {
    private let app = XCUIApplication()
    private let scopes = ["本地典藏", "中国大陆", "通用书源", "美国"]
    private let fields: Set<String> = ["auth", "phase", "ready", "net", "mainland",
        "country", "projected", "checking", "request", "permit", "instance", "session", "generation"]
    private func tap(_ item: XCUIElement, _ label: String) throws {
        guard item.waitForExistence(timeout: 35),
              item.wait(for: \.isHittable, toEqual: true, timeout: 20),
              item.isEnabled, !item.frame.isEmpty else {
            XCTFail("Missing real control: " + label)
            throw NSError(domain: "D06CurrentOS", code: 1)
        }
        item.tap()
    }
    private func mark(_ name: String) {
        print("D06_CURRENT_OS_MARK", name, Date().timeIntervalSince1970)
    }
    private func state(_ auth: String, _ name: String) throws -> [String: String] {
        let deadline = ProcessInfo.processInfo.systemUptime + 90
        repeat {
            let rows = scopes.map { ($0, app.staticTexts["scope-" + $0]) }.filter { $0.1.exists }
            if app.state == .runningForeground, rows.count == 1,
               let value = rows[0].1.value as? String {
                let pairs = value.split(separator: ";").map { $0.split(separator: "=", maxSplits: 1) }
                var v: [String: String] = [:]
                for p in pairs where p.count == 2 { v[String(p[0])] = String(p[1]) }
                if Set(v.keys) == fields, pairs.count == fields.count, v["auth"] == auth,
                   v["phase"] == "true", v["ready"] == "true",
                   ["online", "offline"].contains(v["net"] ?? ""),
                   ["true", "false"].contains(v["mainland"] ?? ""),
                   ["country", "projected", "checking", "request"].allSatisfy({ ["true", "false"].contains(v[$0] ?? "") }),
                   ["none", "general", "us"].contains(v["permit"] ?? ""),
                   UUID(uuidString: v["instance"] ?? "") != nil,
                   (Int(v["session"] ?? "") ?? 0) > 0, (Int(v["generation"] ?? "") ?? 0) > 0 {
                    if auth == "authorizedWhenInUse" {
                        XCTAssertEqual(v["country"], v["projected"], "Live authorized projection must preserve observed fix")
                    } else {
                        // Never fabricate location or permission. A real revoked
                        // status must be denied, not notDetermined or restricted.
                        XCTAssertEqual(v["projected"], "false")
                        XCTAssertEqual(v["permit"], "none")
                        if v["checking"] != "false" || v["request"] != "false" || v["country"] != "false" {
                            RunLoop.current.run(until: Date().addingTimeInterval(0.2))
                            continue
                        }
                        let expected = v["net"] == "online" && v["mainland"] == "true" ? "中国大陆" : "本地典藏"
                        XCTAssertEqual(rows[0].0, expected, "No-fix source scope must not expand")
                    }
                    XCTAssertEqual(rows[0].1.label, "自动书源 · " + rows[0].0)
                    print("D06_CURRENT_OS_STATE", name, Date().timeIntervalSince1970, rows[0].0, value)
                    v["scope"] = rows[0].0
                    return v
                }
            }
            RunLoop.current.run(until: Date().addingTimeInterval(0.2))
        } while ProcessInfo.processInfo.systemUptime < deadline
        XCTFail("Actual foreground OS permission and source observations absent")
        throw NSError(domain: "D06CurrentOS", code: 2)
    }
    private func open() throws {
        app.launchArguments = ["-shelfAudit", "-d06CurrentOSAudit"]
        app.launch()
        let enter = app.buttons["enter-library"]
        try tap(enter, "normal entrance")
        XCTAssertTrue(enter.waitForNonExistence(timeout: 100))
        try tap(app.buttons["library-store"], "real store")
    }
    private func close(_ name: String) throws {
        mark(name + "-tap")
        try tap(app.buttons["collection-back"], "normal source back")
        XCTAssertTrue(app.buttons["source-language"].waitForNonExistence(timeout: 35))
        XCTAssertTrue(app.buttons["collection-back"].waitForNonExistence(timeout: 20))
        XCTAssertTrue(app.buttons["library-store"].wait(for: \.isHittable, toEqual: true, timeout: 35))
        mark(name + "-returned")
    }
    func testActualGrantBeforeHostRevoke() throws {
        continueAfterFailure = false
        try open()
        _ = try state("notDetermined", "fresh")
        mark("permission-tap")
        try tap(app.buttons["使用大致位置判断地区"], "actual approximate-location permission")
        let springboard = XCUIApplication(bundleIdentifier: "com.apple.springboard")
        let alert = springboard.alerts.firstMatch
        XCTAssertTrue(alert.waitForExistence(timeout: 45))
        XCTAssertEqual(springboard.alerts.count, 1)
        let text = alert.staticTexts.allElementsBoundByIndex.map(\.label).joined(separator: " ")
        XCTAssertTrue(text.contains("知树阅读"))
        XCTAssertTrue(text.localizedCaseInsensitiveContains("location") || text.contains("位置"))
        let allow = alert.buttons.matching(NSPredicate(format: "label IN %@", ["Allow While Using App", "使用 App 时允许", "使用应用时允许", "使用期间允许"]))
        XCTAssertEqual(allow.count, 1, "Exact real while-using permission button required")
        mark("native-grant-tap")
        try tap(allow.firstMatch, "native allow while using")
        XCTAssertTrue(alert.waitForNonExistence(timeout: 30))
        _ = try state("authorizedWhenInUse", "granted")
        try close("grant-close")
        app.terminate()
        XCTAssertEqual(app.state, .notRunning)
        mark("grant-stopped")
    }
    func testActualDeniedAfterHostRevokeAndReopen() throws {
        continueAfterFailure = false
        // The independent host MUST bind genuine successful OS revoke between
        // the grant test and this run, same installed app and data container.
        // This test by itself cannot certify that host transaction.
        try open()
        let revoked = try state("denied", "revoked")
        let springboard = XCUIApplication(bundleIdentifier: "com.apple.springboard")
        XCTAssertFalse(springboard.alerts.firstMatch.exists)
        try tap(app.buttons["使用大致位置判断地区"], "actual denied permission recheck")
        let recheck = try state("denied", "rechecked")
        XCTAssertEqual(revoked["instance"], recheck["instance"])
        XCTAssertEqual(revoked["session"], recheck["session"])
        XCTAssertGreaterThan(Int(recheck["generation"] ?? "") ?? -1, Int(revoked["generation"] ?? "") ?? -1)
        XCTAssertFalse(springboard.alerts.firstMatch.exists)
        try close("deny-first-close")
        try tap(app.buttons["library-store"], "normal store reopen")
        let reopened = try state("denied", "reopened")
        if reopened["instance"] == recheck["instance"] {
            XCTAssertGreaterThan(Int(reopened["session"] ?? "") ?? -1, Int(recheck["session"] ?? "") ?? -1)
        }
        XCTAssertFalse(springboard.alerts.firstMatch.exists)
        try close("deny-second-close")
        app.terminate()
        XCTAssertEqual(app.state, .notRunning)
        mark("deny-stopped")
    }
}
