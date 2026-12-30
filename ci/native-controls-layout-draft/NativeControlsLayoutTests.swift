import XCTest
import Darwin
#if HAS_XCUI_HINGE
import XCUIAutomation
#endif

// Dormant real normal-entry controls comparison. One selected test per owned
// simulator. No App fixture/seed/pose injection. Full scene proof external HOLD.
@MainActor
final class NativeControlsLayoutTests: XCTestCase {
    func testClosedDuoNormalShelfAndInk() throws {
        #if targetEnvironment(simulator) && HAS_XCUI_HINGE
        try run(duo: true, clip: "controls-duo-closed")
        #else
        XCTFail("Requires real closed Duo simulator hinge")
        #endif
    }
    func testOrdinaryPhoneNormalShelfAndInk() throws {
        try run(duo: false, clip: "controls-phone")
    }

    private func run(duo: Bool, clip: String) throws {
        continueAfterFailure = false
        // Host-independent request identity. No wildcard container discovery or
        // empty ACK is acceptable. The exact owned producer/receiver must be
        // reviewed and supplied before launch; this code is never a host proof.
        let token = try XCTUnwrap(ProcessInfo.processInfo.environment["DUO_CONTROLS_CASE_TOKEN"])
        guard token.utf8.count == 32 && token.utf8.allSatisfy({ (48...57).contains($0) || (97...102).contains($0) }) else {
            throw NSError(domain: "ControlsNative", code: 2, userInfo: nil)
        }
        let docs = try XCTUnwrap(FileManager.default.urls(for: .documentDirectory, in: .userDomainMask).first)
        let folder = docs.appendingPathComponent("controls-owned-" + token, isDirectory: true)
        try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: false)
        func signal(_ phase: String) throws {
            let request = folder.appendingPathComponent(clip + "." + phase)
            let ack = request.appendingPathExtension("ack")
            let payload = Data(("CONTROLS_NATIVE_V1 " + token + " " + clip + " " + phase + "\n").utf8)
            guard !FileManager.default.fileExists(atPath: request.path),
                  !FileManager.default.fileExists(atPath: ack.path) else {
                throw NSError(domain: "ControlsNative", code: 3, userInfo: nil)
            }
            try payload.write(to: request, options: .atomic)
            let deadline = ProcessInfo.processInfo.systemUptime + 55
            while !FileManager.default.fileExists(atPath: ack.path) {
                guard ProcessInfo.processInfo.systemUptime < deadline else {
                    throw NSError(domain: "ControlsNative", code: 4, userInfo: nil)
                }
                RunLoop.current.run(until: Date().addingTimeInterval(0.1))
            }
            let expected = Data(("ACK CONTROLS_NATIVE_V1 " + token + " " + clip + " " + phase + "\n").utf8)
            let fd = ack.path.withCString { Darwin.open($0, O_RDONLY | O_NOFOLLOW | O_NONBLOCK | O_CLOEXEC) }
            guard fd >= 0 else { throw NSError(domain: "ControlsNative", code: 5, userInfo: nil) }
            defer { _ = Darwin.close(fd) }
            var prior = stat()
            guard Darwin.fstat(fd, &prior) == 0,
                  prior.st_mode & mode_t(S_IFMT) == mode_t(S_IFREG),
                  prior.st_mode & 0o077 == 0, prior.st_uid == getuid(),
                  prior.st_nlink == 1, prior.st_size == off_t(expected.count) else {
                throw NSError(domain: "ControlsNative", code: 5, userInfo: nil)
            }
            var bytes = [UInt8](repeating: 0, count: expected.count + 1)
            let n = bytes.withUnsafeMutableBytes { Darwin.read(fd, $0.baseAddress, $0.count) }
            var after = stat()
            guard n == expected.count, Data(bytes.prefix(expected.count)) == expected,
                  Darwin.fstat(fd, &after) == 0, after.st_dev == prior.st_dev,
                  after.st_ino == prior.st_ino, after.st_size == prior.st_size,
                  after.st_uid == prior.st_uid, after.st_mode == prior.st_mode,
                  after.st_nlink == prior.st_nlink,
                  ProcessInfo.processInfo.systemUptime < deadline else {
                throw NSError(domain: "ControlsNative", code: 5, userInfo: nil)
            }
        }


        let app = XCUIApplication()
        // Read-only existing BookViewport feedback; normal splash/entry remains
        // intact. No -reader/-nosplash/-folioLab or geometry/hinge bypass.
        app.launchArguments = ["-hingeFeedback"]
        let device = XCUIDevice.shared
        if !duo { device.orientation = .portrait }
        app.launch()
        func actualDevice() throws {
            XCTAssertEqual(app.state, .runningForeground)
            if duo {
                #if targetEnvironment(simulator) && HAS_XCUI_HINGE
                let h = try XCTUnwrap(XCUIDevice.shared.hinge)
                let angle = h.angle
                guard angle.isFinite && abs(angle) <= 0.05 else {
                    throw NSError(domain: "ControlsNative", code: 6, userInfo: nil)
                }
                XCTAssertEqual(app.frame.width, 466, accuracy: 1)
                XCTAssertEqual(app.frame.height, 678, accuracy: 1)
                #else
                throw NSError(domain: "ControlsNative", code: 6, userInfo: nil)
                #endif
            }
        }
        func one(_ q: XCUIElementQuery, _ id: String) -> XCUIElement {
            XCTAssertTrue(q.firstMatch.waitForExistence(timeout: 35), id)
            XCTAssertEqual(q.count, 1, id)
            return q.element(boundBy: 0)
        }
        func control(_ id: String) -> XCUIElement {
            let q = app.buttons.matching(identifier: id)
            let b = one(q,id)
            XCTAssertTrue(b.wait(for: \.isHittable, toEqual: true, timeout: 20), id)
            XCTAssertTrue(b.isEnabled,id)
            XCTAssertEqual(q.count,1,id)
            let rect=b.frame
            XCTAssertTrue(!rect.isEmpty && !rect.isInfinite && app.frame.contains(rect),id)
            XCTAssertGreaterThanOrEqual(rect.width,44,id)
            XCTAssertGreaterThanOrEqual(rect.height,44,id)
            return b
        }
        func tap(_ id: String) { control(id).tap() }
        func disjoint(_ frames: [CGRect]) {
            for (i,a) in frames.enumerated() {
                for b in frames.prefix(i) { XCTAssertFalse(a.intersects(b)) }
            }
        }
        func text(_ exact: String) -> XCUIElement {
            one(app.staticTexts.matching(NSPredicate(format: "label == %@", exact)), "original text")
        }
        func noInkCover(_ frames: [CGRect], ink: [CGRect]) {
            for r in frames { for body in ink { XCTAssertFalse(r.intersects(body)) } }
        }

        let enter=one(app.buttons.matching(identifier: "enter-library"),"entry")
        XCTAssertTrue(enter.wait(for: \.isHittable, toEqual: true, timeout: 20))
        try actualDevice()
        enter.tap()
        XCTAssertTrue(enter.waitForNonExistence(timeout: 95))
        _ = control("library-focus")
        try signal("start")
        try actualDevice()
        let rails=["library-categories","library-store","library-search","library-settings","library-atlas","archive-rotation","library-focus"]
        let zones=["zone-0","zone-1","zone-2","zone-3"]
        func galleryRail() {
            let field=one(app.textFields.matching(identifier: "book-query"),"book query").frame
            let card=one(app.buttons.matching(identifier: "volume-0"),"Mist shelf card").frame
            XCTAssertTrue(app.frame.contains(field) && app.frame.contains(card))
            if duo {
                let frames=rails.map { control($0).frame }
                disjoint(frames)
                for r in frames {
                    XCTAssertGreaterThan(r.midX,app.frame.midX,"closed Duo gallery trailing geometry")
                    XCTAssertFalse(r.intersects(field)||r.intersects(card))
                }
            } else {
                XCTAssertFalse(app.buttons["library-categories"].exists)
                let frames=zones.map{control($0).frame}
                let first=frames[0]
                for r in frames {
                    XCTAssertEqual(r.midY, first.midY, accuracy: 3)
                    XCTAssertFalse(r.intersects(field)||r.intersects(card))
                }
            }
        }
        galleryRail()
        tap("library-focus")
        XCTAssertTrue(app.textFields["book-query"].waitForNonExistence(timeout: 15))
        let restore=control("library-restore")
        if duo { XCTAssertGreaterThan(restore.frame.midX,app.frame.midX) }
        restore.tap()
        XCTAssertTrue(app.textFields["book-query"].waitForExistence(timeout: 15))
        XCTAssertTrue(app.buttons["library-restore"].waitForNonExistence(timeout: 15))
        galleryRail()
        if duo && !app.buttons["zone-0"].exists { tap("library-categories") }
        for id in zones { _ = control(id) }
        func chooseZone(_ id: String, volume: String, title: String) {
            let zone=control(id)
            zone.tap()
            let reached=XCTNSPredicateExpectation(predicate: NSPredicate(format: "value == '已到馆'"),object:zone)
            XCTAssertEqual(XCTWaiter.wait(for:[reached],timeout:30),.completed)
            XCTAssertEqual(one(app.buttons.matching(identifier:volume),"shelf volume").label,title)
            XCTAssertEqual(app.buttons.matching(NSPredicate(format:"identifier BEGINSWITH %@", "volume-")).count,1)
        }
        chooseZone("zone-1",volume:"volume-1",title:"长河落日")
        if duo && !app.buttons["zone-0"].exists { tap("library-categories") }
        chooseZone("zone-0",volume:"volume-0",title:"雾港来信")
        let atlas=control("library-atlas")
        atlas.tap()
        _ = control("atlas-close")
        let tabs=["atlas-星图","atlas-要点","atlas-我的笔记"]
        let tabFrames=tabs.map { control($0).frame }
        disjoint(tabFrames)
        if duo { for r in tabFrames { XCTAssertGreaterThan(r.midX,app.frame.midX) } }
        for id in ["atlas-要点","atlas-我的笔记","atlas-星图"] { tap(id) }
        tap("atlas-close")
        XCTAssertTrue(app.buttons["atlas-close"].waitForNonExistence(timeout: 20))
        let book=one(app.buttons.matching(identifier:"volume-0"),"Mist")
        XCTAssertEqual(book.label,"雾港来信")
        XCTAssertTrue(book.wait(for: \.isHittable,toEqual:true,timeout:20)); book.tap()

        // Existing ReaderScreen deliberately uses horizontal paper tools.
        // Check native current geometry and optical non-obstruction; this is
        // NOT proof that all reading actions have migrated into an OS docker.
        let toolIDs=["返回书架","listen-now","page-note","目录","reading-appearance","星图","controls"]
        let lines=[
            "雾从港口漫进来的时候，灯塔的光一圈一圈扫过水面。林晚舟站在栈桥尽头，手里捏着一封迟到了三年的信。",
            "信封上是她自己的字。收信的地址却是一座早已停用的灯塔。"
        ]
        func original() -> [CGRect] {
            let title=text("《雾港来信》·林晚舟")
            let heading=text("迟到的信")
            var frames=[title.frame,heading.frame]
            for i in lines.indices {
                let row=one(app.staticTexts.matching(identifier:"ink-0-\(i)"),"first page ink")
                XCTAssertTrue(row.wait(for: \.label,toEqual:lines[i],timeout:15))
                frames.append(row.frame)
            }
            for r in frames { XCTAssertTrue(!r.isEmpty && !r.isInfinite && app.frame.contains(r)) }
            XCTAssertTrue(app.staticTexts["page-1"].exists)
            XCTAssertFalse(app.staticTexts["page-2"].exists)
            return frames
        }
        func feedback(_ b: XCUIElement) throws {
            let raw=try XCTUnwrap(b.value as? String)
            let parts = raw.split(separator:" ").map(String.init)
            for exact in ["mode=book","anchor=1","pages=1","axis=none","tools=horizontal"] {
                XCTAssertTrue(parts.contains(exact),exact)
            }
            if duo {
                for exact in ["source=api","status=closed","bar=trailing"] { XCTAssertTrue(parts.contains(exact),exact) }
            } else {
                XCTAssertTrue(parts.contains("bar=none"))
            }
        }
        func hidden() throws {
            try actualDevice()
            let ink=original()
            let dot=control("controls")
            XCTAssertEqual(dot.label,"展开阅读工具")
            try feedback(dot)
            for id in toolIDs where id != "controls" { XCTAssertFalse(app.buttons[id].exists,id) }
            noInkCover([dot.frame],ink:ink)
        }
        func exposed() throws {
            try actualDevice()
            let ink=original()
            let frames=toolIDs.map{control($0).frame}
            disjoint(frames)
            let dot=control("controls")
            XCTAssertEqual(dot.label,"收起控件")
            try feedback(dot)
            let panel=frames.dropFirst().reduce(frames[0]){$0.union($1)}.insetBy(dx:-7,dy:-7)
            noInkCover([panel],ink:ink)
        }
        try hidden()
        tap("controls")
        try exposed()
        if !duo {
            device.orientation = .landscapeLeft
            let horizontalDeadline=ProcessInfo.processInfo.systemUptime+20
            while app.frame.width <= app.frame.height && ProcessInfo.processInfo.systemUptime < horizontalDeadline {
                RunLoop.current.run(until:Date().addingTimeInterval(0.1))
            }
            XCTAssertGreaterThan(app.frame.width,app.frame.height)
            try exposed()
            device.orientation = .portrait
            let verticalDeadline=ProcessInfo.processInfo.systemUptime+20
            while app.frame.height <= app.frame.width && ProcessInfo.processInfo.systemUptime < verticalDeadline {
                RunLoop.current.run(until:Date().addingTimeInterval(0.1))
            }
            XCTAssertGreaterThan(app.frame.height,app.frame.width)
            try exposed()
        }
        tap("controls")
        try hidden()
        // Actual one App scene and full display coverage are independently
        // required, never fabricated from XCUI windows.count or compactPane.
        try actualDevice()
        try signal("end")
    }
}
