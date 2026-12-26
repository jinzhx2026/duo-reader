"""Exact distinct #410 interrupted suggestion source, no native launch."""
import hashlib,importlib.util,json,subprocess as sp
from pathlib import Path
SOURCE='ci/f04-native-35-draft/prepare.py';SOURCE_SHA='63c9a9816c3d9e5ed0533602d5c364b442b16f0b43061eb4e7ff485cf2ad8b19'
FREEZE='cc930b71904155f7fe9fb2c60573dd73c1092b97';TEST='DuoReaderUITests/DecisionFailClosedTests.swift';PRE='0a487e242471132fcda469311f779d15ba1208e806ab6ee5ea67a3b4c7331358';POST='e6a277ca6c85da573dbf2c03f899806df2d9e29961c10ff7f95b96a985f142aa'
CASE='DuoReaderUITests/DecisionFailClosedTests/testInterruptedSuggestionSheetReopen';STAGES=('grouped','list-open','interrupted','reopened','ungrouped','final')
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def once(s,a,b):need(s.count(a)==1,'exact #410 checkpoint anchor');return s.replace(a,b,1)
def module(repo):
    repo=Path(repo).resolve();p=repo/SOURCE;raw=p.read_bytes();need(p.resolve()==p and sha(raw)==SOURCE_SHA and sp.check_output(['git','-C',str(repo),'show','HEAD:'+SOURCE])==raw,'exact shared final35 source')
    spec=importlib.util.spec_from_file_location('f04_interrupt_shared_prepare',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def transform(raw):
    need(sha(raw)==PRE,'exact uninstrumented shared F04 source');text=raw.decode();start='    @MainActor func testInterruptedSuggestionSheetReopen() {';need(text.count(start)==1,'exact interrupted method')
    head,tail=text.split(start,1);tail='    @MainActor func testInterruptedSuggestionSheetReopen() throws {'+tail
    prefix='''        continueAfterFailure = false
        let app=XCUIApplication();launch(app,seed:true,fault:false); selectAlias(app)'''
    prefix_new='''        continueAfterFailure = false
        XCUIDevice.shared.orientation = .portrait
        let folder = FileManager.default.urls(for: .documentDirectory, in: .userDomainMask)[0]
            .appendingPathComponent("f04-interrupt-" + UUID().uuidString, isDirectory: true)
        try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: false)
        func checkpoint(_ name: String) throws {
            let nonce = UUID().uuidString
            let req = folder.appendingPathComponent(name + ".request")
            let ack = folder.appendingPathComponent(name + ".ack")
            XCTAssertFalse(FileManager.default.fileExists(atPath: req.path))
            XCTAssertFalse(FileManager.default.fileExists(atPath: ack.path))
            let stamp = Date().timeIntervalSince1970
            try JSONSerialization.data(withJSONObject: ["name": name, "nonce": nonce, "time": String(stamp)], options: .sortedKeys).write(to: req, options: .atomic)
            print("F04_INTERRUPT_STAGE", name, stamp)
            let end = ProcessInfo.processInfo.systemUptime + 75
            while !FileManager.default.fileExists(atPath: ack.path) && ProcessInfo.processInfo.systemUptime < end {
                RunLoop.current.run(until: Date().addingTimeInterval(0.2))
            }
            guard FileManager.default.fileExists(atPath: ack.path) else { throw NSError(domain: "F04InterruptHostRequired", code: 1) }
            XCTAssertEqual(try String(contentsOf: ack, encoding: .utf8), nonce)
        }
        func mark(_ name: String) { print("F04_INTERRUPT_ACTION", name, Date().timeIntervalSince1970) }
        let app=XCUIApplication();launch(app,seed:true,fault:false); selectAlias(app)'''
    tail=once(tail,prefix,prefix_new)
    tail=once(tail,'        XCTAssertTrue(app.staticTexts["manual-group-0"].waitForExistence(timeout:15))\n        tap(app,"citation-back")','        XCTAssertTrue(app.staticTexts["manual-group-0"].waitForExistence(timeout:15))\n        try checkpoint("grouped")\n        tap(app,"citation-back")')
    tail=once(tail,'        app.terminate();XCTAssertTrue(app.wait(for:.notRunning,timeout:15))\n        launch(app,seed:false,fault:false);selectAlias(app)','        try checkpoint("list-open")\n        mark("terminate")\n        app.terminate();XCTAssertTrue(app.wait(for:.notRunning,timeout:15))\n        mark("not-running")\n        try checkpoint("interrupted")\n        mark("relaunch")\n        launch(app,seed:false,fault:false);selectAlias(app)')
    tail=once(tail,'        XCTAssertTrue(app.staticTexts["manual-group-0"].waitForExistence(timeout:15));XCTAssertTrue(app.buttons["group-undo"].exists)\n        tap(app,"group-undo")','        XCTAssertTrue(app.staticTexts["manual-group-0"].waitForExistence(timeout:15));XCTAssertTrue(app.buttons["group-undo"].exists)\n        try checkpoint("reopened")\n        tap(app,"group-undo")')
    tail=once(tail,'        app.terminate(); XCTAssertTrue(app.wait(for: .notRunning, timeout: 15))','        try checkpoint("ungrouped")\n        app.terminate(); XCTAssertTrue(app.wait(for: .notRunning, timeout: 15))')
    tail=once(tail,'        XCTAssertTrue(app.staticTexts["citation-unchanged"].waitForExistence(timeout: 30), app.debugDescription)\n        app.terminate()','        XCTAssertTrue(app.staticTexts["citation-unchanged"].waitForExistence(timeout: 30), app.debugDescription)\n        try checkpoint("final")\n        app.terminate()')
    need('fixture-decision-malformed' not in tail and 'fault:true' not in tail and tail.count('try checkpoint(')==6,'distinct no-fault #410 route')
    return (head+tail).encode()
def prepare(repo,out):
    repo=Path(repo).resolve();out=Path(out).resolve();sp.check_output(['git','-C',str(repo),'merge-base','--is-ancestor',FREEZE,'HEAD'])
    manifest=module(repo).prepare(repo,out);p=out/TEST;raw=p.read_bytes();new=transform(raw);need(sha(new)==POST,'exact interrupted fixture postimage')
    p.write_bytes(new);p.chmod(0o644);manifest['sourceSHA256'][TEST]=sha(new);manifest.update(checkpointTestPreSHA256=sha(raw),checkpointTestPostSHA256=sha(new),case=CASE,stages=list(STAGES),scope='actual F04 direct interrupted suggestion diagnostic only')
    (out/'source-manifest.json').write_text(json.dumps(manifest,sort_keys=True,separators=(',',':')))
    return manifest
