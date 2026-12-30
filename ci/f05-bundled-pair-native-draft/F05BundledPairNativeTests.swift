import XCTest
import CryptoKit
import Darwin
#if HAS_XCUI_HINGE
import XCUIAutomation
#endif

// Test-only donor. No App launch arguments, no seeded records, no test-only
// navigation, no substitute screen or forced pose. Requires qualified fresh lease.
@MainActor
final class F05BundledPairNativeTests: XCTestCase {
    func testClosedDuoRealLighthousePairAndReturns() throws {
        continueAfterFailure = false
        #if targetEnvironment(simulator) && HAS_XCUI_HINGE
        // Host-independent request identity. No wildcard container discovery or
        // empty ACK is acceptable. The exact owned producer/receiver must be
        // reviewed and supplied before launch; this code is never a host proof.
        let token = try XCTUnwrap(ProcessInfo.processInfo.environment["DUO_F05_CASE_TOKEN"])
        guard token.utf8.count == 32 && token.utf8.allSatisfy({ (48...57).contains($0) || (97...102).contains($0) }) else {
            throw NSError(domain: "F05Native", code: 2, userInfo: nil)
        }
        let docs = try XCTUnwrap(FileManager.default.urls(for: .documentDirectory, in: .userDomainMask).first)
        let folder = docs.appendingPathComponent("f05-owned-" + token, isDirectory: true)
        try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: false)
        func signal(_ phase: String) throws {
            let request = folder.appendingPathComponent("f05-lighthouse-pairs." + phase)
            let ack = request.appendingPathExtension("ack")
            let payload = Data(("F05_BUNDLED_PAIR_V1 " + token + " " + phase + "\n").utf8)
            guard !FileManager.default.fileExists(atPath: request.path),
                  !FileManager.default.fileExists(atPath: ack.path) else {
                throw NSError(domain: "F05Native", code: 3, userInfo: nil)
            }
            try payload.write(to: request, options: .atomic)
            let deadline = ProcessInfo.processInfo.systemUptime + 55
            while !FileManager.default.fileExists(atPath: ack.path) {
                guard ProcessInfo.processInfo.systemUptime < deadline else {
                    throw NSError(domain: "F05Native", code: 4, userInfo: nil)
                }
                RunLoop.current.run(until: Date().addingTimeInterval(0.1))
            }
            let expected = Data(("ACK F05_BUNDLED_PAIR_V1 " + token + " " + phase + "\n").utf8)
            let fd = ack.path.withCString { Darwin.open($0, O_RDONLY | O_NOFOLLOW | O_NONBLOCK | O_CLOEXEC) }
            guard fd >= 0 else { throw NSError(domain: "F05Native", code: 5, userInfo: nil) }
            defer { _ = Darwin.close(fd) }
            var prior = stat()
            guard Darwin.fstat(fd, &prior) == 0,
                  prior.st_mode & mode_t(S_IFMT) == mode_t(S_IFREG),
                  prior.st_mode & 0o077 == 0, prior.st_uid == getuid(),
                  prior.st_nlink == 1, prior.st_size == off_t(expected.count) else {
                throw NSError(domain: "F05Native", code: 5, userInfo: nil)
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
                throw NSError(domain: "F05Native", code: 5, userInfo: nil)
            }
        }

        let app = XCUIApplication()
        app.launchArguments = []
        app.launch()
        let mistTitle = "雾港来信", nightTitle = "夜行手记"
        let mist = "雾从港口漫进来的时候，灯塔的光一圈一圈扫过水面。"
        let night = "灯塔背后的山坡挡住了镇上的灯。"
        let night3 = "远处的灯塔每隔几秒扫过海面。"
        let mistBody = mist + "林晚舟站在栈桥尽头，手里捏着一封迟到了三年的信。"
        let nightBody = night + "起初我只能看见三颗星，后来，微弱的星光一点点浮出来。"
        let night3Body = "贴近地平线的星光要穿过更长的一段大气，消光通常更明显。"
        let mistKey = "reader.sample.mist", nightKey = "reader.sample.night"
        func closed() throws {
            let hinge = try XCTUnwrap(XCUIDevice.shared.hinge)
            guard hinge.angle.isFinite && abs(hinge.angle) <= 0.05 else {
                throw NSError(domain: "F05Native", code: 1, userInfo: nil)
            }
            XCTAssertEqual(app.state, .runningForeground)
            XCTAssertEqual(app.frame.width, 466, accuracy: 1)
            XCTAssertEqual(app.frame.height, 678, accuracy: 1)
        }
        func unique(_ query: XCUIElementQuery, _ name: String, timeout: TimeInterval = 35) -> XCUIElement {
            XCTAssertTrue(query.firstMatch.waitForExistence(timeout: timeout), name)
            XCTAssertEqual(query.count, 1, name)
            return query.element(boundBy: 0)
        }
        func text(_ literal: String) -> XCUIElement {
            unique(app.staticTexts.matching(NSPredicate(format: "label == %@", literal)), "exact text")
        }
        func visible(_ item: XCUIElement) {
            XCTAssertFalse(item.frame.isEmpty || item.frame.isInfinite)
            XCTAssertTrue(app.frame.contains(item.frame))
        }
        func button(_ id: String, scroll: Bool = false, up: Bool = true) -> XCUIElement {
            let q = app.buttons.matching(identifier: id)
            let b = unique(q, id)
            if scroll {
                for _ in 0..<4 where !b.isHittable {
                    if up { app.swipeUp() } else { app.swipeDown() }
                }
            }
            XCTAssertTrue(b.wait(for: \.isHittable, toEqual: true, timeout: 20), id)
            XCTAssertTrue(b.isEnabled, id)
            XCTAssertEqual(q.count, 1, id)
            visible(b)
            return b
        }
        func tap(_ id: String, scroll: Bool = false, up: Bool = true) { button(id, scroll: scroll, up: up).tap() }
        func assertPage(_ title: String, author: String, page: Int, heading: String, body: String) throws {
            try closed()
            let reader = unique(app.buttons.matching(identifier: "controls"), "reader")
            let ready = XCTNSPredicateExpectation(predicate: NSPredicate(format: "value == %@", "第 \(page) 页"), object: reader)
            XCTAssertEqual(XCTWaiter.wait(for: [ready], timeout: 30), .completed)
            let pageLabel = unique(app.staticTexts.matching(identifier: "page-\(page)"), "page")
            XCTAssertFalse(pageLabel.frame.isEmpty)
            visible(text("《\(title)》·\(author)"))
            visible(text(heading))
            let ink = unique(app.staticTexts.matching(identifier: "ink-\(page-1)-0"), "first original paragraph")
            XCTAssertTrue(ink.wait(for: \.label, toEqual: body, timeout: 15))
            visible(ink)
            XCTAssertFalse(app.buttons["atlas-close"].exists)
        }
        func gallery(_ i: Int, title: String) {
            let hall = button("zone-\(i)")
            hall.tap()
            let reached = XCTNSPredicateExpectation(predicate: NSPredicate(format: "value == '已到馆'"), object: hall)
            XCTAssertEqual(XCTWaiter.wait(for: [reached], timeout: 30), .completed)
            let volume = button("volume-\(i)")
            XCTAssertEqual(volume.label, title)
            volume.tap()
        }
        func shelf() {
            if !app.buttons["返回书架"].exists { tap("controls") }
            tap("返回书架")
            XCTAssertTrue(app.buttons["controls"].waitForNonExistence(timeout: 35))
            _ = button("library-atlas")
        }
        func turn() {
            let start = app.coordinate(withNormalizedOffset: CGVector(dx: 0.76, dy: 0.48))
            let end = app.coordinate(withNormalizedOffset: CGVector(dx: 0.12, dy: 0.48))
            start.press(forDuration: 0.15, thenDragTo: end, withVelocity: .slow, thenHoldForDuration: 0.2)
        }
        let entry = button("enter-library")
        try closed()
        entry.tap()
        XCTAssertTrue(entry.waitForNonExistence(timeout: 95))
        gallery(0, title: mistTitle)
        try assertPage(mistTitle, author: "林晚舟", page: 1, heading: "迟到的信", body: mistBody)
        shelf()
        gallery(2, title: nightTitle)
        try assertPage(nightTitle, author: "苏蔓青", page: 1, heading: "熄灯之后", body: nightBody)
        turn()
        try assertPage(nightTitle, author: "苏蔓青", page: 2, heading: "暗适应", body: "暗适应让眼睛逐渐能分辨更微弱的光。刚看过明亮的屏幕，再抬头，原本清晰的银河会淡下去。")
        turn()
        try assertPage(nightTitle, author: "苏蔓青", page: 3, heading: "海的边缘", body: night3Body)
        shelf()

        func pairID(_ key: String, _ page: Int) -> String {
            let digest = SHA256.hash(data: Data(("atlas-pair-edition-v1\0" + key.precomposedStringWithCanonicalMapping).utf8))
                .map { String(format: "%02x", $0) }.joined()
            return "atlas-pair-open-v1-\(digest)-p\(page)"
        }
        let m1=pairID(mistKey,1), n1=pairID(nightKey,1), n3=pairID(nightKey,3)
        func label(_ title: String, _ page: Int) -> String { "《\(title)》 · 第 \(page) 页" }
        func focus() -> [String] {
            let term = unique(app.staticTexts.matching(identifier: "selected-topic"), "selected topic")
            let quote = unique(app.staticTexts.matching(identifier: "atlas-topic-quote"), "selected quote")
            let row = unique(app.staticTexts.matching(NSPredicate(format: "label BEGINSWITH %@ AND label CONTAINS %@", "《", " · 第 ")), "one source row")
            return [term.label, quote.label, row.label]
        }
        func enterLighthouse() {
            tap("topic-index")
            tap("tree-entry-灯塔", scroll: true)
            XCTAssertEqual(focus()[0], "灯塔")
            for _ in 0..<3 {
                let f=focus()
                if f[2]==label(mistTitle,1) { break }
                tap("atlas-next", scroll: true)
            }
            XCTAssertEqual(focus(), ["灯塔",mist,label(mistTitle,1)])
        }
        func pairPartner() -> String {
            let open = app.buttons.matching(NSPredicate(format: "identifier BEGINSWITH %@", "atlas-pair-open-v1-"))
            XCTAssertTrue(open.firstMatch.waitForExistence(timeout: 30))
            let ids=Set(open.allElementsBoundByIndex.map(\.identifier))
            XCTAssertEqual(open.count, 2); XCTAssertEqual(ids.count, 2)
            XCTAssertTrue(ids.contains(m1))
            let other = ids.contains(n1) ? n1 : n3
            XCTAssertEqual(ids, Set([m1,other]))
            _ = text(label(mistTitle,1)); _ = text(mist)
            _ = text(label(nightTitle,other==n1 ? 1 : 3)); _ = text(other==n1 ? night : night3)
            XCTAssertEqual(unique(app.buttons.matching(identifier: m1), "Mist action").label, "回到原文，《雾港来信》，第 1 页")
            XCTAssertEqual(unique(app.buttons.matching(identifier: other), "Night action").label,
                           "回到原文，《夜行手记》，第 \(other==n1 ? 1 : 3) 页")
            return other
        }
        func openPair() -> String {
            tap("pair-sources", scroll: true)
            return pairPartner()
        }
        func selectNightOne() {
            let current=openPair()
            if current != n1 { tap("change-source", scroll: true, up: false) }
            XCTAssertEqual(pairPartner(),n1)
        }
        func hitPair(_ id: String, title: String, quote: String, up: Bool) {
            let action=button(id, scroll: true, up: up)
            XCTAssertEqual(action.label, "回到原文，《\(title)》，第 1 页")
            visible(text(label(title,1)))
            visible(text(quote))
            action.tap()
        }
        try closed()
        try signal("start")
        try closed()
        tap("library-atlas")
        let global=focus()
        XCTAssertFalse(app.buttons["atlas-focus-back"].exists)
        enterLighthouse()
        let first=openPair()
        tap("change-source", scroll: true, up: false)
        let second=pairPartner()
        XCTAssertEqual(Set([first,second]), Set([n1,n3]))
        tap("change-source", scroll: true, up: false)
        XCTAssertEqual(pairPartner(),first)
        tap("end-pair", scroll: true, up: false)
        XCTAssertEqual(focus(),["灯塔",mist,label(mistTitle,1)])
        tap("atlas-focus-back", scroll: true, up: false)
        XCTAssertEqual(focus(),global)
        XCTAssertFalse(app.buttons["atlas-focus-back"].exists)
        enterLighthouse()
        selectNightOne()
        hitPair(n1,title: nightTitle,quote: night,up: true)
        try assertPage(nightTitle,author: "苏蔓青",page: 1,heading: "熄灯之后",body: nightBody)
        shelf()
        tap("library-atlas")
        enterLighthouse()
        selectNightOne()
        hitPair(m1,title: mistTitle,quote: mist,up: false)
        try assertPage(mistTitle,author: "林晚舟",page: 1,heading: "迟到的信",body: mistBody)
        try closed()
        try signal("end")
        #else
        XCTFail("Requires actual closed Duo simulator HAS_XCUI_HINGE")
        #endif
    }
}
