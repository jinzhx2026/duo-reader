import UIKit
import XCTest

/// Actual ReaderScreen/ContinuousReader in an unscaled synthetic viewport;
/// never a physical hinge/safe-area measurement or screenshot-only assertion.
@MainActor
final class A03GeometryTests: XCTestCase {
    private struct Fixture {
        let fold: Bool
        let rtl: Bool
        var width: CGFloat { fold ? 700 : 400 }
        var safe: ClosedRange<CGFloat> {
            if fold { return rtl ? 100...400 : 0...400 }
            return rtl ? 130...400 : 0...270
        }
        var notesSafe: ClosedRange<CGFloat> { rtl ? 100...388 : 0...388 }
        var args: [String] {
            ["-reader", "-nosplash", "-hingeFeedback", "-flowTest", "-resetFlow", "-a03GeometryFixture"]
                + (fold ? ["-a03AsymmetricFold"] : []) + (rtl ? ["-a03RTL"] : [])
        }
    }
    private func ready(_ app: XCUIApplication, _ id: String, enabled: Bool = true) -> XCUIElement {
        let matches = app.buttons.matching(NSPredicate(format: "identifier == %@ OR label == %@", id, id))
        let item = matches.firstMatch
        XCTAssertTrue(item.waitForExistence(timeout: 45), id)
        XCTAssertEqual(matches.count, 1, "ambiguous actual button: \(id)")
        if enabled {
            XCTAssertTrue(item.wait(for: \.isHittable, toEqual: true, timeout: 20), id)
            XCTAssertTrue(item.isEnabled, id)
        } else {
            XCTAssertFalse(item.isEnabled, id)
        }
        return item
    }
    private func tap(_ app: XCUIApplication, _ id: String) { ready(app,id).tap() }
    private func viewport(_ app: XCUIApplication, _ fixture: Fixture) -> CGRect {
        let left = app.staticTexts["a03-fixture-left"], right = app.staticTexts["a03-fixture-right"]
        XCTAssertTrue(left.waitForExistence(timeout: 60)); XCTAssertTrue(right.waitForExistence(timeout: 20))
        XCTAssertFalse(app.staticTexts["a03-host-too-small"].exists)
        XCTAssertEqual(app.staticTexts["a03-fixture-direction"].label, fixture.rtl ? "RTL synthetic" : "LTR synthetic")
        XCTAssertEqual(right.frame.midX-left.frame.midX, fixture.width-20, accuracy: 1, "fixture must be unscaled")
        XCTAssertEqual(left.frame.midY,right.frame.midY,accuracy: 1)
        let r=CGRect(x:left.frame.midX-10,y:left.frame.midY+10,width:fixture.width,height:360)
        XCTAssertTrue(app.frame.insetBy(dx:-1,dy:-1).contains(r), "actual host does not fit fixture \(r)")
        return r
    }
    private func contained(_ rect: CGRect, _ view: CGRect, _ safe: ClosedRange<CGFloat>, name: String) {
        XCTAssertTrue(!rect.isEmpty && view.insetBy(dx:-1,dy:-1).contains(rect), name)
        XCTAssertGreaterThanOrEqual(rect.width,43.9,name); XCTAssertGreaterThanOrEqual(rect.height,43.9,name)
        XCTAssertGreaterThanOrEqual(rect.minX,view.minX+safe.lowerBound-1,name)
        XCTAssertLessThanOrEqual(rect.maxX,view.minX+safe.upperBound+1,name)
        print("A03 AX",name,rect,view,safe)
    }
    private func centered(_ rect: CGRect, _ view: CGRect, _ safe: ClosedRange<CGFloat>) {
        XCTAssertEqual(rect.midX,view.minX+(safe.lowerBound+safe.upperBound)/2,accuracy:2,"wrong physical pane/center")
    }
    private func margin(_ app: XCUIApplication, _ id: String, _ view: CGRect, _ safe: ClosedRange<CGFloat>) -> XCUIElement {
        let item=ready(app,id)
        contained(item.frame,view,safe,name:id); centered(item.frame,view,safe)
        XCTAssertEqual(item.frame.width,88,accuracy:1,"actual unscaled margin")
        return item
    }
    private func tools(_ app: XCUIApplication, _ names: [String], _ view: CGRect, _ safe: ClosedRange<CGFloat>, disabled: Set<String> = []) {
        var union=CGRect.null
        var seen=[CGRect]()
        for name in names {
            let item=ready(app,name,enabled: !disabled.contains(name)), rect=item.frame
            contained(rect,view,safe,name:name)
            XCTAssertFalse(seen.contains { $0.insetBy(dx:0.5,dy:0.5).intersects(rect.insetBy(dx:0.5,dy:0.5)) },"overlapping hit targets \(name)")
            seen.append(rect);union=union.union(rect)
        }
        centered(union,view,safe)
    }
    private func state(_ item: XCUIElement, fields: [String]) -> [String:String] {
        let raw=item.value as? String ?? ""
        var result=[String:String]()
        for token in raw.split(separator:" ") {
            let pair=token.split(separator:"=",maxSplits:1)
            if pair.count == 2 { result[String(pair[0])]=String(pair[1]) }
        }
        for key in fields { XCTAssertNotNil(result[key],"missing actual reader field \(key): \(raw)") }
        print("A03 STATE",raw)
        return result
    }
    private func fixedAnchor(_ item: XCUIElement, mode: String, pages: String) -> String {
        let s=state(item,fields:["source","mode","anchor","pages"])
        XCTAssertEqual(s["source"],"a03Fixture"); XCTAssertEqual(s["mode"],mode); XCTAssertEqual(s["pages"],pages)
        return s["anchor"] ?? "missing"
    }
    private func flowAnchor(_ item: XCUIElement) -> [String] {
        let s=state(item,fields:["page","offset","original","total","spread"])
        return ["page","offset","original","total","spread"].map { s[$0] ?? "missing" }
    }
    private func fixedTools(_ fold: Bool, notes: Bool = false) -> [String] {
        ["返回书架","listen-now","page-note","目录","reading-appearance"]
            + (notes ? ["resume-spread"] : fold ? ["compare-notes","compare-atlas"] : ["星图"]) + ["controls"]
    }
    private func exercise(_ fixture: Fixture, flow: Bool) {
        continueAfterFailure=false
        let app=XCUIApplication();app.launchArguments=fixture.args;app.launch()
        defer { app.terminate() }
        let view=viewport(app,fixture)
        let pages=fixture.fold ? "1,2" : "1"
        let dot=margin(app,"controls",view,fixture.safe)
        let anchor=fixedAnchor(dot,mode:"book",pages:pages)
        XCTAssertEqual(anchor,"1"); XCTAssertTrue(app.staticTexts["page-1"].waitForExistence(timeout:20))
        dot.tap(); tools(app,fixedTools(fixture.fold),view,fixture.safe)
        XCTAssertEqual(fixedAnchor(ready(app,"controls"),mode:"book",pages:pages),anchor)
        tap(app,"reading-appearance"); tap(app,"appearance-done")
        tools(app,fixedTools(fixture.fold),view,fixture.safe)
        tap(app,"controls"); XCTAssertTrue(app.buttons["listen-now"].waitForNonExistence(timeout:20))
        XCTAssertEqual(fixedAnchor(margin(app,"controls",view,fixture.safe),mode:"book",pages:pages),anchor)
        if fixture.fold {
            tap(app,"controls"); tap(app,"compare-notes")
            XCTAssertTrue(ready(app,"atlas-close").exists)
            let note=margin(app,"controls",view,fixture.notesSafe)
            XCTAssertEqual(fixedAnchor(note,mode:"notes",pages:"1"),anchor)
            note.tap(); tools(app,fixedTools(true,notes:true),view,fixture.notesSafe)
            XCTAssertEqual(fixedAnchor(ready(app,"controls"),mode:"notes",pages:"1"),anchor)
            tap(app,"controls"); tap(app,"atlas-close")
            XCTAssertTrue(app.buttons["atlas-close"].waitForNonExistence(timeout:20))
            XCTAssertEqual(fixedAnchor(margin(app,"controls",view,fixture.safe),mode:"book",pages:pages),anchor)
        }
        if flow {
            tap(app,"controls"); tap(app,"目录"); tap(app,"flow-start")
            let restore=margin(app,"flow-restore",view,fixture.safe)
            let original=flowAnchor(restore)
            restore.tap()
            let names=["flow-shelf","listen-now","flow-pins","flow-original","flow-previous","flow-next","flow-settings","flow-focus"]
            let previous=app.buttons["flow-previous"]
            XCTAssertTrue(previous.waitForExistence(timeout:20))
            tools(app,names,view,fixture.safe,disabled:previous.isEnabled ? [] : ["flow-previous"])
            let position=app.staticTexts["flow-position"]
            XCTAssertTrue(position.waitForExistence(timeout:20)); XCTAssertEqual(flowAnchor(position),original)
            tap(app,"flow-pins");tap(app,"flow-pins-done")
            tools(app,names,view,fixture.safe,disabled:previous.isEnabled ? [] : ["flow-previous"])
            XCTAssertEqual(flowAnchor(position),original)
            tap(app,"flow-focus"); XCTAssertTrue(position.waitForNonExistence(timeout:20))
            XCTAssertEqual(flowAnchor(margin(app,"flow-restore",view,fixture.safe)),original)
        }
    }
    func testAsymmetricPhoneLTRAndRTL() {
        XCUIDevice.shared.orientation = .landscapeLeft
        defer { XCUIDevice.shared.orientation = .portrait }
        exercise(Fixture(fold:false,rtl:false),flow:false)
        exercise(Fixture(fold:false,rtl:true),flow:true)
    }
    func testAsymmetricFoldLTRAndRTLNotes() {
        XCUIDevice.shared.orientation = .landscapeLeft
        defer { XCUIDevice.shared.orientation = .portrait }
        exercise(Fixture(fold:true,rtl:false),flow:false)
        exercise(Fixture(fold:true,rtl:true),flow:true)
    }
}
