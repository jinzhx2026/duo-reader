import XCTest

/// Real ordinary-phone fallback card hit geometry; history is generated only
/// by the three actual reader opens and real "移出最近" swipe actions.
@MainActor final class D01RecentFallbackUITests: XCTestCase {
    private let app = XCUIApplication()
    private let samples = ["雾港来信","长河落日","夜行手记","纸上山河"]
    private let firstText = "雾从港口漫进来的时候，灯塔的光一圈一圈扫过水面。林晚舟站在栈桥尽头，手里捏着一封迟到了三年的信。"
    private let secondText = "测量队送来一张旧地图。地图把河道画在村外，我站在河湾里，脚下却是三十年的梨园。"
    private var levels: XCUIElement { app.buttons["hall-levels"] }
    private var management: XCUIElement { app.buttons["personal-shelf"] }
    private let ids = ["reader.sample.mist","reader.sample.river","reader.sample.night","reader.sample.hills"]
    private func wait(_ item: XCUIElement) throws -> XCUIElement {
        let ready = item.waitForExistence(timeout: 45) && item.wait(for: \.isHittable,toEqual:true,timeout:20)
        return try XCTUnwrap(ready && item.isEnabled ? item : nil,"Unavailable: \(item.identifier)")
    }
    private func tap(_ item: XCUIElement) throws { try wait(item).tap() }
    private func tap(_ name: String) throws { try tap(app.buttons[name]) }
    private func rect(_ r: CGRect) -> [Double] { [Double(r.minX),Double(r.minY),Double(r.width),Double(r.height)] }
    private func marker(_ key: String,_ data: [String: Any]) throws {
        var payload=data;payload["epoch"]=Date().timeIntervalSince1970
        let bytes=try JSONSerialization.data(withJSONObject:payload,options:[.sortedKeys])
        print(key,String(decoding:bytes,as:UTF8.self))
    }
    private func floor(_ value: Int, ascend: Bool = false) throws {
        try tap(levels)
        XCTAssertTrue(app.staticTexts["当前第 \(value) 层 · 共 2 层"].waitForExistence(timeout:20))
        if ascend { try tap("上楼") }
        else { try tap("levels-close") }
        XCTAssertTrue(app.buttons["levels-close"].waitForNonExistence(timeout:20))
        try marker("D01_FLOOR",["floor":value,"ascend":ascend])
    }
    private func verifyCards(_ stage: String, _ order: [Int], fallback: Bool = false) throws {
        let query=app.buttons.matching(NSPredicate(format:"identifier BEGINSWITH %@", "volume-"))
        let deadline=ProcessInfo.processInfo.systemUptime+60
        while ProcessInfo.processInfo.systemUptime<deadline {
            if query.count==order.count && order.allSatisfy({ n in
                let card=app.buttons["volume-\(n)"]
                return card.exists && card.isHittable && card.label==samples[n]
            }) { break }
            RunLoop.current.run(until:Date().addingTimeInterval(0.2))
        }
        XCTAssertEqual(app.state,.runningForeground)
        XCTAssertEqual(query.count,order.count,"Actual recent cards may not contain filler")
        let window=app.frame
        XCTAssertGreaterThan(window.height,window.width)
        let first=try wait(management);let floorButton=try wait(levels)
        let bounded=window.insetBy(dx:-0.5,dy:-0.5)
        XCTAssertTrue(bounded.contains(first.frame) && bounded.contains(floorButton.frame))
        XCTAssertLessThanOrEqual(first.frame.maxX,floorButton.frame.minX+0.5)
        if fallback { XCTAssertEqual(floorButton.frame.width,64,accuracy:1) }
        var right=floorButton.frame.maxX
        var cards:[[String:Any]]=[]
        for n in order {
            let card=try wait(app.buttons["volume-\(n)"])
            XCTAssertEqual(card.label,samples[n])
            let frame=card.frame
            XCTAssertGreaterThanOrEqual(frame.width,44)
            XCTAssertGreaterThanOrEqual(frame.height,43.9)
            if fallback { XCTAssertGreaterThanOrEqual(frame.width,47);XCTAssertLessThanOrEqual(frame.width,105) }
            XCTAssertTrue(bounded.contains(frame),"Whole actual card must be inside window, not just a label")
            XCTAssertGreaterThanOrEqual(frame.minX,right-0.5)
            right=frame.maxX
            cards.append(["sample":n,"id":card.identifier,"rect":rect(frame)])
        }
        XCTAssertEqual(Set(query.allElementsBoundByIndex.map(\.identifier)),Set(order.map{"volume-\($0)"}))
        if fallback { XCTAssertEqual(cards.count,4) }
        try marker("D01_CARDS",["stage":stage,"window":rect(window),"management":rect(first.frame),
                                "floorButton":rect(floorButton.frame),"cards":cards,"fallback":fallback])
        let shot=XCTAttachment(screenshot:XCUIScreen.main.screenshot());shot.name="D01-"+stage;shot.lifetime = .keepAlways;add(shot)
    }
    private func readAndReturn(_ n: Int) throws {
        try tap("volume-\(n)")
        let controls=try wait(app.buttons["controls"])
        XCTAssertTrue(app.staticTexts["page-1"].waitForExistence(timeout:30))
        let ink=app.staticTexts["ink-0-0"]
        XCTAssertTrue(ink.waitForExistence(timeout:15))
        XCTAssertEqual(ink.label,n==0 ? firstText : secondText)
        let value=controls.value as? String ?? ""
        XCTAssertTrue(value.contains("mode=book") && value.contains("anchor=1"))
        try marker("D01_READ",["sample":n,"page":1])
        try tap(controls);try tap("返回书架")
        XCTAssertTrue(controls.waitForNonExistence(timeout:30))
        _=try wait(management)
        try marker("D01_RETURN",["sample":n])
    }
    private func openRecents() throws {
        try tap(management)
        try tap(app.segmentedControls.buttons["最近打开"])
    }
    private func unpin(_ n: Int) throws {
        let row=app.buttons["personal-open-"+ids[n]]
        _=try wait(row)
        row.swipeLeft()
        try tap("移出最近")
        XCTAssertTrue(row.waitForNonExistence(timeout:25))
        try marker("D01_UNPIN",["sample":n])
    }
    private func closeManagement() throws {
        try tap("personal-close")
        XCTAssertTrue(app.buttons["personal-close"].waitForNonExistence(timeout:20))
        _=try wait(management)
    }
    func testPhoneFallbackFourAndActualTwoRecentNoFill() throws {
        continueAfterFailure=false
        XCUIDevice.shared.orientation = .portrait
        // Established existing fixture: one local unread upper-floor volume,
        // independent empty history key. No D01_RUN seeded prior history.
        app.launchArguments=["-shelfAudit","-hingeFeedback","-fiveRackTest","-emptyRecents"]
        app.launch()
        try tap("enter-library")
        XCTAssertTrue(app.buttons["enter-library"].waitForNonExistence(timeout:100))
        try verifyCards("fallback-ground",[0,1,2,3],fallback:true)
        try floor(1,ascend:true)
        try verifyCards("fallback-upper",[0,1,2,3],fallback:true)
        try floor(2)
        try readAndReturn(0)
        try floor(1)
        try verifyCards("one-after-mist",[0])
        // A second genuine book through the actual category entry, not
        // fallback filler or injected state.
        try tap("zone-1")
        try verifyCards("selected-river",[1])
        try readAndReturn(1)
        try verifyCards("two-after-river",[1,0])
        try readAndReturn(0)
        try verifyCards("two-after-repeat",[0,1])
        try openRecents()
        XCTAssertTrue(app.buttons["personal-open-"+ids[0]].waitForExistence(timeout:15))
        XCTAssertTrue(app.buttons["personal-open-"+ids[1]].waitForExistence(timeout:15))
        try unpin(0)
        XCTAssertTrue(app.buttons["personal-open-"+ids[1]].exists)
        try closeManagement()
        try verifyCards("one-after-unpin",[1])
        try openRecents()
        try unpin(1)
        XCTAssertTrue(app.staticTexts["还没有打开过书"].waitForExistence(timeout:15))
        try closeManagement()
        try verifyCards("fallback-after-clear",[0,1,2,3],fallback:true)
    }
}
