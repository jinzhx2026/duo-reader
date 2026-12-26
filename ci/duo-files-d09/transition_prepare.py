"""Offline draft: apply after hardened duo_files.prepare(), before XcodeGen.
No native execution here. Test requires paired recorder 03-transition-inner.
"""
from pathlib import Path

VALUE = r'''
    // Test-only passive instrumentation of the real product viewport.
    private var duoFilesTransitionValue: String {
        #if targetEnvironment(simulator)
        if ProcessInfo.processInfo.arguments.contains("-duoFilesTransitionAudit") {
            let axis = viewport.layout.spread ? (viewport.layout.stacked ? "horizontal" : "vertical") : "none"
            let angle = viewport.hinge.degrees.map { String(Int($0.rounded())) } ?? "nil"
            return ["source=\(viewport.source)", "status=\(viewport.hinge.status.rawValue)",
                    "deg=\(angle)", "size=\(Int(viewport.layout.size.width))x\(Int(viewport.layout.size.height))",
                    "axis=\(axis)", "seam=\(viewport.layout.spine)", "title=\(volume.title)"].joined(separator: " ")
        }
        #endif
        return volume.title
    }
'''
TEST = r'''
        #if targetEnvironment(simulator) && HAS_XCUI_HINGE
        // Keep the actual imported volume in the foreground; never relaunch.
        let tools = reader.buttons["owned-tools"]
        let listen = reader.buttons["listen-now"]
        let hide = named(reader.buttons, ["收起"])
        tap(hide, "transition-hide-initial-tools")
        let sentences = ["落潮时分，白鹭停在石桥尽头。", "木船绕过浅滩，驶向灯塔。"]

        func snapshot(_ open: Bool) -> [String: Any]? {
            let expectedAngle: CGFloat = open ? .pi : 0
            let expectedDegrees = open ? 180.0 : 0.0
            let width = open ? 951 : 466, height = open ? 669 : 678
            guard reader.state == .runningForeground, tools.exists, tools.isHittable, tools.isEnabled,
                  abs(nativeHinge.angle - expectedAngle) <= 0.05,
                  let value = tools.value as? String else { return nil }
            let tokens = value.split(separator: " ").map(String.init)
            let required: Set<String> = ["source=api", open ? "status=open" : "status=closed",
                "size=\(width)x\(height)", open ? "axis=vertical" : "axis=none", "title=OrbitHarbor"]
            guard required.isSubset(of: Set(tokens)), tokens.count == 7,
                  let deg = tokens.first(where: { $0.hasPrefix("deg=") }),
                  let angle = Double(deg.dropFirst(4)), abs(angle - expectedDegrees) <= 5,
                  let seamField = tokens.first(where: { $0.hasPrefix("seam=") }),
                  let seam = Double(seamField.dropFirst(5)), seam.isFinite,
                  abs(seam - (open ? Double(width) / 2 : 0)) <= 1 else { return nil }
            let actual = reader.frame
            if open {
                guard abs(min(actual.width, actual.height) - 669) <= 2,
                      abs(max(actual.width, actual.height) - 951) <= 2 else { return nil }
            } else {
                guard abs(actual.width - 466) <= 2, abs(actual.height - 678) <= 2 else { return nil }
            }
            let logical = CGRect(x: 0, y: 0, width: CGFloat(width), height: CGFloat(height))
            func rect(_ r: CGRect) -> [Double] { [Double(r.minX), Double(r.minY), Double(r.width), Double(r.height)] }
            var ink: [[String: Any]] = []
            for (i, sentence) in sentences.enumerated() {
                let query = reader.staticTexts.matching(identifier: "owned-ink-\(i)")
                let paragraph = query.firstMatch
                guard query.count == 1, paragraph.exists, !paragraph.frame.isEmpty,
                      paragraph.label == sentence, logical.contains(paragraph.frame) else { return nil }
                ink.append(["index": i, "text": paragraph.label, "frame": rect(paragraph.frame)])
            }
            return ["epoch": Date().timeIntervalSince1970, "nativeRadians": Double(nativeHinge.angle),
                    "viewport": value, "appFrame": rect(actual), "ink": ink]
        }
        func settled(_ phase: String, open: Bool) throws {
            let limit = ProcessInfo.processInfo.systemUptime + 35
            var rows: [[String: Any]] = []
            repeat {
                if let row = snapshot(open) { rows.append(row) } else { rows.removeAll() }
                if rows.count == 2 {
                    let data = try JSONSerialization.data(withJSONObject: rows, options: .sortedKeys)
                    try data.write(to: dir.appendingPathComponent("transition-" + phase + ".json"), options: .atomic)
                    mark("transition-" + phase)
                    return
                }
                RunLoop.current.run(until: Date().addingTimeInterval(0.2))
            } while ProcessInfo.processInfo.systemUptime < limit
            XCTFail("No stable actual Duo endpoint: " + phase)
            throw NSError(domain: "DuoTransition", code: 1)
        }
        func controls(_ phase: String) {
            tap(tools, "transition-" + phase + "-tools")
            ready(listen, "transition-" + phase + "-listen")
            mark("transition-" + phase + "-listen-enabled")
            tap(hide, "transition-" + phase + "-hide")
        }
        func request(_ phase: String, angle: CGFloat) throws {
            let stamp: [String: Any] = ["epoch": Date().timeIntervalSince1970,
                                       "fromRadians": Double(nativeHinge.angle),
                                       "toRadians": Double(angle)]
            let data = try JSONSerialization.data(withJSONObject: stamp, options: .sortedKeys)
            try data.write(to: dir.appendingPathComponent("transition-" + phase + "-request.json"), options: .atomic)
            mark("transition-" + phase + "-request")
            nativeHinge.angle = angle
            XCTAssertEqual(nativeHinge.angle, angle, accuracy: 0.05)
            mark("transition-" + phase + "-returned")
        }
        try settled("outer-ready", open: false)
        // Host must prove both mapped device panels, start inner recorder and
        // retain the XCTest cover recording BEFORE acknowledging this start.
        try signal("03-transition-inner", "start")
        try settled("outer-before", open: false)
        try request("unfold", angle: .pi)
        try settled("inner", open: true)
        controls("inner")
        try settled("inner-controls", open: true)
        try request("fold", angle: 0)
        try settled("outer-after", open: false)
        controls("outer")
        try settled("outer-controls", open: false)
        try signal("03-transition-inner", "end")
        try settled("outer-final", open: false)
        #else
        XCTFail("Actual Duo hinge required for transition")
        #endif
'''

def replace_once(body, old, new):
    if body.count(old) != 1:
        raise RuntimeError("Expected exactly one source anchor: " + old)
    return body.replace(old, new)


def prepare(root=Path(".")):
    shelf = root / "DuoReader/PersonalShelf.swift"
    test = root / "DuoReaderUITests/FilesRootTests.swift"
    a, b = shelf.read_text(), test.read_text()
    old = 'PaperMargin(id: "owned-tools", value: volume.title)'
    a = replace_once(a, old, 'PaperMargin(id: "owned-tools", value: duoFilesTransitionValue)')
    old = '    private var key: String { volume.storageKey + ".paragraph" }'
    a = replace_once(a, old, old + VALUE)
    b = replace_once(b, 'func testExportPickAndRead() throws {', 'func testDuoTXTTransition() throws {')
    b = replace_once(b, '        let reader = XCUIApplication()', '        let reader = XCUIApplication()\n        reader.launchArguments = ["-duoFilesTransitionAudit"]')
    old = '        try signal("02-import", "end")'
    b = replace_once(b, old, old + TEST)
    # Both files completely verified before writing either.
    shelf.write_text(a)
    test.write_text(b)


if __name__ == "__main__":
    import sys
    prepare(Path(sys.argv[1]) if len(sys.argv) == 2 else Path("."))
