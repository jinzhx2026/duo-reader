import XCTest
#if targetEnvironment(simulator) && HAS_XCUI_HINGE
import XCUIAutomation
import UIKit

@MainActor
final class ImportTests: XCTestCase {
    func testListenImportedBook() {
        let device = XCUIDevice.shared
        guard let hinge = device.hinge else { XCTFail("Duo hinge required"); return }
        let angle = hinge.angle
        let app = XCUIApplication()
        defer { app.terminate(); hinge.angle = angle }
        func mark(_ name: String) {
            print("DUO_EVENT", "import", name, Date().timeIntervalSince1970)
        }
        func tap(_ id: String) {
            let button = app.buttons[id]
            guard button.waitForExistence(timeout: 15) else { XCTFail("Missing " + id); return }
            button.tap()
        }
        func wait(_ id: String, _ value: String, _ timeout: Double) -> Bool {
            let item = app.staticTexts[id]
            let match = NSPredicate(format: "label CONTAINS %@", value)
            let check = XCTNSPredicateExpectation(predicate: match, object: item)
            return XCTWaiter.wait(for: [check], timeout: timeout) == .completed
        }
        hinge.angle = 0
        app.launchArguments = ["-nosplash", "-importProof"]
        app.launch()
        guard app.buttons["library-settings"].waitForExistence(timeout: 65) else { XCTFail("No library"); return }
        mark("library")
        tap("library-settings")
        tap("desk-听读")
        mark("open")
        guard app.buttons["listen-file"].waitForExistence(timeout: 10) else { XCTFail("No import"); return }
        mark("select")
        tap("listen-file")
        guard wait("import-text", "树叶落在小路上", 15) else { XCTFail("No book text"); return }
        mark("text")
        let first = app.staticTexts["import-text"].label
        let token = String(first.filter { $0.isASCII && $0.isNumber })
        XCTAssertEqual(token.count, 4)
        print("FRESH_IMPORT", token)
        let cold = wait("import-status", "正在朗读", 42)
        print("COLD_SPEECH", cold)
        if !cold {
            // Keep the initial failure visible. Diagnose the warm path independently,
            // without extending the application's timeout or starting it late.
            print("COLD_FAILURE", app.staticTexts["import-status"].label, app.staticTexts["import-status"].value ?? "")
            guard wait("import-status", "音色已就绪", 480) else { XCTFail("Voice unavailable: " + String(describing: app.staticTexts["import-status"].value)); return }
            print("WARM_RETRY", Date().timeIntervalSince1970)
            tap("import-play")
            guard wait("import-status", "正在朗读", 42) else { XCTFail("Warm start failed"); return }
        }
        mark("speaking")
        print("APPLE_EPUB", app.staticTexts["import-voice"].label, app.staticTexts["import-voice"].value ?? "")
        tap("import-play")
        guard wait("import-status", "已暂停", 6) else { XCTFail("Pause failed"); return }
        mark("pause")
        tap("import-play")
        guard wait("import-status", "正在朗读", 20) else { XCTFail("Resume failed"); return }
        mark("resume")
        guard wait("import-text", "门开了", 35) else { XCTFail("Missing second spine item"); return }
        mark("next")
        XCTAssertTrue(wait("import-status", "全书已读完", 30))
        tap("import-done")
        XCTAssertTrue(app.buttons["listen-file"].waitForExistence(timeout: 8))
        mark("chooseTXT")
        tap("listen-file")
        guard wait("import-text", "a little boat", 12) else { XCTFail("No TXT paragraph"); return }
        guard wait("import-status", "正在朗读", 42) else {
            XCTFail("No TXT speech callback: " + app.staticTexts["import-status"].label); return
        }
        XCTAssertTrue(app.staticTexts["import-text"].label.contains(token))
        mark("english")
        print("APPLE_TXT", app.staticTexts["import-voice"].label, app.staticTexts["import-voice"].value ?? "")
        tap("import-play")
        XCTAssertTrue(wait("import-status", "已暂停", 8))
        mark("fold")
        hinge.angle = .pi
        RunLoop.current.run(until: Date().addingTimeInterval(4))
        mark("return")
        hinge.angle = 0
        XCTAssertTrue(wait("import-text", "a little boat", 15))
        XCTAssertTrue(wait("import-status", "已暂停", 8))
        tap("import-done")
        XCTAssertTrue(app.buttons["listen-file"].waitForExistence(timeout: 10))
        mark("compare")
        tap("parallel-open")
        tap("parallel-menu")
        tap("parallel-zh-B")
        tap("compare-system")
        guard wait("compare-tier", "·", 40) else { XCTFail("No comparison voice"); return }
        print("APPLE_COMPARE", app.staticTexts["compare-tier"].label)
        mark("system")
        RunLoop.current.run(until: Date().addingTimeInterval(2))
        tap("parallel-play")
        guard wait("parallel-position", "第 2 句", 16) else { XCTFail("No reference playback"); return }
        mark("reference")
        tap("parallel-done")
        XCTAssertTrue(app.buttons["listen-file"].waitForExistence(timeout: 8))
        mark("done")
        XCTAssertTrue(cold, "Cold start failed, even if retry worked")
    }
}
#endif
