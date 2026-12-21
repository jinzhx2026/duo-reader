import XCTest

@MainActor
final class BookSourceTests: XCTestCase {
    func testRoundTrip() throws {
        continueAfterFailure = false
        let app = XCUIApplication()
        app.launchArguments = ["-storeProbe", "-f04Atlas", "-f04Invalid"]
        app.launch()

        func tap(_ id: String) {
            let item = app.buttons[id].firstMatch
            guard item.waitForExistence(timeout: 35) else {
                print("F05 missing", id, app.state.rawValue, app.buttons.debugDescription)
                XCTFail("Missing " + id)
                return
            }
            if id == "library-atlas" {
                XCTAssertTrue(app.wait(for: .runningForeground, timeout: 20))
                XCTAssertTrue(item.wait(for: \.isEnabled, toEqual: true, timeout: 25))
                let limit = Date().addingTimeInterval(20)
                while item.frame.isEmpty && Date() < limit && app.state == .runningForeground {
                    RunLoop.current.run(until: Date().addingTimeInterval(0.1))
                }
                XCTAssertFalse(item.frame.isEmpty || item.frame.isInfinite)
                print("F05 launch geometry", app.state.rawValue, app.frame, item.frame, item.isEnabled)
                XCTAssertTrue(app.frame.intersects(item.frame))
            }
            XCTAssertTrue(item.wait(for: \.isHittable, toEqual: true, timeout: 15), id)
            item.tap()
        }
        func back() {
            let until = Date().addingTimeInterval(12)
            repeat {
                let candidates = app.buttons.matching(identifier: "BackButton").allElementsBoundByIndex
                if let button = candidates.first(where: { $0.isHittable }) {
                    print("F05 system back", button.label, button.frame)
                    button.tap()
                    return
                }
                RunLoop.current.run(until: Date().addingTimeInterval(0.25))
            } while Date() < until
            print("F05 navigation", app.navigationBars.debugDescription)
            XCTFail("No hittable system back button")
        }
        func original(_ title: String, _ text: String, _ number: Int, _ key: String) {
            let quote = app.staticTexts["citation-original"].firstMatch
            XCTAssertTrue(quote.waitForExistence(timeout: 15))
            XCTAssertEqual(quote.label, text)
            XCTAssertEqual(app.staticTexts["citation-book"].label, "《\(title)》")
            XCTAssertTrue(app.staticTexts["第 \(number) 段"].firstMatch.exists)
            XCTAssertTrue(app.staticTexts["import-1:" + key].firstMatch.exists)
            print("F05 checked original", title, number)
        }
        func blocked() {
            let message = app.descendants(matching: .any).matching(NSPredicate(format: "label CONTAINS %@", "无法核对出处")).firstMatch
            XCTAssertTrue(message.waitForExistence(timeout: 15))
            XCTAssertFalse(app.staticTexts["citation-original"].exists)
            XCTAssertFalse(app.staticTexts["citation-book"].exists)
        }
        let a = "__LEFT_KEY__"
        let b = "__RIGHT_KEY__"
        tap("library-atlas")
        tap("topic-index")
        tap("atlas-book-directory")
        tap("atlas-book-" + a)
        let top = app.buttons["atlas-passage-0"]
        XCTAssertTrue(top.waitForExistence(timeout: 20))
        let last = app.buttons["atlas-passage-19"]
        for _ in 0..<8 {
            if last.exists && last.isHittable { break }
            app.swipeUp()
        }
        XCTAssertTrue(last.wait(for: \.isHittable, toEqual: true, timeout: 8))
        XCTAssertFalse(top.exists && top.isHittable)
        for index in 20...22 { XCTAssertFalse(app.buttons["atlas-passage-\(index)"].exists) }
        let y = last.frame.minY
        tap("atlas-passage-19")
        original("菜园", "自编菜园第20段。", 20, a)
        tap("atlas-source-back")
        XCTAssertTrue(last.wait(for: \.isHittable, toEqual: true, timeout: 10))
        XCTAssertEqual(last.frame.minY, y, accuracy: 2)
        XCTAssertFalse(top.exists && top.isHittable)
        print("F05 position", y, last.frame.minY)
        tap("fixture-left")
        tap("atlas-passage-19")
        blocked()
        tap("atlas-source-back")
        tap("fixture-restore")
        tap("atlas-passage-19")
        original("菜园", "自编菜园第20段。", 20, a)
        tap("atlas-source-back")
        back()
        tap("atlas-book-" + b)
        tap("atlas-passage-0")
        original("词典", "西红柿又称番茄。", 1, b)
        tap("fixture-archive")
        blocked()
        tap("fixture-recover")
        original("词典", "西红柿又称番茄。", 1, b)
        tap("atlas-source-back")
        XCTAssertTrue(app.buttons["atlas-passage-0"].waitForExistence(timeout: 12))
        back()
        XCTAssertTrue(app.buttons["atlas-book-" + b].waitForExistence(timeout: 12))
        back()
        XCTAssertTrue(app.buttons["atlas-book-directory"].waitForExistence(timeout: 12))
        tap("atlas-index-close")
        XCTAssertTrue(app.buttons["topic-index"].waitForExistence(timeout: 12))
        tap("atlas-close")
        XCTAssertTrue(app.buttons["library-atlas"].waitForExistence(timeout: 20))
        // F05 ends at the returned foreground shelf. Home delivery is a
        // separate device-lifecycle assertion, not a prerequisite for disk I/O.
        XCTAssertTrue(app.buttons["library-atlas"].firstMatch.wait(for: \.isHittable, toEqual: true, timeout: 15))
        XCTAssertEqual(app.state, .runningForeground)
        print("F05 returned to foreground shelf", app.state.rawValue)
        app.terminate()
        XCTAssertTrue(app.wait(for: .notRunning, timeout: 15))
        // Verification-only entry reads disk before any reader or 3D view.
        app.launchArguments = ["-storeProbe", "-f04After"]
        app.launch()
        XCTAssertTrue(app.staticTexts["citation-unchanged"].waitForExistence(timeout: 25))
        print("F05 progress and records identical")
        app.terminate()
    }
}
