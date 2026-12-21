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
    private var ninth = false
    private var targetTitle: String { cycling ? "文学2" : (ninth ? "九层定位校验册" : "第五架校验册") }

    private func tap(_ item: XCUIElement) throws {
        let ready = item.waitForExistence(timeout: 20) && item.wait(for: \.isHittable, toEqual: true, timeout: 12)
        _ = try XCTUnwrap(ready ? item : nil, "Not hittable: \(item)")
        item.tap()
    }

    private func start(native: Bool, levels: Bool = false) throws {
        continueAfterFailure = false
        app.launchArguments = ["-shelfAudit", "-hingeFeedback"]
        if levels { app.launchArguments.append(ninth ? "-ninthFloorTest" : "-fiveRackTest") }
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
        XCTAssertEqual(app.buttons["hall-levels"].exists, levels)
        if native {
            XCTAssertFalse(zone.exists)
            try tap(menu)
        } else { XCTAssertFalse(menu.exists) }
        if !levels { try inspect("initial", filtered: false) }
        try tap(zone)
        XCTAssertTrue(first.waitForNonExistence(timeout: 15))
        let arrived = XCTNSPredicateExpectation(predicate: NSPredicate(format: "value == %@", "已到馆"), object: zone)
        XCTAssertEqual(XCTWaiter.wait(for: [arrived], timeout: 15), .completed)
        if !levels { try inspect("filtered", filtered: true) }
    }

    private func capture(_ name: String) -> CGRect {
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
        return bounds
    }

    private func inspect(_ name: String, filtered: Bool) throws {
        XCTAssertTrue(zone.waitForExistence(timeout: 12))
        let bounds = capture(name)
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

    private func checkTile(_ item: XCUIElement, _ bounds: CGRect) {
        print("FLOORS \(item.identifier) label=\(item.label) frame=\(item.frame) hit=\(item.isHittable)")
        XCTAssertTrue(item.isHittable && bounds.contains(item.frame))
        XCTAssertGreaterThanOrEqual(item.frame.height, 43.9)
    }

    private func goUp(native: Bool) throws {
        try start(native: native, levels: true)
        XCTAssertEqual(title, "长河落日")
        XCTAssertEqual(zone.label, "地理")
        try findUpperRack()
    }

    private func findUpperRack() throws {
        try tap(app.buttons["hall-levels"])
        let filter = app.textFields["levels-filter"]
        try tap(filter)
        filter.typeText(ninth ? "9-a01" : "2-a01")
        let hit = app.buttons[ninth ? "level-book-9-A01" : "level-book-2-A01"]
        XCTAssertTrue(hit.waitForExistence(timeout: 16))
        XCTAssertTrue(hit.label.contains(targetTitle) && hit.label.contains(ninth ? "9-A01" : "2-A01"))
        XCTAssertFalse(app.buttons[ninth ? "level-book-9-B01" : "level-book-2-B01"].exists)
        XCTAssertFalse(app.buttons["floor-0"].exists)
        let rack = app.buttons[ninth ? "level-rack-32" : "level-rack-4"]
        XCTAssertTrue(rack.waitForExistence(timeout: 10))
        XCTAssertTrue(rack.label.contains(plaqueName ?? "技术") && rack.label.contains("1 册"))
        checkTile(hit, capture("search"))
        if !rack.isHittable { app.swipeUp() }
        checkTile(rack, capture(ninth ? "ninth-floor" : "fifth-rack"))
        try tap(rack)
        XCTAssertTrue(app.buttons["levels-close"].waitForNonExistence(timeout: 15))
        let active = app.buttons["zone-0"]
        if cycling && menu.exists && !active.exists {
            // On Duo the category buttons are mounted only inside the open drawer.
            XCTAssertTrue(first.waitForExistence(timeout: 15))
            XCTAssertEqual(first.label, targetTitle)
            _ = capture("located-before-drawer")
            try tap(menu)
        }
        let arrived = XCTNSPredicateExpectation(predicate: NSPredicate(format: "value == %@", "已到馆"), object: active)
        XCTAssertEqual(XCTWaiter.wait(for: [arrived], timeout: 25), .completed)
        try verifyFloor("upstairs")
    }

    private func verifyFloor(_ stage: String) throws {
        let bounds = capture(stage)
        let tech = app.buttons["zone-0"]
        XCTAssertEqual(tech.label, plaqueName ?? (ninth ? "技术 · 29" : "技术"))
        XCTAssertEqual(tech.value as? String, "已到馆")
        XCTAssertTrue(first.waitForExistence(timeout: 12))
        XCTAssertEqual(first.label, targetTitle)
        XCTAssertFalse(second.exists)
        print("FLOORS \(stage) epoch=\(Date().timeIntervalSince1970) book=\(first.label) display=\(bounds)")
        checkTile(tech, bounds)
        checkTile(first, bounds)
        let levels = app.buttons["hall-levels"]
        XCTAssertTrue(levels.isHittable && bounds.contains(levels.frame))
        var frames = [tech.frame]
        for i in 1...3 {
            let empty = app.buttons["zone-\(i)"]
            XCTAssertTrue(empty.exists && !empty.isEnabled)
            XCTAssertEqual(empty.label, "空位")
            let r = empty.frame
            XCTAssertTrue(bounds.contains(r))
            XCTAssertGreaterThanOrEqual(min(r.width, r.height), 43.9)
            XCTAssertFalse(frames.contains { $0.insetBy(dx: 1, dy: 1).intersects(r.insetBy(dx: 1, dy: 1)) })
            frames.append(r)
        }
        for frame in frames {
            XCTAssertFalse(frame.intersects(levels.frame) || frame.intersects(first.frame))
            if menu.exists { XCTAssertFalse(frame.intersects(menu.frame)) }
        }
    }

    private func returnToGeography() throws {
        try tap(app.buttons["hall-levels"])
        XCTAssertTrue(app.buttons["上楼"].waitForExistence(timeout: 10))
        XCTAssertFalse(app.buttons["上楼"].isEnabled)
        let geo = app.buttons["level-rack-1"]
        if ninth {
            XCTAssertTrue(app.staticTexts["当前第 9 层 · 共 9 层"].waitForExistence(timeout: 10))
            checkTile(app.buttons["level-rack-32"], capture("unfiltered-nine"))
            for _ in 0..<14 {
                if geo.exists && geo.isHittable && app.frame.contains(geo.frame) { break }
                app.swipeDown()
            }
        } else if !geo.isHittable { app.swipeDown() }
        XCTAssertTrue(geo.waitForExistence(timeout: 10))
        XCTAssertTrue(geo.label.contains("地理"))
        checkTile(geo, capture("downstairs"))
        try tap(geo)
        XCTAssertTrue(app.buttons["levels-close"].waitForNonExistence(timeout: 15))
        let arrived = XCTNSPredicateExpectation(predicate: NSPredicate(format: "value == %@", "已到馆"), object: zone)
        XCTAssertEqual(XCTWaiter.wait(for: [arrived], timeout: 20), .completed)
        XCTAssertEqual(zone.label, "地理")
        try inspect("geography-return", filtered: true)
        try tap(app.buttons["hall-levels"])
        XCTAssertTrue(app.buttons["下楼"].waitForExistence(timeout: 12))
        XCTAssertFalse(app.buttons["下楼"].isEnabled)
        try tap(app.buttons["levels-close"])
        XCTAssertTrue(app.buttons["levels-close"].waitForNonExistence(timeout: 12))
        XCTAssertEqual(second.label, title)
        print("FLOORS restored \(title) epoch=\(Date().timeIntervalSince1970)")
    }

    func testDuoFloors() throws { try duoLevels() }
    func testDuoNinth() throws { ninth = true; try duoLevels() }
    func testPhoneNinth() throws { ninth = true; try phoneLevels() }
    private func duoLevels() throws {
        #if HAS_XCUI_HINGE
        let h = try XCTUnwrap(XCUIDevice.shared.hinge)
        let original = h.angle
        defer { h.angle = original }
        h.angle = 0
        try goUp(native: true)
        let cover = app.frame.size
        for (stage, angle) in [("half", CGFloat.pi/2), ("open", .pi), ("cover", 0)] {
            h.angle = angle
            Thread.sleep(forTimeInterval: 2)
            XCTAssertEqual(h.angle, angle, accuracy: 0.05)
            XCTAssertEqual(app.frame.size == cover, angle == 0)
            try verifyFloor(stage)
        }
        try returnToGeography()
        #else
        XCTFail("XCUIHinge required")
        #endif
    }

    func testPhoneFloors() throws { try phoneLevels() }
    private func phoneLevels() throws {
        try goUp(native: false)
        try returnToGeography()
    }
    private var plaqueName: String?
    private var cycling = false
    private var cycleID: String { String(repeating: "0", count: 63) + "2" }

    private func verifyItem(_ name: String, _ suffix: String) {
        let row = app.buttons["owned-" + name]
        XCTAssertTrue(row.waitForExistence(timeout: 12))
        let correct = XCTNSPredicateExpectation(predicate: NSPredicate(format: "label ENDSWITH %@", suffix), object: row)
        XCTAssertEqual(XCTWaiter.wait(for: [correct], timeout: 12), .completed, row.label)
        print("CYCLE \(row.label) epoch=\(Date().timeIntervalSince1970)")
    }

    private func selectSecond() throws {
        try tap(app.buttons["batch-start"])
        let target = app.buttons["batch-item-" + cycleID]
        try tap(target)
        XCTAssertEqual(target.value as? String, "已选")
    }

    private func closeInventory() throws {
        try tap(app.buttons["personal-close"])
        XCTAssertTrue(app.buttons["personal-close"].waitForNonExistence(timeout: 15))
    }

    private func cycleInventory(hinge: () throws -> Void) throws {
        continueAfterFailure = false
        cycling = true
        app.launchArguments = ["-shelfAudit", "-hingeFeedback", "-shelfCycleTest"]
        app.launch()
        let gate = app.buttons["enter-library"]
        XCTAssertTrue(gate.waitForExistence(timeout: 60))
        try tap(gate)
        XCTAssertTrue(gate.waitForNonExistence(timeout: 100))
        let manage = app.buttons["personal-shelf"]
        let levels = app.buttons["hall-levels"]
        XCTAssertTrue(manage.waitForExistence(timeout: 45))
        XCTAssertFalse(levels.exists)
        _ = capture("initial-four")
        try tap(manage)
        verifyItem("文学1", "文学，1-A02")
        verifyItem("文学2", "文学，1-A03")
        _ = capture("before-move")
        try selectSecond()
        try tap(app.buttons["batch-move"])
        try tap(app.buttons["batch-to-tech"])
        verifyItem("文学2", "技术，2-A01")
        verifyItem("文学1", "文学，1-A02")
        _ = capture("after-move")
        try closeInventory()
        try findUpperRack()
        try hinge()
        try tap(manage)
        try selectSecond()
        try tap(app.buttons["batch-trash"])
        try tap(app.alerts.buttons["移除"])
        let bin = app.buttons["collection-trash"]
        XCTAssertTrue(bin.waitForExistence(timeout: 12))
        XCTAssertEqual(bin.label, "回收站 1 册")
        XCTAssertFalse(app.buttons["owned-文学2"].exists)
        verifyItem("文学1", "文学，1-A02")
        _ = capture("archived")
        try closeInventory()
        XCTAssertTrue(manage.waitForExistence(timeout: 15))
        XCTAssertTrue(levels.waitForNonExistence(timeout: 15))
        XCTAssertTrue(app.buttons["volume-0"].waitForExistence(timeout: 15))
        XCTAssertFalse(first.label.isEmpty)
        XCTAssertNotEqual(first.label, "文学2")
        _ = capture("back-to-four")
        try tap(manage)
        try tap(bin)
        let restore = app.buttons["restore-" + cycleID]
        XCTAssertTrue(restore.waitForExistence(timeout: 12))
        _ = capture("bin")
        try tap(restore)
        XCTAssertTrue(restore.waitForNonExistence(timeout: 12))
        try tap(app.buttons["collection-back"])
        verifyItem("文学1", "文学，1-A02")
        verifyItem("文学2", "技术，2-A01")
        XCTAssertEqual(bin.label, "回收站 0 册")
        _ = capture("recovered")
        try closeInventory()
        try findUpperRack()
        _ = capture("restored-rack")
        print("CYCLE moved archived recovered 2-A01")
    }

    func testDuoCycle() throws {
        #if HAS_XCUI_HINGE
        let h = try XCTUnwrap(XCUIDevice.shared.hinge)
        let original = h.angle
        defer { h.angle = original }
        h.angle = 0
        try cycleInventory {
            let outer = app.frame.size
            for angle in [CGFloat.pi, 0] {
                h.angle = angle
                Thread.sleep(forTimeInterval: 2)
                XCTAssertEqual(h.angle, angle, accuracy: 0.05)
                XCTAssertEqual(app.frame.size == outer, angle == 0)
                try verifyFloor(angle == 0 ? "cover" : "open")
            }
        }
        #else
        XCTFail("XCUIHinge required")
        #endif
    }

    func testPhoneCycle() throws { try cycleInventory {} }

    private func pickOrbit() throws {
        try tap(app.buttons["collection-local"])
        Thread.sleep(forTimeInterval: 3)
        _ = capture("system-picker")
        let file = app.cells.matching(NSPredicate(format: "label BEGINSWITH %@ OR identifier BEGINSWITH %@", "OrbitD10", "OrbitD10")).firstMatch
        let folder = app.cells["知树阅读, Container"]
        func choose(_ names: [String]) throws -> Bool {
            let entry = app.descendants(matching: .any).matching(NSPredicate(format: "label IN %@", names as NSArray)).firstMatch
            if entry.waitForExistence(timeout: 2), entry.isHittable {
                try tap(entry)
                Thread.sleep(forTimeInterval: 1)
                return true
            }
            return false
        }
        for _ in 0..<5 {
            if file.waitForExistence(timeout: 2) { break }
            if folder.waitForExistence(timeout: 3) {
                let search = app.searchFields.firstMatch
                try tap(search)
                search.typeText("OrbitD10")
                _ = file.waitForExistence(timeout: 15)
                _ = capture("system-search")
                break
            }
            if try choose(["On My iPhone","我的 iPhone","On My iPhone Duo"]) { continue }
            if try choose(["Browse","浏览"]) { continue }
            break
        }
        _ = capture("files-location")
        if !file.exists { print(app.debugDescription) }
        try tap(file)
        Thread.sleep(forTimeInterval: 1)
        if !app.buttons["owned-OrbitD10"].exists {
            _ = try choose(["Open","打开","选择","Done","完成"])
        }
        print("PICK selected epoch=\(Date().timeIntervalSince1970)")
    }

    private func importOrbit(service: Bool = false, hinge: () throws -> Void) throws {
        continueAfterFailure = false
        app.launchArguments = ["-shelfAudit","-hingeFeedback","-orbitPicker"]
        if service { app.launchArguments.append("-orbitService") }
        app.launch()
        let gate = app.buttons["enter-library"]
        XCTAssertTrue(gate.waitForExistence(timeout: 60))
        try tap(gate)
        XCTAssertTrue(gate.waitForNonExistence(timeout: 100))
        let manage = app.buttons["personal-shelf"]
        XCTAssertTrue(manage.waitForExistence(timeout: 45))
        if menu.exists { try tap(menu) }
        try tap(app.buttons["zone-0"])
        let slot = app.buttons["volume-4"]
        XCTAssertFalse(slot.exists)
        _ = capture("literature-empty")
        try tap(manage)
        let count = app.staticTexts["owned-count"]
        XCTAssertTrue(count.waitForExistence(timeout: 15))
        XCTAssertTrue(count.label.contains("藏书 0 册"))
        if service {
            try tap(app.buttons["orbit-service-only"])
            print("SERVICE direct receive only")
        } else {
            XCTAssertFalse(app.buttons["orbit-service-only"].exists)
            try pickOrbit()
        }
        verifyItem("OrbitD10", "文学，1-A02")
        XCTAssertTrue(count.label.contains("藏书 1 册"))
        _ = capture("imported")
        let query = app.textFields["书名或作者"]
        try tap(query)
        query.typeText("OrbitD10")
        verifyItem("OrbitD10", "文学，1-A02")
        _ = capture("found")
        try closeInventory()
        func checkSlot(_ stage: String) throws {
            XCTAssertTrue(slot.waitForExistence(timeout: 15))
            XCTAssertEqual(slot.label, "OrbitD10")
            XCTAssertTrue(slot.wait(for: \.isHittable, toEqual: true, timeout: 12))
            _ = capture(stage)
        }
        try checkSlot("literature-added")
        try hinge()
        try checkSlot("literature-return")
        try tap(manage)
        try tap(app.buttons["batch-start"])
        let only = app.buttons.matching(NSPredicate(format: "identifier BEGINSWITH 'batch-item-'"))
        XCTAssertEqual(only.count, 1)
        try tap(only.element)
        try tap(app.buttons["batch-trash"])
        try tap(app.alerts.buttons["移除"])
        XCTAssertTrue(app.buttons["undo-removal"].waitForExistence(timeout: 15))
        XCTAssertTrue(count.label.contains("藏书 0 册"))
        try closeInventory()
        XCTAssertTrue(slot.waitForNonExistence(timeout: 15))
        _ = capture("literature-removed")
        try tap(manage)
        try tap(app.buttons["undo-removal"])
        verifyItem("OrbitD10", "文学，1-A02")
        try closeInventory()
        try checkSlot("literature-restored")
        print(service ? "SERVICE imported archived restored OrbitD10 1-A02" : "PICK system imported archived restored OrbitD10 1-A02")
    }

    func testPhonePicker() throws { try importOrbit {} }
    func testPhoneService() throws { try importOrbit(service: true) {} }
    func testDuoPicker() throws { try duoOrbit(service: false) }
    func testDuoService() throws { try duoOrbit(service: true) }
    private func duoOrbit(service: Bool) throws {
        #if HAS_XCUI_HINGE
        let h = try XCTUnwrap(XCUIDevice.shared.hinge)
        let saved = h.angle
        defer { h.angle = saved }
        h.angle = 0
        try importOrbit(service: service) {
            let outer = app.frame.size
            for angle in [CGFloat.pi,0] {
                h.angle = angle
                Thread.sleep(forTimeInterval: 2)
                XCTAssertEqual(h.angle, angle, accuracy: 0.05)
                XCTAssertEqual(app.frame.size == outer, angle == 0)
                let slot = app.buttons["volume-4"]
                XCTAssertTrue(slot.waitForExistence(timeout: 15))
                XCTAssertEqual(slot.label, "OrbitD10")
                XCTAssertTrue(slot.isHittable)
                _ = capture(angle == 0 ? "orbit-cover" : "orbit-open")
            }
        }
        #else
        XCTFail("XCUIHinge required")
        #endif
    }

    private func fourSamples(_ stage: String) {
        let titles = ["雾港来信","长河落日","夜行手记","纸上山河"]
        let cards = app.buttons.matching(NSPredicate(format: "identifier BEGINSWITH 'volume-'"))
        XCTAssertTrue(first.waitForExistence(timeout: 20))
        XCTAssertEqual(cards.count, 4)
        for (i, name) in titles.enumerated() {
            let card = app.buttons["volume-\(i)"]
            XCTAssertEqual(card.label, name)
        }
        let bounds = capture(stage)
        print("D01 frames \(stage) screen=\(bounds) first=\(first.frame) levels=\(app.buttons["hall-levels"].frame) menu=\(menu.exists ? menu.frame : .zero)")
        let ready = first.wait(for: \.isHittable, toEqual: true, timeout: 12)
        if !ready {
            _ = capture(stage + "-blocked")
            print(app.debugDescription)
        }
        XCTAssertTrue(ready)
        XCTAssertTrue(bounds.contains(first.frame))
        print("D01 \(stage) \(titles) \(app.frame)")
    }

    private func emptyHistory(hinge: () throws -> Void) throws {
        continueAfterFailure = false
        app.launchArguments = ["-shelfAudit","-hingeFeedback","-fiveRackTest","-emptyRecents"]
        app.launch()
        let gate = app.buttons["enter-library"]
        XCTAssertTrue(gate.waitForExistence(timeout: 60))
        try tap(gate)
        XCTAssertTrue(gate.waitForNonExistence(timeout: 100))
        let levels = app.buttons["hall-levels"]
        XCTAssertTrue(levels.waitForExistence(timeout: 45))
        fourSamples("ground")
        try tap(levels)
        try tap(app.buttons["上楼"])
        XCTAssertTrue(app.buttons["levels-close"].waitForNonExistence(timeout: 20))
        fourSamples("upper")
        try tap(levels)
        XCTAssertTrue(app.staticTexts["当前第 2 层 · 共 2 层"].waitForExistence(timeout: 12))
        XCTAssertFalse(app.buttons["上楼"].isEnabled)
        try tap(app.buttons["levels-close"])
        XCTAssertTrue(app.buttons["levels-close"].waitForNonExistence(timeout: 15))
        try hinge()
        fourSamples("before-open")
        try tap(first)
        XCTAssertTrue(levels.waitForNonExistence(timeout: 25))
        Thread.sleep(forTimeInterval: 6)
        _ = capture("sample-reader")
        print("D01 tapped 雾港来信")
    }

    func testPhoneRecent() throws { try emptyHistory {} }
    func testDuoRecent() throws {
        #if HAS_XCUI_HINGE
        let h = try XCTUnwrap(XCUIDevice.shared.hinge)
        let saved = h.angle
        defer { h.angle = saved }
        h.angle = 0
        try emptyHistory {
            let outer = app.frame.size
            for angle in [CGFloat.pi,0] {
                h.angle = angle
                Thread.sleep(forTimeInterval: 2)
                XCTAssertEqual(h.angle, angle, accuracy: 0.05)
                XCTAssertEqual(app.frame.size == outer, angle == 0)
                fourSamples(angle == 0 ? "cover" : "open")
            }
        }
        #else
        XCTFail("XCUIHinge required")
        #endif
    }

    private func ordered(_ stage: String, restarted: Bool = false) throws {
        let names = ["文学4","星河观测日志与远方灯塔的漫长冬夜","文学3","文学2"]
        let bounds = capture(stage)
        let order = restarted ? [1,0,2,3] : [0,1,2,3]
        let cards = app.buttons.matching(NSPredicate(format: "identifier BEGINSWITH 'volume-'"))
        XCTAssertEqual(cards.count, 4)
        var right = app.buttons["hall-levels"].frame.maxX
        for (n, index) in order.enumerated() {
            let card = app.buttons["volume-\(4+n)"]
            XCTAssertEqual(card.label, names[index])
            let rect = card.frame
            print("ORDER \(stage) \(n) \(card.label) \(rect)")
            XCTAssertGreaterThanOrEqual(rect.minX, right - 0.5)
            right = rect.maxX
            do {
                XCTAssertGreaterThanOrEqual(rect.width, 44)
                XCTAssertGreaterThanOrEqual(rect.height, 43.9)
                XCTAssertTrue(bounds.insetBy(dx: -0.5, dy: -0.5).contains(rect))
                XCTAssertTrue(card.wait(for: \.isHittable, toEqual: true, timeout: 12))
            }
        }
    }

    private func orderHistory(hinge: () throws -> Void) throws {
        continueAfterFailure = false
        app.launchEnvironment["D01_RUN"] = UUID().uuidString
        app.launchArguments = ["-shelfAudit","-hingeFeedback","-fiveRackTest"]
        func enter() throws {
            app.launch()
            let gate = app.buttons["enter-library"]
            XCTAssertTrue(gate.waitForExistence(timeout: 60))
            try tap(gate)
            XCTAssertTrue(gate.waitForNonExistence(timeout: 100))
            XCTAssertTrue(app.buttons["hall-levels"].waitForExistence(timeout: 45))
        }
        try enter()
        try ordered("initial")
        try hinge()
        try tap(app.buttons["volume-5"])
        XCTAssertTrue(app.buttons["hall-levels"].waitForNonExistence(timeout: 30))
        Thread.sleep(forTimeInterval: 9)
        _ = capture("cross-floor-reader")
        // Let the simulator detach the foreground rendering surface before termination.
        XCUIDevice.shared.press(.home)
        XCTAssertTrue(app.wait(for: .runningBackground, timeout: 8) || app.state == .runningBackgroundSuspended)
        print("ORDER background before restart")
        Thread.sleep(forTimeInterval: 5)
        app.terminate()
        app.launchArguments.append("-orderReload")
        try enter()
        try ordered("restart", restarted: true)
        print("ORDER reopened 5432")
    }

    func testPhoneOrder() throws { try orderHistory {} }
    func testDuoOrder() throws {
        #if HAS_XCUI_HINGE
        let h = try XCTUnwrap(XCUIDevice.shared.hinge)
        let saved = h.angle
        defer { h.angle = saved }
        h.angle = 0
        try orderHistory {
            let outer = app.frame.size
            for angle in [CGFloat.pi,0] {
                h.angle = angle
                Thread.sleep(forTimeInterval: 2)
                XCTAssertEqual(h.angle, angle, accuracy: 0.05)
                XCTAssertEqual(app.frame.size == outer, angle == 0)
                try ordered(angle == 0 ? "cover" : "open")
            }
        }
        #else
        XCTFail("XCUIHinge required")
        #endif
    }

    private func lensStart(native: Bool, quiet: Bool = false) throws {
        continueAfterFailure = false
        app.launchArguments = ["-shelfAudit","-hingeFeedback","-fiveRackTest","-emptyRecents","-lensProof"]
        if quiet { app.launchArguments += ["-desk.quiet","YES","-quietLens"] }
        app.launch()
        let gate = app.buttons["enter-library"]
        XCTAssertTrue(gate.waitForExistence(timeout: 60))
        try tap(gate)
        XCTAssertTrue(gate.waitForNonExistence(timeout: 100))
        XCTAssertTrue(first.waitForExistence(timeout: 45))
        if native { try tap(menu) }
        XCTAssertTrue(zone.waitForExistence(timeout: 15))
        XCTAssertEqual(zone.label, "地理与世界山川河流图鉴")
        title = "长河落日"
        if !quiet { try lensDrag() }
    }

    private func lensDrag() throws {
        try inspect("lens-initial", filtered: false)
        let left = app.buttons["zone-0"], right = app.buttons["zone-3"]
        XCTAssertGreaterThan(right.frame.midX, left.frame.midX)
        XCTAssertEqual(left.frame.midY, right.frame.midY, accuracy: 1)
        func drag(_ from: XCUIElement, _ to: XCUIElement, dx: CGFloat = 0, dy: CGFloat = 0) {
            let center = CGVector(dx: 0.5, dy: 0.5)
            let end = to.coordinate(withNormalizedOffset: center).withOffset(CGVector(dx: dx, dy: dy))
            from.coordinate(withNormalizedOffset: center).press(forDuration: 0.15, thenDragTo: end, withVelocity: .slow, thenHoldForDuration: 0.7)
            Thread.sleep(forTimeInterval: 0.8)
        }
        drag(right, zone)
        let arrived = XCTNSPredicateExpectation(predicate: NSPredicate(format: "value == %@", "已到馆"), object: zone)
        XCTAssertEqual(XCTWaiter.wait(for: [arrived], timeout: 20), .completed)
        try inspect("lens-selected", filtered: true)
        for (name, target, dx, dy) in [("left", left, -28.0, 0.0), ("right", right, 30.0, 0.0), ("outside", right, 0.0, -72.0)] {
            drag(zone, target, dx: CGFloat(dx), dy: CGFloat(dy))
            _ = capture("lens-" + name)
            XCTAssertEqual(zone.value as? String, "已到馆")
            XCTAssertEqual(second.label, title)
            XCTAssertFalse(first.exists)
            print("LENS cancelled \(name) epoch=\(Date().timeIntervalSince1970)")
        }
    }

    func testPhoneLens() throws {
        try lensStart(native: false)
        try resetFilter()
    }

    func testDuoLens() throws {
        #if HAS_XCUI_HINGE
        let h = try XCTUnwrap(XCUIDevice.shared.hinge)
        let saved = h.angle
        defer { h.angle = saved }
        h.angle = 0
        try lensStart(native: true)
        let outer = app.frame.size
        for angle in [CGFloat.pi,0] {
            h.angle = angle
            let deadline = Date().addingTimeInterval(25)
            repeat { Thread.sleep(forTimeInterval: 1) }
            while (app.frame.size == outer) != (angle == 0) && Date() < deadline
            XCTAssertEqual(h.angle, angle, accuracy: 0.05)
            XCTAssertEqual(app.frame.size == outer, angle == 0)
            try inspect(angle == 0 ? "lens-cover" : "lens-open", filtered: true)
        }
        try resetFilter()
        #else
        XCTFail("XCUIHinge required")
        #endif
    }

    func testPhoneQuietLens() throws {
        try lensStart(native: false, quiet: true)
        try lensDrag()
        try resetFilter()
    }

    func testDuoQuietLens() throws {
        #if HAS_XCUI_HINGE
        let h = try XCTUnwrap(XCUIDevice.shared.hinge)
        let saved = h.angle
        defer { h.angle = saved }
        h.angle = 0
        try lensStart(native: true, quiet: true)
        let outer = app.frame.size
        for angle in [CGFloat.pi/2, .pi, 0] {
            h.angle = angle
            let deadline = Date().addingTimeInterval(25)
            repeat { Thread.sleep(forTimeInterval: 1) }
            while (app.frame.size == outer) != (angle == 0) && Date() < deadline
            XCTAssertEqual(h.angle, angle, accuracy: 0.05)
            XCTAssertEqual(app.frame.size == outer, angle == 0)
            print("QUIET angle=\(angle) size=\(app.frame.size)")
            if angle == 0 {
                try inspect("quiet-cover", filtered: true)
            } else {
                try lensDrag()
            }
            try resetFilter()
            if angle == .pi {
                try tap(zone)
                XCTAssertTrue(first.waitForNonExistence(timeout: 15))
            }
        }
        #else
        XCTFail("XCUIHinge required")
        #endif
    }

    private func plaqueProof(hinge: () throws -> Void) throws {
        continueAfterFailure = false
        cycling = true
        plaqueName = "星港"
        app.launchArguments = ["-shelfAudit", "-hingeFeedback", "-fiveRackTest", "-plaqueProof"]
        app.launch()
        let gate = app.buttons["enter-library"]
        XCTAssertTrue(gate.waitForExistence(timeout: 60))
        try tap(gate)
        XCTAssertTrue(gate.waitForNonExistence(timeout: 100))
        try findUpperRack()
        try tap(app.buttons["personal-shelf"])
        verifyItem("文学2", "星港，2-A01")
        try tap(app.buttons["collection-groups"])
        let edit = app.buttons["edit-orbit-d05"]
        try tap(edit)
        try tap(app.buttons["category-clear"])
        let field = app.textFields["category-name"]
        try tap(field)
        let name = "OrbitalArchiveDelta"
        field.typeText(name)
        XCTAssertEqual(field.value as? String, name)
        _ = capture("rename")
        try tap(app.buttons["category-save"])
        XCTAssertTrue(field.waitForNonExistence(timeout: 15))
        XCTAssertTrue(edit.waitForExistence(timeout: 15))
        XCTAssertTrue(edit.label.contains(name), edit.label)
        _ = capture("same-id")
        try tap(app.buttons["collection-back"])
        verifyItem("文学2", name + "，2-A01")
        try closeInventory()
        plaqueName = name
        try findUpperRack()
        try hinge()
        print("D05 orbit-d05 renamed 2-A01")
    }

    func testPhonePlaque() throws { try plaqueProof {} }
    func testDuoPlaque() throws {
        #if HAS_XCUI_HINGE
        let h = try XCTUnwrap(XCUIDevice.shared.hinge)
        let original = h.angle
        defer { h.angle = original }
        h.angle = 0
        try plaqueProof {
            let outer = app.frame.size
            for angle in [CGFloat.pi / 2, CGFloat.pi, 0] {
                h.angle = angle
                Thread.sleep(forTimeInterval: 2)
                XCTAssertEqual(h.angle, angle, accuracy: 0.05)
                XCTAssertEqual(app.frame.size == outer, angle == 0)
                if menu.exists && !app.buttons["zone-0"].exists { try tap(menu) }
                try verifyFloor("plaque-\(angle)")
            }
        }
        #else
        XCTFail("XCUIHinge required")
        #endif
    }

    private func twinProof(expand: () throws -> Void) throws {
        continueAfterFailure = false
        app.launchArguments = ["-shelfAudit", "-hingeFeedback", "-fiveRackTest", "-twinProof"]
        app.launch()
        let gate = app.buttons["enter-library"]
        XCTAssertTrue(gate.waitForExistence(timeout: 60))
        try tap(gate)
        XCTAssertTrue(gate.waitForNonExistence(timeout: 100))
        try expand()
        let names = ["星港深空观测与航行档案甲", "星港深空观测与航行档案乙"]
        let books = ["Orbit1", "Orbit2"]
        let codes = ["2-A01", "2-B01"]
        for pass in 0...1 {
            try tap(app.buttons["hall-levels"])
            let field = app.textFields["levels-filter"]
            try tap(field)
            field.typeText("Orbit\n")
            XCTAssertTrue(app.keyboards.firstMatch.waitForNonExistence(timeout: 10))
            for i in 0...1 {
                let hit = app.buttons["level-book-" + codes[i]]
                XCTAssertTrue(hit.waitForExistence(timeout: 15))
                XCTAssertTrue(hit.label.contains(books[i ^ pass]) && hit.label.contains(codes[i]), hit.label)
                print("TWIN \(pass) \(hit.label)")
            }
            let left = app.buttons["level-rack-4"]
            let right = app.buttons["level-rack-5"]
            for _ in 0..<3 {
                if left.isHittable && right.isHittable && app.frame.contains(right.frame) { break }
                app.swipeUp()
            }
            let bounds = capture("directory-\(pass)")
            for (i, button) in [left,right].enumerated() {
                XCTAssertTrue(button.label.contains(names[i ^ pass]), button.label)
                checkTile(button, bounds)
            }
            XCTAssertFalse(left.frame.intersects(right.frame))
            try tap(left)
            XCTAssertTrue(app.buttons["levels-close"].waitForNonExistence(timeout: 15))
            XCTAssertTrue(first.waitForExistence(timeout: 20))
            if menu.exists && !app.buttons["zone-0"].exists { try tap(menu) }
            let active = app.buttons["zone-0"]
            let arrived = XCTNSPredicateExpectation(predicate: NSPredicate(format: "value == %@", "已到馆"), object: active)
            XCTAssertEqual(XCTWaiter.wait(for: [arrived], timeout: 25), .completed)
            XCTAssertEqual(active.label, names[pass])
            XCTAssertEqual(first.label, books[pass])
            let hall = capture("twins-\(pass)")
            checkTile(first, hall)
            checkTile(active, hall)
            XCTAssertFalse(active.frame.intersects(first.frame))
            if pass == 1 { break }
            try tap(app.buttons["personal-shelf"])
            for i in 0...1 { verifyItem(books[i], names[i] + "，" + codes[i]) }
            try tap(app.buttons["collection-groups"])
            try tap(app.buttons["category-sort"])
            let down = app.buttons["down-orbit-d05"]
            let other = app.buttons["up-orbit-d14"]
            if !other.isHittable { app.swipeUp() }
            XCTAssertEqual(down.label, "下移" + names[0])
            XCTAssertEqual(other.label, "上移" + names[1])
            XCTAssertTrue(other.isEnabled)
            try tap(down)
            XCTAssertTrue(other.wait(for: \.isEnabled, toEqual: false, timeout: 12))
            XCTAssertTrue(other.exists && down.exists)
            _ = capture("swapped")
            try tap(app.buttons["collection-back"])
            for i in 0...1 { verifyItem(books[i], names[i] + "，" + codes[1-i]) }
            try closeInventory()
        }
        print("TWIN swapped 2-A01 2-B01")
    }

    func testPhoneTwins() throws { try twinProof {} }
    func testDuoTwins() throws {
        #if HAS_XCUI_HINGE
        let h = try XCTUnwrap(XCUIDevice.shared.hinge)
        let original = h.angle
        defer { h.angle = original }
        h.angle = 0
        try twinProof {
            let cover = app.frame.size
            h.angle = .pi
            Thread.sleep(forTimeInterval: 3)
            XCTAssertEqual(h.angle, .pi, accuracy: 0.05)
            XCTAssertNotEqual(cover, app.frame.size)
            print("TWIN expanded \(cover) -> \(app.frame.size)")
        }
        #else
        XCTFail("XCUIHinge required")
        #endif
    }

    private func checkLockedStore(_ stage: String) throws {
        let scope = app.staticTexts["scope-中国大陆"]
        let cn = app.descendants(matching: .any)["source-cn"]
        for _ in 0..<3 {
            if scope.exists && scope.isHittable { break }
            app.swipeDown()
        }
        XCTAssertTrue(scope.waitForExistence(timeout: 15))
        XCTAssertFalse(app.segmentedControls.buttons["国际"].exists)
        let picker = app.buttons["source-language"]
        XCTAssertTrue(picker.waitForExistence(timeout: 10))
        XCTAssertTrue(picker.label.contains("English") || (picker.value as? String)?.contains("English") == true,
                      picker.debugDescription)
        _ = capture(stage + "-scope")
        for _ in 0..<3 {
            if cn.exists && cn.isHittable { break }
            app.swipeUp()
        }
        XCTAssertTrue(cn.waitForExistence(timeout: 10))
        XCTAssertTrue(cn.isHittable)
        XCTAssertFalse(app.buttons["Python for Everybody"].exists)
        XCTAssertFalse(app.staticTexts["Frankenstein"].exists)
        _ = capture(stage + "-cn")
        print("D06 locked \(stage) \(app.frame.size)")
    }

    private func sourceProof(hinge: () throws -> Void) throws {
        continueAfterFailure = false
        app.launchArguments = ["-shelfAudit", "-hingeFeedback", "-fiveRackTest", "-regionProof",
                               "-collection.region", "国际"]
        app.launch()
        let gate = app.buttons["enter-library"]
        XCTAssertTrue(gate.waitForExistence(timeout: 60))
        try tap(gate)
        XCTAssertTrue(gate.waitForNonExistence(timeout: 100))
        let store = app.buttons["library-store"]
        XCTAssertTrue(store.waitForExistence(timeout: 45))
        try tap(store)
        XCTAssertTrue(app.staticTexts["scope-中国大陆"].waitForExistence(timeout: 15))
        try tap(app.buttons["source-language"])
        try tap(app.buttons["English"])
        try checkLockedStore("cover")
        try hinge()
        try tap(app.buttons["collection-back"])
        XCTAssertTrue(app.buttons["collection-back"].waitForNonExistence(timeout: 12))
        try tap(store)
        try checkLockedStore("reopen")
    }

    func testPhoneRegion() throws { try sourceProof {} }
    func testDuoRegion() throws {
        #if HAS_XCUI_HINGE
        let h = try XCTUnwrap(XCUIDevice.shared.hinge)
        let original = h.angle
        defer { h.angle = original }
        h.angle = 0
        try sourceProof {
            let cover = app.frame.size
            for angle in [CGFloat.pi, 0] {
                h.angle = angle
                Thread.sleep(forTimeInterval: 3)
                XCTAssertEqual(h.angle, angle, accuracy: 0.05)
                XCTAssertEqual(app.frame.size == cover, angle == 0)
                try checkLockedStore(angle == 0 ? "return" : "open")
            }
        }
        #else
        XCTFail("XCUIHinge required")
        #endif
    }

    private func retryProof(pose: (Int) throws -> Void) throws {
        continueAfterFailure = false
        app.launchArguments = ["-shelfAudit", "-hingeFeedback", "-passageUI", "-retryUI"]
        app.launch()
        let gate = app.buttons["enter-library"]
        XCTAssertTrue(gate.waitForExistence(timeout: 60))
        try tap(gate)
        XCTAssertTrue(gate.waitForNonExistence(timeout: 100))
        try tap(app.buttons["personal-shelf"])
        try tap(app.buttons["passage-search"])
        let field = app.textFields["passage-query"]
        let empty = app.staticTexts["passage-empty"]
        let failure = app.staticTexts["passage-warning"]
        let pending = app.descendants(matching: .any)["passage-pending"].firstMatch
        let hit = app.descendants(matching: .any)["passage-hit-40"].firstMatch
        try tap(field)
        field.typeText("NoSuchRiver\n")
        XCTAssertTrue(pending.waitForExistence(timeout: 15))
        Thread.sleep(forTimeInterval: 1)
        XCTAssertTrue(pending.exists && !empty.exists && !failure.exists && !hit.exists)
        _ = capture("retry-wait")
        try tap(app.buttons["probe-release"])
        XCTAssertTrue(empty.waitForExistence(timeout: 30))
        XCTAssertEqual(empty.label, "未找到匹配的原文")
        XCTAssertFalse(pending.exists || failure.exists || hit.exists)
        _ = capture("retry-empty")
        try tap(app.buttons["probe-park"])
        // Duo can host Back outside the navigation bar. Edit the same
        // query in place so the test also exercises request invalidation.
        try tap(field)
        field.typeText(String(repeating: XCUIKeyboardKey.delete.rawValue, count: "NoSuchRiver".count))
        field.typeText("OrbitLantern\n")
        XCTAssertEqual(field.value as? String, "OrbitLantern")
        for i in 0...2 {
            try pose(i)
            XCTAssertTrue(failure.waitForExistence(timeout: 25))
            XCTAssertTrue(failure.label.contains("1 册暂时无法索引"))
            XCTAssertFalse(pending.exists || empty.exists || hit.exists)
            XCTAssertFalse(app.staticTexts.containing(NSPredicate(format: "label CONTAINS %@", "glows at dusk")).firstMatch.exists)
            _ = capture("retry-error-\(i)")
        }
        try tap(app.buttons["probe-restore"])
        XCTAssertTrue(failure.exists && !hit.exists)
        let retry = app.buttons["passage-retry"]
        XCTAssertEqual(retry.label, "重新核对馆藏")
        try tap(retry)
        XCTAssertTrue(hit.waitForExistence(timeout: 30))
        XCTAssertTrue(hit.label.contains("远方的钟声") && hit.label.contains("41"))
        XCTAssertFalse(pending.exists || failure.exists || empty.exists)
        _ = capture("retry-restored")
        try tap(hit)
        let line = app.staticTexts["passage-original-40"]
        XCTAssertTrue(line.waitForExistence(timeout: 20))
        XCTAssertTrue(line.wait(for: \.isHittable, toEqual: true, timeout: 12))
        XCTAssertEqual(line.label, "河畔 🌙 OrbitLantern glows at dusk.")
        _ = capture("retry-context")
        print("F03 retry wait empty failure restore original")
    }

    func testPhoneRecovery() throws {
        try retryProof { i in
            if i == 1 { XCUIDevice.shared.press(.home); self.app.activate() }
        }
    }

    func testDuoRecovery() throws {
        #if HAS_XCUI_HINGE
        let hinge = try XCTUnwrap(XCUIDevice.shared.hinge)
        let start = hinge.angle
        defer { hinge.angle = start }
        hinge.angle = 0
        try retryProof { i in
            let angle: CGFloat = [0, .pi / 2, .pi][i]
            if i > 0 { hinge.angle = angle; Thread.sleep(forTimeInterval: 3) }
            XCTAssertEqual(hinge.angle, angle, accuracy: 0.05)
            XCTAssertEqual(min(self.app.frame.width, self.app.frame.height) > 550, i > 0)
        }
        #else
        XCTFail("Duo hinge required")
        #endif
    }

    private func passageProof(pose: (Int) throws -> Void) throws {
        continueAfterFailure = false
        app.launchArguments = ["-shelfAudit", "-hingeFeedback", "-passageUI"]
        app.launch()
        let gate = app.buttons["enter-library"]
        XCTAssertTrue(gate.waitForExistence(timeout: 60))
        try tap(gate)
        XCTAssertTrue(gate.waitForNonExistence(timeout: 100))
        try tap(app.buttons["personal-shelf"])
        try tap(app.buttons["passage-search"])
        let field = app.textFields["passage-query"]
        try tap(field)
        field.typeText("OrbitLantern\n")
        let hit = app.descendants(matching: .any)["passage-hit-40"].firstMatch
        XCTAssertTrue(hit.waitForExistence(timeout: 25))
        XCTAssertTrue(hit.label.contains("远方的钟声") && hit.label.contains("41"), hit.label)
        _ = capture("passage-results")
        try tap(hit)
        let line = app.staticTexts["passage-original-40"]
        for i in 0...2 {
            try pose(i)
            XCTAssertTrue(line.waitForExistence(timeout: 15))
            XCTAssertEqual(line.label, "河畔 🌙 OrbitLantern glows at dusk.")
            XCTAssertTrue(line.isHittable)
            _ = capture("passage-location-\(i)")
            print("F03 original", i, app.frame.size, line.frame)
        }
        try tap(app.buttons["passage-read"])
        let ink = app.staticTexts["owned-ink-40"]
        XCTAssertTrue(ink.waitForExistence(timeout: 30))
        XCTAssertEqual(ink.label, "河畔 🌙 OrbitLantern glows at dusk.")
        print("F03 first", ink.frame, ink.isHittable, app.frame)
        _ = capture("epub-first")
        let ready = ink.wait(for: \.isHittable, toEqual: true, timeout: 12)
        Thread.sleep(forTimeInterval: 0.6)
        print("F03 settled", ink.frame, ink.isHittable, app.frame)
        _ = capture("epub-reader")
        XCTAssertTrue(ready)
        XCTAssertTrue(ink.isHittable)
        XCTAssertTrue(app.frame.contains(ink.frame))
        XCTAssertEqual(ink.label, "河畔 🌙 OrbitLantern glows at dusk.")
    }

    func testPhonePassage() throws {
        try passageProof { i in
            if i == 1 { XCUIDevice.shared.press(.home); self.app.activate() }
        }
    }

    func testDuoPassage() throws {
        #if HAS_XCUI_HINGE
        let hinge = try XCTUnwrap(XCUIDevice.shared.hinge)
        let start = hinge.angle
        defer { hinge.angle = start }
        hinge.angle = 0
        try passageProof { i in
            let angle: CGFloat = [0, .pi / 2, .pi][i]
            if i > 0 { hinge.angle = angle; Thread.sleep(forTimeInterval: 3) }
            XCTAssertEqual(hinge.angle, angle, accuracy: 0.05)
            XCTAssertEqual(min(self.app.frame.width, self.app.frame.height) > 550, i > 0)
        }
        #else
        XCTFail("Duo hinge required")
        #endif
    }

    private func transfer(expand: () throws -> Void) throws {
        continueAfterFailure = false
        app.launchArguments = ["-shelfAudit", "-hingeFeedback", "-shelfCycleTest", "-sourceChanges", "-downloadProof"]
        app.launch()
        let gate = app.buttons["enter-library"]
        XCTAssertTrue(gate.waitForExistence(timeout: 60))
        try tap(gate)
        XCTAssertTrue(gate.waitForNonExistence(timeout: 100))
        try tap(app.buttons["library-store"])
        try tap(app.buttons["source-language"])
        try tap(app.buttons["English"])
        func show(_ item: XCUIElement, up: Bool = false) {
            for _ in 0..<5 {
                if item.exists && item.isHittable { return }
                if up { app.swipeDown() } else { app.swipeUp() }
            }
            XCTAssertTrue(item.exists && item.isHittable)
        }
        let link = app.buttons["direct-远方的钟声"]
        show(app.staticTexts["scope-美国"], up: true)
        show(app.staticTexts["source-rights"])
        for stage in ["http", "added", "duplicate"] {
            show(link)
            try tap(link)
            let header = app.buttons["signal-0"]
            show(header, up: true)
            XCTAssertTrue(app.staticTexts["transfer-" + stage].waitForExistence(timeout: 25))
            _ = capture("transfer-" + stage)
            print("D07 UI", stage, app.frame.size)
            if stage == "http" { try expand() }
        }
        try tap(app.buttons["signal-0"])
        XCTAssertTrue(app.staticTexts["scope-中国大陆"].waitForExistence(timeout: 12))
        show(app.descendants(matching: .any)["source-cn"])
        XCTAssertFalse(link.exists)
        _ = capture("transfer-restricted")
        print("D07 UI restricted")
    }

    func testPhoneTransfer() throws { try transfer {} }
    func testDuoTransfer() throws {
        #if HAS_XCUI_HINGE
        let h = try XCTUnwrap(XCUIDevice.shared.hinge)
        let original = h.angle
        defer { h.angle = original }
        h.angle = 0
        try transfer {
            XCTAssertLessThan(min(self.app.frame.width, self.app.frame.height), 550)
            h.angle = .pi / 2
            Thread.sleep(forTimeInterval: 3)
            XCTAssertEqual(h.angle, .pi / 2, accuracy: 0.05)
            XCTAssertGreaterThan(min(self.app.frame.width, self.app.frame.height), 550)
        }
        #else
        XCTFail("Hinge required")
        #endif
    }

    private func sourceChanges(account: Bool = false, pose: (Int) throws -> Void) throws {
        continueAfterFailure = false
        app.launchArguments = ["-shelfAudit", "-hingeFeedback", "-shelfCycleTest", "-sourceChanges"]
        if account { app.launchArguments += ["-accountProof", "-collection.region", "国际"] }
        app.launch()
        let gate = app.buttons["enter-library"]
        XCTAssertTrue(gate.waitForExistence(timeout: 60))
        try tap(gate)
        XCTAssertTrue(gate.waitForNonExistence(timeout: 100))
        try tap(app.buttons["library-store"])
        let picker = app.buttons["source-language"]
        try tap(picker)
        try tap(app.buttons["English"])
        let all = app.descendants(matching: .any)
        func reveal(_ item: XCUIElement, top: Bool = false) {
            for _ in 0..<5 {
                if item.exists && item.isHittable { return }
                if top { app.swipeDown() } else { app.swipeUp() }
            }
            XCTAssertTrue(item.exists && item.isHittable, item.debugDescription)
        }
        for i in 0...4 {
            let event = app.buttons["signal-\(i)"]
            reveal(event, top: true)
            if i > 0 { try pose(i) }
            let region = account ? ["美国","本地典藏","中国大陆","本地典藏","美国"][i] : ["美国","中国大陆","本地典藏","本地典藏","本地典藏"][i]
            XCTAssertTrue(app.staticTexts["scope-" + region].waitForExistence(timeout: 12))
            XCTAssertFalse(app.segmentedControls.buttons["国际"].exists)
            XCTAssertTrue(picker.label.contains("English") || (picker.value as? String)?.contains("English") == true)
            if account && (i == 1 || i == 3) {
                XCTAssertTrue(app.staticTexts["正在核对可用书源…"].exists)
            }
            if !account && i >= 2 {
                XCTAssertTrue(app.staticTexts[i == 3 ? "source-offline" : "source-unconfirmed"].exists)
                XCTAssertEqual(app.staticTexts["source-offline"].exists, i == 3)
            }
            _ = capture("policy-\(i)")
            reveal(app.staticTexts["source-rights"])
            let cn = all["source-cn"]
            let direct = all["direct-Python for Everybody"]
            let detail = all["us-detail-11"]
            if region == "美国" {
                reveal(direct)
                reveal(detail)
                XCTAssertFalse(cn.exists)
            } else {
                if region == "中国大陆" { reveal(cn) }
                else {
                    reveal(app.buttons["classic-陋室铭"])
                    XCTAssertFalse(cn.exists)
                }
                XCTAssertFalse(direct.exists || detail.exists)
            }
            _ = capture("entries-\(i)")
            print("D06 dynamic \(i) \(region) \(app.frame.size)")
            if i < 4 {
                reveal(event, top: true)
                try tap(event)
            }
        }
        if account {
            let back = app.buttons["collection-back"]
            print("D06 back before", back.frame, back.isHittable, app.frame)
            reveal(app.buttons["signal-4"], top: true)
            _ = capture("account-return")
            print("D06 back after", back.frame, back.isHittable, app.frame)
            if !back.isHittable { print(app.debugDescription) }
        }
        try tap(app.buttons["collection-back"])
        if account {
            let gone = app.buttons["collection-back"].waitForNonExistence(timeout: 12)
            _ = capture("after-store-back")
            print("D06 dismissed", gone, "signal", app.buttons["signal-4"].exists,
                  "personal", app.buttons["personal-shelf"].isHittable)
            if !gone { print(app.debugDescription) }
            XCTAssertTrue(gone)
            XCTAssertFalse(app.buttons["signal-4"].exists)
            XCTAssertFalse(app.buttons["source-language"].exists)
        }
        try tap(app.buttons["personal-shelf"])
        verifyItem("文学1", "文学，1-A02")
        verifyItem("文学2", "文学，1-A03")
        print("D06 inventory intact")
    }

    func testPhoneChanges() throws { try sourceChanges { _ in } }
    func testPhoneAccount() throws { try sourceChanges(account: true) { _ in } }
    func testDuoAccount() throws { try duoChanges(account: true) }
    func testDuoChanges() throws { try duoChanges(account: false) }
    private func duoChanges(account: Bool) throws {
        #if HAS_XCUI_HINGE
        let h = try XCTUnwrap(XCUIDevice.shared.hinge)
        let original = h.angle
        defer { h.angle = original }
        h.angle = 0
        try sourceChanges(account: account) { i in
            if i == 3 { return }
            let angle: CGFloat = i == 1 ? .pi / 2 : (i == 2 ? .pi : 0)
            h.angle = angle
            Thread.sleep(forTimeInterval: 3)
            XCTAssertEqual(h.angle, angle, accuracy: 0.05)
            XCTAssertEqual(min(app.frame.width, app.frame.height) > 550, i != 4)
        }
        #else
        XCTFail("XCUIHinge required")
        #endif
    }
}
