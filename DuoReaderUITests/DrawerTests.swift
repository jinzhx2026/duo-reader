import XCTest
#if HAS_XCUI_HINGE
import XCUIAutomation
#endif

@MainActor
final class DrawerTests: XCTestCase {
    private let app = XCUIApplication()
    private let rail = ["library-categories", "library-store", "library-search", "library-settings", "library-atlas"]
    private var menu: XCUIElement { app.buttons["library-categories"] }
    private var zone: XCUIElement { app.buttons["zone-1"] }
    private var first: XCUIElement { app.buttons["volume-0"] }
    private var second: XCUIElement { app.buttons["volume-1"] }
    private var title = ""

    private func tap(_ item: XCUIElement) throws {
        let ready = item.waitForExistence(timeout: 20) && item.wait(for: \.isHittable, toEqual: true, timeout: 12)
        _ = try XCTUnwrap(ready ? item : nil, "Not hittable: \(item)")
        item.tap()
    }

    private func start(native: Bool) throws {
        continueAfterFailure = false
        app.launchArguments = ["-shelfAudit", "-hingeFeedback"]
        app.launch()
        let enter = app.buttons["enter-library"]
        XCTAssertTrue(enter.waitForExistence(timeout: 60))
        try tap(enter)
        Thread.sleep(forTimeInterval: 12)
        XCTAssertTrue(enter.waitForNonExistence(timeout: 100))
        XCTAssertTrue(first.waitForExistence(timeout: 45))
        XCTAssertTrue(second.waitForExistence(timeout: 12))
        title = second.label
        XCTAssertFalse(title.isEmpty)
        XCTAssertFalse(app.buttons["hall-levels"].exists)
        if native {
            XCTAssertFalse(zone.exists)
            try tap(menu)
        } else { XCTAssertFalse(menu.exists) }
        try inspect("initial", filtered: false)
        try tap(zone)
        XCTAssertTrue(first.waitForNonExistence(timeout: 15))
        let arrived = XCTNSPredicateExpectation(predicate: NSPredicate(format: "value == %@", "已到馆"), object: zone)
        XCTAssertEqual(XCTWaiter.wait(for: [arrived], timeout: 15), .completed)
        try inspect("filtered", filtered: true)
    }

    private func inspect(_ name: String, filtered: Bool) throws {
        XCTAssertTrue(zone.waitForExistence(timeout: 12))
        Thread.sleep(forTimeInterval: 0.8)
        // During handoff, XCUIScreen can lag the live app window (#357).
        // Retain each mismatch. Never choose an image by brightness or content.
        var screen = XCUIScreen.main.screenshot()
        let deadline = Date().addingTimeInterval(6)
        var retries = 0
        func samePanel(_ rect: CGRect, _ pixels: CGSize) -> Bool {
            abs(min(rect.width, rect.height) - min(pixels.width, pixels.height)) <= 0.5 &&
            abs(max(rect.width, rect.height) - max(pixels.width, pixels.height)) <= 0.5
        }
        while !samePanel(app.frame, screen.image.size), Date() < deadline {
            let stale = XCTAttachment(screenshot: screen)
            stale.name = "handoff-\(name)-\(retries)"
            stale.lifetime = .keepAlways
            add(stale)
            retries += 1
            Thread.sleep(forTimeInterval: 0.3)
            screen = XCUIScreen.main.screenshot()
        }
        print("DRAWER \(name) mismatches=\(retries)")
        let shot = XCTAttachment(screenshot: screen)
        shot.name = name
        shot.lifetime = .keepAlways
        add(shot)
        // A full-screen Duo reports portrait app.frame even when the active
        // image and accessibility frames are landscape. Require both extents.
        let host = app.frame
        let size = screen.image.size
        XCTAssertEqual(min(host.width, host.height), min(size.width, size.height), accuracy: 0.5)
        XCTAssertEqual(max(host.width, host.height), max(size.width, size.height), accuracy: 0.5)
        let bounds = CGRect(origin: host.origin, size: size)
        print("DRAWER window=\(host) displayed=\(bounds)")
        let query = app.textFields["book-query"].frame
        let native = menu.exists
        print("DRAWER \(name) epoch=\(Date().timeIntervalSince1970) host=\(bounds) native=\(native) query=\(query) book=\(second.label) zone=\(zone.value ?? "-")")
        XCTAssertEqual(second.label, title)
        XCTAssertEqual(first.exists, !filtered)
        if filtered { XCTAssertEqual(zone.value as? String, "已到馆") }
        var occupied = [CGRect]()
        let names = (native ? rail : []) + (0..<4).map { "zone-\($0)" }
        for id in names {
            let item = app.buttons[id]
            let r = item.frame
            print("DRAWER \(name) \(id) \(r) hittable=\(item.isHittable)")
            XCTAssertTrue(item.isHittable && bounds.contains(r), id)
            XCTAssertGreaterThanOrEqual(min(r.width, r.height), 43.9, id)
            let core = r.insetBy(dx: 1, dy: 1)
            XCTAssertFalse(core.intersects(query) || core.intersects(second.frame), id)
            XCTAssertFalse(occupied.contains { $0.intersects(core) }, id)
            occupied.append(core)
        }
    }

    private func toggleDrawer(_ label: String = "reopened") throws {
        try tap(menu)
        XCTAssertTrue(zone.waitForNonExistence(timeout: 10))
        XCTAssertFalse(first.exists)
        XCTAssertEqual(second.label, title)
        try tap(menu)
        try inspect(label, filtered: true)
    }

    private func resetFilter() throws {
        try tap(zone)
        XCTAssertTrue(first.waitForExistence(timeout: 12))
        XCTAssertEqual(zone.value as? String, "前往")
        XCTAssertEqual(second.label, title)
        print("DRAWER reset epoch=\(Date().timeIntervalSince1970)")
    }

    func testDuoDrawer() throws {
        #if HAS_XCUI_HINGE
        let hinge = try XCTUnwrap(XCUIDevice.shared.hinge)
        let original = hinge.angle
        defer { hinge.angle = original }
        hinge.angle = 0
        try start(native: true)
        try toggleDrawer()
        let cover = app.frame.size
        for (stage, angle) in [("half", CGFloat.pi/2), ("open", .pi), ("cover", 0)] {
            hinge.angle = angle
            Thread.sleep(forTimeInterval: 2)
            XCTAssertEqual(hinge.angle, angle, accuracy: 0.05)
            XCTAssertEqual(app.frame.size == cover, angle == 0)
            try inspect(stage, filtered: true)
            if stage == "half" { try toggleDrawer("half-reopened") }
        }
        XCTAssertTrue(menu.exists)
        try resetFilter()
        #else
        XCTFail("XCUIHinge required")
        #endif
    }

    func testPhoneDirectory() throws {
        let d = XCUIDevice.shared
        defer { d.orientation = .portrait }
        try start(native: false)
        d.orientation = .landscapeLeft
        Thread.sleep(forTimeInterval: 2)
        XCTAssertGreaterThan(app.frame.width, app.frame.height)
        try inspect("landscape", filtered: true)
        try resetFilter()
    }
}
