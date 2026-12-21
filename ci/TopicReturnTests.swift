import XCTest

@MainActor
final class TopicReturnTests: XCTestCase {
    func testReturn() throws {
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
            if ["atlas-next", "topic-1"].contains(id) && !item.isHittable {
                if id == "atlas-next" { app.swipeUp() } else { app.swipeDown() }
            }
            XCTAssertTrue(item.wait(for: \.isHittable, toEqual: true, timeout: 15), id)
            item.tap()
        }
        let quote = app.staticTexts["atlas-topic-quote"].firstMatch
        let title = app.staticTexts["selected-topic"].firstMatch
        let a = "晴芒与鹭纹见于菜园。"
        let b = "晴芒与鹭纹见于词典。"
        func expect(_ name: String, _ sentence: String) {
            XCTAssertTrue(title.waitForExistence(timeout: 16))
            XCTAssertEqual(title.label, name)
            XCTAssertTrue(quote.waitForExistence(timeout: 20))
            XCTAssertEqual(quote.label, sentence)
            let book = sentence == a ? "菜园" : "词典"
            XCTAssertTrue(app.staticTexts["《" + book + "》 · 第 1 段"].firstMatch.exists)
            print("F05 route", name, book, 1)
        }
        func unavailable() {
            XCTAssertTrue(app.staticTexts["topic-unavailable"].firstMatch.waitForExistence(timeout: 15))
            XCTAssertFalse(quote.exists)
            XCTAssertFalse(app.staticTexts[a].exists || app.staticTexts[b].exists)
            XCTAssertFalse(app.buttons["source-1"].exists || app.buttons["source-2"].exists)
            print("F05 no citation or source action")
        }
        tap("library-atlas")
        XCTAssertTrue(quote.waitForExistence(timeout: 20))
        let root = title.label
        XCTAssertTrue(["晴芒", "鹭纹"].contains(root))
        let related = root == "晴芒" ? "鹭纹" : "晴芒"
        let first = quote.label
        XCTAssertTrue([a, b].contains(first))
        let second = first == a ? b : a
        expect(root, first)
        tap("atlas-next")
        expect(root, second)
        tap("topic-index")
        tap("tree-entry-" + root)
        expect(root, second)
        tap("topic-1")
        expect(related, second)
        tap("atlas-next")
        expect(related, first)
        tap("atlas-focus-back")
        expect(root, second)
        tap("atlas-next")
        expect(root, first)
        tap("atlas-focus-back")
        expect(root, second)
        XCTAssertFalse(app.buttons["atlas-focus-back"].exists)

        tap("topic-index")
        tap("tree-entry-旧笺")
        unavailable()
        tap("atlas-focus-back")
        expect(root, second)
        tap("topic-index")
        tap("tree-entry-" + root)
        tap("topic-1")
        expect(related, second)
        tap("atlas-next")
        expect(related, first)
        tap(second == a ? "fixture-left" : "fixture-right")
        tap("atlas-focus-back")
        unavailable()
        tap("fixture-restore")
        tap("atlas-focus-back")
        expect(root, second)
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
