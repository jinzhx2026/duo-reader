"""Diagnostic-only, after prepare-resume; no product behavior or acceptance changes."""
import hashlib
import math
import os
from pathlib import Path
import re
import subprocess
import sys
import uuid

LIB = "DuoReader/LibraryView.swift"
SHELF = "DuoReader/ShelfView.swift"
TEST = "DuoReaderUITests/EPUBRootTests.swift"
PRE = {
    LIB: "ef38ab7638927050b63436d6db3207f5f66e6d17d084df5bd2dbd55a9a760869",
    SHELF: "1c8fb9ea5d63ea7a702bafbbd38866579618d8de9e4b6c0d3a384ff5717b9cb8",
    TEST: "08974b677712118207f285e2422f404f49163a6e60657a7f94d8cfc3346ce3ed",
}
ARG = "-d09-return-ax"

def replace_one(text, old, new):
    if text.count(old) != 1:
        raise RuntimeError("diagnostic source drift: " + repr(old))
    return text.replace(old, new)

HELPER = r'''// Disposable diagnostic: dedicated flag, no -shelfAudit scene probes.
#if targetEnvironment(simulator)
@MainActor
enum D09ReturnAX {
    private static let enabled = ProcessInfo.processInfo.arguments.contains("-d09-return-ax")
    private static var events: [String] = []
    private static var cycle = 0
    private static var samples: [String: Int] = [:]
    private static var lastFrames: [String: CGRect] = [:]

    static func record(_ stage: String) {
        guard enabled, events.count < 80 else { return }
        let p = ProcessInfo.processInfo
        events.append("\(p.processIdentifier)\t\(p.systemUptime)\t\(Date().timeIntervalSince1970)\t\(stage)")
        let url = FileManager.default.temporaryDirectory.appendingPathComponent("d09-return-ax.tsv")
        try? events.joined(separator: "\n").write(to: url, atomically: true, encoding: .utf8)
    }

    static func milestone(_ stage: String) {
        guard enabled else { return }
        if stage == "returning" { cycle += 1 }
        if ["picked", "opening", "reading", "covered", "returning", "returned",
            "controls-enabled", "controls-ready", "threshold-dismissed"].contains(stage) {
            record(stage)
        }
    }

    static func frame(_ rect: CGRect, ready: Bool, returning: Bool, reading: Bool) {
        guard enabled else { return }
        let key = "\(cycle)/\(ready)/\(returning)/\(reading)"
        guard samples[key, default: 0] < 4, lastFrames[key] != rect else { return }
        samples[key, default: 0] += 1
        lastFrames[key] = rect
        record("frame cycle=\(cycle) ready=\(ready) returning=\(returning) reading=\(reading) x=\(rect.origin.x) y=\(rect.origin.y) w=\(rect.width) h=\(rect.height)")
    }
}
#endif

'''

AX = r'''    // Read-only snapshot. Do not query isHittable here; the original
    // ready() below remains responsible for the real system hit test.
    private func auditReturnAX(_ app: XCUIApplication, _ phase: String) {
        print("D09 AX_XC begin", phase, Date().timeIntervalSince1970, app.state.rawValue, app.frame)
        for id in ["personal-shelf", "volume-0", "volume-4", "hall-levels", "library-settings", "owned-close"] {
            let query = app.buttons.matching(identifier: id)
            let n = query.count
            print("D09 AX_XC count", phase, id, n, Date().timeIntervalSince1970)
            for i in 0..<min(n, 2) {
                let element = query.element(boundBy: i)
                if element.exists {
                    print("D09 AX_XC frame", phase, id, i, Date().timeIntervalSince1970,
                          element.frame, "enabled=\(element.isEnabled)")
                    if id == "personal-shelf" {
                        print("D09 AX_XC target", String(element.debugDescription.prefix(1000)))
                    }
                }
            }
        }
        if phase == "return-exists" {
            print("D09 AX_XC tree", String(app.debugDescription.prefix(8000)))
        }
        print("D09 AX_XC end", phase, Date().timeIntervalSince1970)
    }
'''

def transform(paths):
    if set(paths) != set(PRE):
        raise RuntimeError("diagnostic path set drift")
    for name, text in paths.items():
        if hashlib.sha256(text.encode()).hexdigest() != PRE[name]:
            raise RuntimeError("diagnostic input digest drift: " + name)
    library, shelf, test = (paths[name] for name in (LIB,SHELF,TEST))
    library = replace_one(library, "struct LibraryView: View {", HELPER + "struct LibraryView: View {")
    library = replace_one(library, "    static func record(_ stage: String) {\n        #if targetEnvironment(simulator)\n        guard enabled else { return }",
        "    static func record(_ stage: String) {\n        #if targetEnvironment(simulator)\n        D09ReturnAX.milestone(stage)\n        guard enabled else { return }")
    library = replace_one(library, r'''            .onChange(of: controlsReady) { _, enabled in
                if enabled { ArchiveAudit.record("controls-enabled") }
            }''', r'''            .onChange(of: controlsReady) { _, enabled in
                #if targetEnvironment(simulator)
                D09ReturnAX.record("inner-gate ready=\(enabled) returning=\(returning != nil) reading=\(reading)")
                #endif
                if enabled { ArchiveAudit.record("controls-enabled") }
            }''')
    library = replace_one(library, r'''            .id(controlsReady)
            .accessibilityLabel("馆藏管理与导入")''', r'''            #if targetEnvironment(simulator)
            .onGeometryChange(for: CGRect.self) { $0.frame(in: .global) } action: { rect in
                D09ReturnAX.frame(rect, ready: controlsReady, returning: returning != nil, reading: reading)
            }
            #endif
            .id(controlsReady)
            .accessibilityLabel("馆藏管理与导入")''')
    shelf = replace_one(shelf, r'''                    .allowsHitTesting(!splash && opened == nil && opening == nil && closing == nil)
                }''', r'''                    .allowsHitTesting(!splash && opened == nil && opening == nil && closing == nil)
                    #if targetEnvironment(simulator)
                    .onChange(of: [splash, opened != nil, opening != nil, closing != nil], initial: true) { _, state in
                        D09ReturnAX.record("outer-gate splash=\(state[0]) opened=\(state[1]) opening=\(state[2]) closing=\(state[3])")
                    }
                    #endif
                }''')
    shelf = replace_one(shelf, r'''                            VolumeText(close: {
                                guard closing == nil else { return }
                                closing = book
                            },''', r'''                            VolumeText(close: {
                                guard closing == nil else { return }
                                #if targetEnvironment(simulator)
                                D09ReturnAX.record("owned-close-callback")
                                #endif
                                closing = book
                            },''')
    shelf = replace_one(shelf, r'''                    returning = book
                    closing = nil
                }''', r'''                    returning = book
                    closing = nil
                    #if targetEnvironment(simulator)
                    D09ReturnAX.record("jacket-seated")
                    #endif
                }''')
    old = "    private func ready(_ item: XCUIElement, _ stage: String, timeout: TimeInterval = 25) {\n        XCTAssertTrue(item.waitForExistence(timeout: timeout), stage)"
    new = AX + "    private func ready(_ item: XCUIElement, _ stage: String, timeout: TimeInterval = 25, diagnostic: (() -> Void)? = nil) {\n        XCTAssertTrue(item.waitForExistence(timeout: timeout), stage)\n        diagnostic?()"
    test = replace_one(test, old, new)
    test = replace_one(test, "        let reader = XCUIApplication()\n", f'        let reader = XCUIApplication()\n        reader.launchArguments.append("{ARG}")\n')
    test = replace_one(test, '        tap(reader.buttons["personal-shelf"], "inventory")', '        auditReturnAX(reader, "entry-existing-control")\n        tap(reader.buttons["personal-shelf"], "inventory")')
    test = replace_one(test, '        ready(reader.buttons["personal-shelf"], "epub-return-shelf", timeout: 60)',
        '''        auditReturnAX(reader, "after-close-tap")
        ready(reader.buttons["personal-shelf"], "epub-return-shelf", timeout: 60, diagnostic: {
            self.auditReturnAX(reader, "return-exists")
        })''')
    return {LIB:library,SHELF:shelf,TEST:test}

def prepare():
    outputs = transform({name: Path(name).read_text() for name in PRE})
    for name, value in outputs.items():
        Path(name).write_text(value)
        print("D09 AX_PREP",name,hashlib.sha256(value.encode()).hexdigest())

def parse_audit(raw):
    if not 0 < len(raw) <= 64 << 10:
        raise RuntimeError("AX audit size")
    rows=raw.decode("utf-8").splitlines()
    if not 0 < len(rows) <= 80:
        raise RuntimeError("AX audit row count")
    last = -1.0
    pid = None
    for line in rows:
        fields=line.split("\t")
        if len(fields)!=4 or not fields[0].isdigit():
            raise RuntimeError("AX audit row shape")
        p, uptime, epoch, stage=fields
        if pid is None:
            pid=p
        up, ep=float(uptime),float(epoch)
        if p!=pid or not math.isfinite(up) or not math.isfinite(ep) or up < last:
            raise RuntimeError("AX audit clock or process drift")
        last=up
        if not re.fullmatch(r"(?:picked|opening|reading|covered|returning|returned|controls-enabled|controls-ready|threshold-dismissed|owned-close-callback|jacket-seated|frame [A-Za-z0-9/.= +\-]+|inner-gate [A-Za-z0-9= ]+|outer-gate [A-Za-z0-9= ]+)",stage):
            raise RuntimeError("AX audit stage drift")
    return rows

def collect():
    sys.path.insert(0,str(Path("ci/d09").resolve()))
    import d09
    udid=str(uuid.UUID(os.environ["PHONE_UDID"])).casefold()
    location=subprocess.check_output(["xcrun","simctl","get_app_container",os.environ["PHONE_UDID"],"com.jin.duoreader","data"],text=True,timeout=40).strip()
    data=Path(location)
    if not data.is_absolute() or ("/devices/"+udid+"/data/") not in location.casefold():
        raise RuntimeError("unexpected AX app container")
    rows=parse_audit(d09.evidence_file(data/"tmp/d09-return-ax.tsv",64<<10))
    print("D09 AX_APP_BEGIN",len(rows),flush=True)
    for row in rows:
        print("D09 AX_APP",row,flush=True)
    print("D09 AX_APP_END",flush=True)

if __name__=="__main__":
    {"prepare":prepare, "collect":collect}[sys.argv[1]]()
