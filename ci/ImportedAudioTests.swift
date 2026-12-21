import XCTest

@MainActor
final class ImportedAudioTests: XCTestCase {
    func testEPUB() { runFormat("epub") }
    func testTXT() { runFormat("txt") }

    func testEPUBReturn() { runFormat("epub", navigation: true) }

    private func runFormat(_ ext: String, navigation: Bool = false) {
        continueAfterFailure = false
        let lines = __LINES__
        let app = XCUIApplication()
        app.launchArguments = ["-storeProbe", ext == "txt" ? "-audioTXT" : "-audioEPUB"]
        app.launch()

        func tap(_ id: String) {
            let target = app.buttons[id].firstMatch
            XCTAssertTrue(target.waitForExistence(timeout: 25), id)
            XCTAssertTrue(target.wait(for: \.isHittable, toEqual: true, timeout: 15), id)
            target.tap()
        }
        func page(_ number: Int) {
            let ink = app.staticTexts["owned-ink-\(number - 1)"].firstMatch
            XCTAssertTrue(ink.waitForExistence(timeout: 60))
            XCTAssertTrue(ink.frame.intersects(app.frame))
            XCTAssertEqual(ink.label, lines[number - 1])
            XCTAssertTrue(app.buttons["owned-tools"].waitForExistence(timeout: 15))
            for control in ["owned-close", "listen-now", "lamp-close", "lamp-settings", "lamp-play"] {
                XCTAssertFalse(app.buttons[control].exists, control)
            }
            print("A04", ext, "reader", number, "frame", ink.frame, "tools hidden")
        }
        let position = app.staticTexts["lamp-position"].firstMatch
        let play = app.buttons["lamp-play"].firstMatch
        func lamp(_ number: Int, heard: Bool) {
            let prefix = "第 \(number) 页，第 1 句"
            let matches = XCTNSPredicateExpectation(predicate: NSPredicate(format: "value BEGINSWITH %@", prefix), object: position)
            XCTAssertEqual(XCTWaiter.wait(for: [matches], timeout: 20), .completed)
            let line = app.staticTexts["lamp-line"].firstMatch
            XCTAssertTrue(line.waitForExistence(timeout: 10))
            XCTAssertEqual(line.label, lines[number - 1])
            let chapter = number < 4 ? lines[0] : lines[3]
            let heading = app.staticTexts.matching(NSPredicate(format: "label CONTAINS %@", chapter)).firstMatch
            XCTAssertTrue(heading.waitForExistence(timeout: 12), chapter)
            if heard && !navigation {
                func follow() -> Bool {
                    let callback = XCTNSPredicateExpectation(predicate: NSPredicate(format: "value CONTAINS %@", "已跟读"), object: position)
                    let result = XCTWaiter.wait(for: [callback], timeout: 44)
                    print("A04", ext, number, "range wait", result.rawValue, "state", play.label, "notice", position.label)
                    return result == .completed
                }
                var spoken = follow()
                if !spoken && number == 3 && play.label == "朗读" &&
                    position.wait(for: \.label, toEqual: "音色已就绪，点击播放", timeout: 320) {
                    print("A04", ext, "explicit retry after readiness")
                    tap("lamp-play")
                    spoken = follow()
                }
                if spoken { XCTAssertEqual(play.label, "暂停") }
                if play.label == "暂停" {
                    let pause = app.buttons.matching(NSPredicate(format: "identifier == %@ AND label == %@", "lamp-play", "暂停")).firstMatch
                    XCTAssertTrue(pause.isHittable)
                    pause.tap()
                }
                XCTAssertTrue(play.wait(for: \.label, toEqual: "朗读", timeout: 10))
            } else {
                XCTAssertEqual(play.label, "朗读")
            }
            print("A04", ext, "lamp", number, "chapter", number < 4 ? 1 : 2, "requested", heard)
        }
        page(3)
        tap("owned-tools")
        tap("listen-now")
        if navigation {
            let cancel = app.buttons.matching(NSPredicate(format: "identifier == %@ AND label == %@", "lamp-play", "暂停")).firstMatch
            if cancel.waitForExistence(timeout: 5) { cancel.tap() }
            XCTAssertTrue(play.wait(for: \.label, toEqual: "朗读", timeout: 12))
        }
        lamp(3, heard: !navigation)
        tap("lamp-next")
        lamp(4, heard: false)
        tap("lamp-next")
        lamp(5, heard: false)
        if !navigation {
            tap("lamp-play")
            lamp(5, heard: true)
        }
        tap("lamp-close")
        page(5)
        app.terminate()
        XCTAssertTrue(app.wait(for: .notRunning, timeout: 15))
        if navigation { app.launchArguments.append("-anchorOnly") }
        app.launchArguments.append("-audioCheck")
        app.launch()
        let proof = app.staticTexts["audio-proof"].firstMatch
        XCTAssertTrue(proof.waitForExistence(timeout: 65))
        if navigation {
            print("A04 NAV", proof.label)
            XCTAssertEqual(proof.label, "disk=5 navigation only")
            app.terminate()
            return
        }
        print("A04", ext, "separate write control", proof.label)
        XCTAssertTrue(proof.label.hasPrefix("disk=5 firstBufferMs="), proof.label)
        XCTAssertTrue(proof.label.contains("signalBufferMs="))
        app.terminate()
    }
}
