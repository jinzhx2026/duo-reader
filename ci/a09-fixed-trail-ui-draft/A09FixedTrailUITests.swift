import XCTest

/// Actual fixed sample book, real Duo hinge, no injected notes or layout fixture.
/// Caption is not interactive. Missing or ambiguous native AX text is a failure.
@MainActor
final class A09FixedTrailUITests: XCTestCase {
    private let ordinary = "A09 ordinary note only"
    private let body: [Int: [String]] = [
        1: ["雾从港口漫进来的时候，灯塔的光一圈一圈扫过水面。林晚舟站在栈桥尽头，手里捏着一封迟到了三年的信。",
            "信封上是她自己的字。收信的地址却是一座早已停用的灯塔。"],
        2: ["雾港的最后一班渡船刚走，栈桥上只剩下替人看行李的老陈。",
            "他把信封迎着灯看了看。那枚邮戳里有一只展翅的小鸟，是从前跟船的邮局用的。"],
        9: ["信纸背面画着一条歪歪斜斜的航线，从栈桥一直连到灯塔。旁边是她小时候写的字。",
            "爸爸，你下班的时候，也能看见我吗？"],
        10: ["信封内侧还藏着一枚邮戳。日期比外面的晚一天，印泥是父亲惯用的蓝。",
             "她把信纸翻回来。那个一直没敢读的答案，只有小小一行。"]
    ]
    private let logical = CGRect(x: 0, y: 0, width: 951, height: 669)
    private let seam: CGFloat = 475.5
    private func failure(_ reason: String) -> NSError { NSError(domain: "A09: " + reason, code: 1) }
    private func wait(_ seconds: TimeInterval, _ ready: () -> Bool) -> Bool {
        let end = ProcessInfo.processInfo.systemUptime + seconds
        repeat {
            if ready() { return true }
            RunLoop.current.run(until: Date().addingTimeInterval(0.15))
        } while ProcessInfo.processInfo.systemUptime < end
        return false
    }
    private func canonical(_ text: String) -> String {
        text.replacingOccurrences(of: "\\s+", with: " ", options: .regularExpression)
    }
    private func exactLabel(_ app: XCUIApplication, _ value: String) -> XCUIElementQuery {
        app.staticTexts.matching(NSPredicate(format: "label == %@", value))
    }
    private func uniqueHit(_ query: XCUIElementQuery, _ name: String) throws -> XCUIElement {
        guard wait(35, { query.count == 1 && query.firstMatch.exists && query.firstMatch.isHittable
            && !query.firstMatch.frame.isEmpty }) else { throw failure(name + " not uniquely hittable") }
        return query.firstMatch
    }
    private func button(_ app: XCUIApplication, _ id: String) throws -> XCUIElement {
        try uniqueHit(app.buttons.matching(identifier: id), id)
    }
    private func rect(_ frame: CGRect) -> [Double] {
        [Double(frame.minX), Double(frame.minY), Double(frame.width), Double(frame.height)]
    }
    private func valid(_ frame: CGRect, left: Bool) -> Bool {
        !frame.isEmpty && !frame.isNull && !frame.isInfinite && logical.contains(frame)
            && (left ? frame.maxX <= seam : frame.minX >= seam)
    }
    private func emit(_ kind: String, _ fields: [String: Any]) throws {
        var value = fields
        value["epoch"] = Date().timeIntervalSince1970
        let bytes = try JSONSerialization.data(withJSONObject: value, options: [.sortedKeys])
        print(kind + " " + String(decoding: bytes, as: UTF8.self))
    }
    private func frameClose(_ a: [Double], _ b: [Double]) -> Bool {
        a.count == 4 && b.count == 4 && zip(a, b).allSatisfy { abs($0.0 - $0.1) <= 1 }
    }

    private func readSpread(_ app: XCUIApplication, anchor: Int, left: Int, marks: Int,
                            onInner: () -> Bool) -> ([String: Any], [String: [Double]])? {
        guard onInner() && app.state == .runningForeground else { return nil }
        let c = app.buttons.matching(identifier: "controls")
        guard c.count == 1, let raw = c.firstMatch.value as? String, c.firstMatch.isHittable,
              c.firstMatch.label == "展开阅读工具", !app.textViews["note-text"].exists else { return nil }
        let tokens = raw.split(separator: " ").map(String.init)
        func field(_ name: String) -> String {
            let values = tokens.filter { $0.hasPrefix(name + "=") }
            return values.count == 1 ? String(values[0].dropFirst(name.count + 1)) : ""
        }
        guard field("source") == "api", field("status") == "open", field("mode") == "book",
              field("anchor") == String(anchor), field("pages") == "\(left),\(left+1)",
              field("axis") == "vertical", field("size") == "951x669",
              Double(field("seam")) == Double(seam),
              let angle = Double(field("deg")), abs(angle - 180) <= 5 else { return nil }
        let pages = app.staticTexts.matching(NSPredicate(format: "identifier MATCHES %@", "^page-[0-9]+$"))
        guard pages.allElementsBoundByIndex.map(\.identifier).sorted() == ["page-\(left)","page-\(left+1)"].sorted() else { return nil }
        let captions = app.staticTexts.matching(NSPredicate(format: "label BEGINSWITH %@ AND label CONTAINS %@", "阅读位置 ", "至此重点"))
        let expected = "阅读位置 \(100 * left / 12)% · 至此重点 \(marks) 处"
        // Not isHittable: product explicitly disables hit testing on this overlay.
        guard captions.count == 1, captions.firstMatch.exists else { return nil }
        let label = captions.firstMatch.label, cf = captions.firstMatch.frame
        guard canonical(label) == expected, valid(cf, left: true) else { return nil }
        var geometry: [String: [Double]] = [:]
        var ink: [String: [String: Any]] = [:]
        var footers: [String: [String: Any]] = [:]
        for p in [left, left+1] {
            guard let paragraphs = body[p] else { return nil }
            let footerID = "page-\(p)"
            let fq = app.staticTexts.matching(identifier: footerID)
            guard fq.count == 1, canonical(fq.firstMatch.label) == "\(p) / 12",
                  valid(fq.firstMatch.frame, left: p == left) else { return nil }
            let ff = fq.firstMatch.frame
            geometry[footerID] = rect(ff)
            footers[footerID] = ["label": fq.firstMatch.label, "frame": rect(ff)]
            if p == left && cf.maxY > ff.minY + 1 { return nil }
            for (i, paragraph) in paragraphs.enumerated() {
                let id = "ink-\(p-1)-\(i)"
                let q = app.staticTexts.matching(identifier: id)
                guard q.count == 1, q.firstMatch.label == paragraph, valid(q.firstMatch.frame, left: p == left) else { return nil }
                let f = q.firstMatch.frame
                if p == left && f.maxY > cf.minY + 1 { return nil }
                geometry[id] = rect(f)
                ink[id] = ["label": q.firstMatch.label, "frame": rect(f)]
            }
        }
        return (["anchor": anchor, "left": left, "marks": marks, "caption": label, "captionFrame": rect(cf),
                 "feedback": raw, "appFrame": rect(app.frame), "ink": ink, "footers": footers], geometry)
    }

    func testActualInnerFixedTrailOrdinaryAndImportant() throws {
        #if targetEnvironment(simulator) && HAS_XCUI_HINGE
        continueAfterFailure = false
        let hinge = try XCTUnwrap(XCUIDevice.shared.hinge, "actual Duo hinge required")
        let app = XCUIApplication()
        func onInner() -> Bool {
            let frame = app.frame
            return abs(hinge.angle - .pi) < 0.05 && abs(min(frame.width, frame.height) - 669) <= 1
                && abs(max(frame.width, frame.height) - 951) <= 1
        }
        hinge.angle = .pi
        guard wait(20, { abs(hinge.angle - .pi) < 0.05 }) else { throw failure("real hinge did not open") }
        app.launchArguments = ["-hingeFeedback", "-shelfAudit"]
        app.launch()
        guard wait(25, { onInner() }) else { throw failure("inner display not reached") }
        try button(app, "enter-library").tap()
        guard app.buttons["enter-library"].waitForNonExistence(timeout: 95) else { throw failure("real entry did not finish") }
        if !app.buttons["zone-0"].exists || !app.buttons["zone-0"].isHittable {
            try button(app, "library-categories").tap()
        }
        try button(app, "zone-0").tap()
        guard wait(25, { app.buttons["zone-0"].value as? String == "已到馆" }) else { throw failure("library zone not ready") }
        let sample = try button(app, "volume-0")
        guard sample.label == "雾港来信" else { throw failure("wrong curated book") }
        sample.tap()

        var originalGeometry: [Int: [String: [Double]]] = [:]
        func stage(_ name: String, anchor: Int, left: Int, marks: Int) throws {
            var latest: ([String: Any], [String: [Double]])?
            var consecutive = 0
            let ok = wait(60) {
                if let result = readSpread(app, anchor: anchor, left: left, marks: marks, onInner: onInner) {
                    latest = result; consecutive += 1
                } else { latest = nil; consecutive = 0 }
                return consecutive >= 2
            }
            guard ok, let result = latest else { throw failure(name + ": exact caption/ink/footer AX missing, ambiguous or outside measured left surplus") }
            if let baseline = originalGeometry[left] {
                guard Set(baseline.keys) == Set(result.1.keys) && baseline.allSatisfy({ key, value in
                    guard let actual = result.1[key] else { return false }
                    return frameClose(value, actual)
                }) else { throw failure(name + ": original ink/footer bounds changed") }
            } else { originalGeometry[left] = result.1 }
            var payload = result.0; payload["stage"] = name; payload["hinge"] = Double(hinge.angle)
            try emit("A09_TRAIL", payload)
        }
        func createNote(page: Int, text: String, important: Bool) throws {
            guard let quote = body[page]?.first else { throw failure("unknown original page") }
            let ink = try uniqueHit(app.staticTexts.matching(identifier: "ink-\(page-1)-0"), "original printed ink")
            guard ink.label == quote else { throw failure("wrong original printed quote") }
            ink.doubleTap()
            let input = try uniqueHit(app.textViews.matching(identifier: "note-text"), "actual note editor")
            let title = app.staticTexts.matching(NSPredicate(format: "label CONTAINS %@ AND label CONTAINS %@", "雾港来信", "第 \(page) 页"))
            guard wait(20, { title.count == 1 && exactLabel(app, quote).count == 1 }) else { throw failure("wrong actual note page or quote") }
            let priority = try button(app, "note-priority")
            guard priority.label.contains("标为重点") && !priority.label.contains("已标为重点"), (input.value as? String ?? "") == "" else { throw failure("fresh note not empty/unstarred") }
            if !text.isEmpty {
                input.tap(); input.typeText(text)
                guard input.value as? String == text else { throw failure("ordinary note text was not entered") }
            }
            if important {
                priority.tap()
                guard wait(15, { priority.label.contains("已标为重点") }) else { throw failure("important toggle not observed") }
            }
            let save = try button(app, "note-save")
            guard save.isEnabled else { throw failure("actual note save disabled") }
            try emit("A09_NOTE", ["page": page, "important": important, "text": input.value as? String ?? "", "quote": quote])
            save.tap()
            guard input.waitForNonExistence(timeout: 20) else { throw failure("editor did not close") }
            try button(app, "atlas-close").tap()
        }
        func jump(page: Int, later: Bool) throws {
            try button(app, "controls").tap()
            try uniqueHit(app.buttons.matching(NSPredicate(format: "label == %@", "目录")), "actual contents entry").tap()
            guard app.navigationBars["目录与进度"].waitForExistence(timeout: 20) else { throw failure("actual contents panel not open") }
            let q = app.buttons.matching(identifier: "jump-\(page)")
            for _ in 0..<6 {
                if q.count == 1 && q.firstMatch.isHittable { break }
                if later { app.swipeUp(velocity: .slow) } else { app.swipeDown(velocity: .slow) }
            }
            try uniqueHit(q, "actual contents page \(page)").tap()
            guard app.navigationBars["目录与进度"].waitForNonExistence(timeout: 20) else { throw failure("contents did not close") }
            try emit("A09_JUMP", ["page": page])
        }
        try stage("fresh-left", anchor: 1, left: 1, marks: 0)
        try createNote(page: 1, text: ordinary, important: false)
        try stage("ordinary-not-important", anchor: 1, left: 1, marks: 0)
        try createNote(page: 2, text: "", important: true)
        try stage("right-future-important", anchor: 2, left: 1, marks: 0)
        try jump(page: 9, later: true)
        try stage("jump-position-with-prior-important", anchor: 9, left: 9, marks: 1)
        try createNote(page: 9, text: "", important: true)
        try stage("current-important", anchor: 9, left: 9, marks: 2)
        try jump(page: 1, later: false)
        try stage("return-left-original", anchor: 1, left: 1, marks: 0)
        try emit("A09_DONE", ["anchor": 1])
        app.terminate()
        #else
        XCTFail("Actual Duo simulator hinge API required; no fixture fallback")
        #endif
    }
}
