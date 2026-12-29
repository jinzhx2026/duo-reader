import XCTest

// Disposable seeded F05 acceptance only. Actual Files and real reader
// visit/dwell evidence are separate tests, not implied by this seed.
@MainActor
final class F05ControlledTopicTests: XCTestCase {
    func testControlledPairFocusReturnAndPrivateOnly() throws {
        continueAfterFailure = false
        let app = XCUIApplication()
        app.launchArguments = ["-storeProbe", "-f04Atlas", "-f04Invalid"]
        app.launch()
        let a = "番茄又称西红柿。"
        let b = "西红柿又称番茄。"
        let privateText = "F05旧笔记仅个人留存"
        let appleA = "苹果是一种水果。"
        let appleB = "苹果是一家科技公司。"

        func tap(_ id: String) {
            let item = app.buttons[id].firstMatch
            XCTAssertTrue(item.waitForExistence(timeout: 35), id)
            if ["tree-entry-番茄", "topic-1", "atlas-next", "end-pair"].contains(id) {
                for _ in 0..<6 where !item.isHittable {
                    if id == "topic-1" || id == "end-pair" { app.swipeDown() }
                    else { app.swipeUp() }
                }
            }
            XCTAssertTrue(item.wait(for: \.isHittable, toEqual: true, timeout: 20), id)
            if id == "library-atlas" {
                XCTAssertTrue(app.wait(for: .runningForeground, timeout: 20))
                XCTAssertTrue(item.wait(for: \.isEnabled, toEqual: true, timeout: 25))
                XCTAssertFalse(item.frame.isEmpty || item.frame.isInfinite)
                XCTAssertTrue(app.frame.intersects(item.frame))
            }
            item.tap()
        }
        let quote = app.staticTexts["atlas-topic-quote"].firstMatch
        let title = app.staticTexts["selected-topic"].firstMatch
        func expect(_ topic: String, _ text: String) {
            XCTAssertTrue(title.waitForExistence(timeout: 20))
            XCTAssertEqual(title.label, topic)
            XCTAssertTrue(quote.waitForExistence(timeout: 20))
            XCTAssertEqual(quote.label, text)
            let book = text == a ? "菜园" : "词典"
            XCTAssertTrue(app.staticTexts["《" + book + "》 · 第 1 段"].firstMatch.exists)
        }
        func blocked() {
            XCTAssertTrue(app.staticTexts["topic-unavailable"].firstMatch.waitForExistence(timeout: 20))
            XCTAssertFalse(quote.exists)
            XCTAssertFalse(app.staticTexts[a].exists || app.staticTexts[b].exists)
            XCTAssertFalse(app.buttons["source-1"].exists || app.buttons["source-2"].exists)
        }

        tap("library-atlas")
        // Select real controlled topic explicitly; do not depend on initial graph rank.
        tap("topic-index")
        XCTAssertTrue(app.buttons["tree-entry-番茄"].firstMatch.waitForExistence(timeout: 20))
        XCTAssertTrue(app.buttons["tree-entry-西红柿"].firstMatch.exists)
        let directoryRows = app.buttons.matching(NSPredicate(format: "identifier BEGINSWITH %@", "tree-entry-"))
        XCTAssertEqual(Set(directoryRows.allElementsBoundByIndex.map(\.identifier)), Set(["tree-entry-番茄", "tree-entry-西红柿"]))
        XCTAssertFalse(app.buttons["tree-entry-苹果"].firstMatch.exists)
        tap("tree-entry-番茄")
        XCTAssertTrue(quote.waitForExistence(timeout: 20))
        let first = quote.label
        XCTAssertTrue([a, b].contains(first))
        let second = first == a ? b : a
        expect("番茄", first)
        tap("atlas-next")
        expect("番茄", second)

        // Actual cross-book comparison: exact two source rows and their own book labels.
        tap("pair-sources")
        XCTAssertTrue(app.staticTexts[a].firstMatch.waitForExistence(timeout: 20))
        XCTAssertTrue(app.staticTexts[b].firstMatch.waitForExistence(timeout: 20))
        XCTAssertTrue(app.staticTexts["《菜园》 · 第 1 段"].firstMatch.exists)
        XCTAssertTrue(app.staticTexts["《词典》 · 第 1 段"].firstMatch.exists)
        let open = app.buttons.matching(NSPredicate(format: "identifier BEGINSWITH %@", "atlas-pair-open-v1-"))
        XCTAssertEqual(open.count, 2)
        XCTAssertEqual(Set(open.allElementsBoundByIndex.map(\.identifier)).count, 2)
        XCTAssertFalse(app.buttons["change-source"].exists)
        tap("end-pair")
        expect("番茄", second)

        // Neighbor is the other real term; exact same full-row source is retained.
        XCTAssertTrue(app.buttons["topic-1"].firstMatch.label.hasPrefix("西红柿"))
        tap("topic-1")
        expect("西红柿", second)
        tap("atlas-next")
        expect("西红柿", first)
        tap(second == a ? "fixture-left" : "fixture-right")
        tap("atlas-focus-back")
        blocked()
        tap("fixture-restore")
        tap("atlas-next")
        expect("番茄", first)
        tap("atlas-next")
        expect("番茄", second)

        // Canonical grouped suggestions only; neither unvisited apple row creates a pair.
        tap("atlas-citations")
        let pairs = app.buttons.matching(identifier: "citation-pair")
        XCTAssertTrue(pairs.firstMatch.waitForExistence(timeout: 20))
        XCTAssertEqual(pairs.count, 1)
        tap("citation-pair")
        XCTAssertTrue(app.staticTexts["quote-left"].firstMatch.waitForExistence(timeout: 20))
        XCTAssertEqual(Set([app.staticTexts["quote-left"].label, app.staticTexts["quote-right"].label]), Set([a, b]))
        XCTAssertFalse(app.staticTexts[appleA].exists || app.staticTexts[appleB].exists)
        tap("citation-close")

        // Old exact local quote is personal text only. No original/action or new topic.
        tap("atlas-我的笔记")
        XCTAssertTrue(app.staticTexts["个人留存 · 出处未获核对"].firstMatch.waitForExistence(timeout: 20))
        XCTAssertTrue(app.staticTexts[privateText].firstMatch.waitForExistence(timeout: 20))
        XCTAssertTrue(app.staticTexts["重点个人笔记"].firstMatch.exists)
        XCTAssertTrue(app.staticTexts["《菜园》"].firstMatch.exists)
        XCTAssertFalse(app.staticTexts[appleA].exists || app.staticTexts[appleB].exists)
        XCTAssertFalse(app.buttons["source-2"].exists || app.buttons["write-2"].exists)
        XCTAssertEqual(app.buttons.matching(NSPredicate(format: "identifier BEGINSWITH %@ OR identifier BEGINSWITH %@", "source-", "write-")).count, 0)
        tap("atlas-星图")
        expect("番茄", second)
        tap("topic-index")
        XCTAssertFalse(app.buttons["tree-entry-苹果"].exists)
        tap("atlas-index-close")

        tap("atlas-close")
        XCTAssertTrue(app.buttons["library-atlas"].firstMatch.waitForExistence(timeout: 20))
        XCTAssertTrue(app.buttons["library-atlas"].firstMatch.wait(for: \.isHittable, toEqual: true, timeout: 15))
        XCTAssertEqual(app.state, .runningForeground)
        app.terminate()
        XCTAssertTrue(app.wait(for: .notRunning, timeout: 15))
        // Existing independent verification-only entry compares raw records and sidecars.
        // Fixture restore already checks installed original bytes exactly.
        app.launchArguments = ["-storeProbe", "-f04After"]
        app.launch()
        XCTAssertTrue(app.staticTexts["citation-unchanged"].waitForExistence(timeout: 25))
        app.terminate()
    }
}
