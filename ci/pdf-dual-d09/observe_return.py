"""Disposable combined PDF return observer. No product behavior changes."""
import hashlib
import math
import os
from pathlib import Path
import re
import subprocess
import sys
import uuid

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"epub-return-controls"))
import observe as prior
if hashlib.sha256(Path(prior.__file__).read_bytes()).hexdigest()!="9d0c015b7e1c55a51615cd0d07e79f92884230db016744f6c9ba1544d2a01274":
    raise RuntimeError("PDF AX shared observer source drift")

LIB, SHELF = prior.LIB, prior.SHELF
TEST = "DuoReaderUITests/PDFDualRootTests.swift"
INPUT = {LIB: "60973dce9d7184ae5c2ae6fe508c18d41529a6c682fd226197f57b4b48e66fa8", SHELF: "1c8fb9ea5d63ea7a702bafbbd38866579618d8de9e4b6c0d3a384ff5717b9cb8",
         TEST: "97c8c11e9c8cc817938dd3921778eac5626c84d0ea8d5d28ababcad7aa5bf77c"}
MAX_ROWS, MAX_BYTES = 192, 128 << 10
STAGES = (r"(?:picked|opening|reading|covered|returning|returned|controls-enabled|controls-ready|"
          r"threshold-dismissed|owned-close-callback|jacket-seated|frame [A-Za-z0-9/.= +\-]+|"
          r"inner-gate [A-Za-z0-9= ]+|outer-gate [A-Za-z0-9= ]+)")

AX = r'''    // Read-only diagnostic: no hit-point query or coordinate fallback.
    private func auditReturnAX(_ app: XCUIApplication, _ phase: String) {
        print("D09 AX_PDF begin", phase, Date().timeIntervalSince1970, app.state.rawValue, app.frame)
        let query = app.buttons.matching(identifier: "personal-shelf")
        let count = query.count
        print("D09 AX_PDF count", phase, count, Date().timeIntervalSince1970)
        for i in 0..<min(count, 2) {
            let target = query.element(boundBy: i)
            if target.exists {
                print("D09 AX_PDF frame", phase, i, Date().timeIntervalSince1970,
                      target.frame, "enabled=\(target.isEnabled)")
                print("D09 AX_PDF target", String(target.debugDescription.prefix(1000)))
            }
        }
        let adjacent = app.buttons["volume-4"]
        if adjacent.exists {
            print("D09 AX_PDF adjacent", phase, Date().timeIntervalSince1970,
                  adjacent.frame, "enabled=\(adjacent.isEnabled)")
        }
        print("D09 AX_PDF end", phase, Date().timeIntervalSince1970)
    }
'''

def digest(body):
    return hashlib.sha256(body.encode()).hexdigest()

def transform(paths):
    if set(paths)!=set(INPUT):
        raise RuntimeError("PDF AX diagnostic path set drift")
    for name,value in paths.items():
        if digest(value)!=INPUT[name]:
            raise RuntimeError("PDF AX diagnostic input digest drift: "+name)
    lib,shelf,test=(paths[n] for n in (LIB,SHELF,TEST))
    replace = prior.replace_one
    # Reuse the known EPUB app-side observer, with additional capacity for
    # the four actual PDF returns. No scene-subscription argument is added.
    helper=replace(prior.HELPER,"events.count < 80",f"events.count < {MAX_ROWS}")
    lib=replace(lib,"struct LibraryView: View {",helper+"struct LibraryView: View {")
    lib=replace(lib,"    static func record(_ stage: String) {\n        #if targetEnvironment(simulator)\n        guard enabled else { return }",
        "    static func record(_ stage: String) {\n        #if targetEnvironment(simulator)\n        D09ReturnAX.milestone(stage)\n        guard enabled else { return }")
    lib=replace(lib,r'''            .onChange(of: controlsReady) { _, enabled in
                if enabled { ArchiveAudit.record("controls-enabled") }
            }''',r'''            .onChange(of: controlsReady) { _, enabled in
                #if targetEnvironment(simulator)
                D09ReturnAX.record("inner-gate ready=\(enabled) returning=\(returning != nil) reading=\(reading)")
                #endif
                if enabled { ArchiveAudit.record("controls-enabled") }
            }''')
    lib=replace(lib,r'''            .id(controlsReady)
            .accessibilityLabel("馆藏管理与导入")''',r'''            #if targetEnvironment(simulator)
            .onGeometryChange(for: CGRect.self) { $0.frame(in: .global) } action: { rect in
                D09ReturnAX.frame(rect, ready: controlsReady, returning: returning != nil, reading: reading)
            }
            #endif
            .id(controlsReady)
            .accessibilityLabel("馆藏管理与导入")''')
    shelf=replace(shelf,r'''                    .allowsHitTesting(!splash && opened == nil && opening == nil && closing == nil)
                }''',r'''                    .allowsHitTesting(!splash && opened == nil && opening == nil && closing == nil)
                    #if targetEnvironment(simulator)
                    .onChange(of: [splash, opened != nil, opening != nil, closing != nil], initial: true) { _, state in
                        D09ReturnAX.record("outer-gate splash=\(state[0]) opened=\(state[1]) opening=\(state[2]) closing=\(state[3])")
                    }
                    #endif
                }''')
    shelf=replace(shelf,r'''                            PDFVolume(volume: volume, insets: insets) {
                                guard closing == nil else { return }
                                closing = book
                            }''',r'''                            PDFVolume(volume: volume, insets: insets) {
                                guard closing == nil else { return }
                                #if targetEnvironment(simulator)
                                D09ReturnAX.record("owned-close-callback")
                                #endif
                                closing = book
                            }''')
    shelf=replace(shelf,r'''                    returning = book
                    closing = nil
                }''',r'''                    returning = book
                    closing = nil
                    #if targetEnvironment(simulator)
                    D09ReturnAX.record("jacket-seated")
                    #endif
                }''')
    old='    private func ready(_ item: XCUIElement, _ stage: String, timeout: TimeInterval = 25) {\n        XCTAssertTrue(item.waitForExistence(timeout: timeout), stage + "-exists")'
    new=AX+'    private func ready(_ item: XCUIElement, _ stage: String, timeout: TimeInterval = 25, diagnostic: (() -> Void)? = nil) {\n        XCTAssertTrue(item.waitForExistence(timeout: timeout), stage + "-exists")\n        diagnostic?()'
    test=replace(test,old,new)
    test=replace(test,"        let reader = XCUIApplication()\n",
        '        let reader = XCUIApplication()\n        reader.launchArguments.append("-d09-return-ax")\n')
    test=replace(test,'            ready(reader.buttons["personal-shelf"], "shelf-return-" + label, timeout: 60)',
        '''            ready(reader.buttons["personal-shelf"], "shelf-return-" + label, timeout: 60, diagnostic: {
                self.auditReturnAX(reader, "return-" + label)
            })''')
    return {LIB:lib,SHELF:shelf,TEST:test}

def prepare():
    outputs=transform({n:Path(n).read_text() for n in INPUT})
    for n,value in outputs.items():
        Path(n).write_text(value)
        print("D09 AX_PDF_PREP",n,digest(value),flush=True)

def parse_audit(raw):
    if not 0<len(raw)<=MAX_BYTES:
        raise RuntimeError("PDF AX audit size")
    rows=raw.decode("utf-8").splitlines()
    if not 0<len(rows)<=MAX_ROWS:
        raise RuntimeError("PDF AX audit row count")
    pid=None
    last=-1.
    previous_epoch=-1.
    for line in rows:
        fields=line.split("\t")
        if len(fields)!=4 or not fields[0].isdigit():
            raise RuntimeError("PDF AX audit row shape")
        p,up,ep,stage=fields
        if pid is None: pid=p
        uptime,epoch=float(up),float(ep)
        if p!=pid or not math.isfinite(uptime) or not math.isfinite(epoch) or uptime<last or epoch<previous_epoch:
            raise RuntimeError("PDF AX audit process/clock drift")
        if re.fullmatch(STAGES,stage) is None:
            raise RuntimeError("PDF AX audit stage drift")
        last,previous_epoch=uptime,epoch
    return rows

def collect():
    sys.path.insert(0,str(Path("ci/d09").resolve()))
    import d09
    udid=str(uuid.UUID(os.environ["PHONE_UDID"])).casefold()
    location=subprocess.check_output(["xcrun","simctl","get_app_container",os.environ["PHONE_UDID"],
            "com.jin.duoreader","data"],text=True,timeout=40).strip()
    data=Path(location)
    if not data.is_absolute() or ("/devices/"+udid+"/data/") not in location.casefold():
        raise RuntimeError("unexpected PDF AX app container")
    rows=parse_audit(d09.evidence_file(data/"tmp/d09-return-ax.tsv",MAX_BYTES))
    print("D09 AX_PDF_APP_BEGIN",len(rows),flush=True)
    for row in rows: print("D09 AX_PDF_APP",row,flush=True)
    print("D09 AX_PDF_APP_END",flush=True)
    if len(rows)==MAX_ROWS: print("D09 AX_PDF_APP_BOUND_REACHED",flush=True)

if __name__=="__main__":
    {"prepare":prepare,"collect":collect}[sys.argv[1]]()
