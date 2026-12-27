"""Exact distinct nine-checkpoint native UI test source, no native invocation."""
import hashlib,importlib.util,json,subprocess as sp,types
from pathlib import Path
SOURCE='ci/f05-direct-topic-ui-draft/prepare.py';SOURCE_SHA='8630488e40a6b0d8638ed468009de50bf83420b9bdfa893587a0da8b347b63e4'
FREEZE='e8dfde6bf21f73a98031a93ffd0305e3948d333e';TEST='DuoReaderUITests/F05DirectTopicTests.swift';PRE='b410ba7b58b61320e23721a03dd47e5991176127f95f63302f645f66e0332b7b';POST='2834fef4cd1d7879e17d598d3841f9033c896e2db3744baa7acc1ced3f62c3df'
CASE='DuoReaderUITests/F05DirectTopicTests/testDirectSourceChooser'
STAGES=('baseline','south-direct','north-cancel','stale-south','restored-south','child-north','parent-south','global-return','restart')
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def once(s,a,b):need(s.count(a)==1,'exact F05 checkpoint anchor '+a[:50]);return s.replace(a,b)
def ui(repo):
    repo=Path(repo).resolve();p=repo/SOURCE;raw=p.read_bytes();need(p.resolve()==p and sha(raw)==SOURCE_SHA and sp.check_output(['git','-C',str(repo),'show','HEAD:'+SOURCE])==raw,'exact frozen F05 UI source')
    spec=importlib.util.spec_from_file_location('f05_ui_exact',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def module(repo):
    m=ui(repo)
    def command_plan(build,udid,case,result):
        need(case==CASE,'exact direct source case');return m.command_plan(build,udid,result)
    return types.SimpleNamespace(command_plan=command_plan)
def transform(raw):
    need(sha(raw)==PRE,'exact prepared F05 UI source');s=raw.decode()
    a='        let app = XCUIApplication()\n';b='''        let folder = FileManager.default.urls(for: .documentDirectory, in: .userDomainMask)[0]
            .appendingPathComponent("f05-direct-" + UUID().uuidString, isDirectory: true)
        try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: false)
        func checkpoint(_ name: String) throws {
            let nonce = UUID().uuidString
            let req = folder.appendingPathComponent(name + ".request")
            let ack = folder.appendingPathComponent(name + ".ack")
            XCTAssertFalse(FileManager.default.fileExists(atPath: req.path))
            XCTAssertFalse(FileManager.default.fileExists(atPath: ack.path))
            let stamp = Date().timeIntervalSince1970
            try JSONSerialization.data(withJSONObject: ["name": name, "nonce": nonce, "time": String(stamp)], options: .sortedKeys).write(to: req, options: .atomic)
            print("F05_DIRECT_STAGE", name, stamp)
            let end = ProcessInfo.processInfo.systemUptime + 75
            while !FileManager.default.fileExists(atPath: ack.path) && ProcessInfo.processInfo.systemUptime < end {
                RunLoop.current.run(until: Date().addingTimeInterval(0.2))
            }
            guard FileManager.default.fileExists(atPath: ack.path) else { throw NSError(domain: "F05DirectHostRequired", code: 1) }
            XCTAssertEqual(try String(contentsOf: ack, encoding: .utf8), nonce)
        }
        let app = XCUIApplication()
'''
    s=once(s,a,b)
    for a,b in (
        ('        tap("tree-entry-" + root)\n        expect(root, original)','        tap("tree-entry-" + root)\n        expect(root, original)\n        try checkpoint("baseline")'),
        ('        choose(south)\n        expect(root, southQuote)\n        choose(north)','        choose(south)\n        expect(root, southQuote)\n        try checkpoint("south-direct")\n        choose(north)'),
        ('        tap("atlas-topic-sources-close")\n        XCTAssertTrue(app.navigationBars["选择主题出处"].waitForNonExistence(timeout: 12))\n        expect(root, northQuote)','        tap("atlas-topic-sources-close")\n        XCTAssertTrue(app.navigationBars["选择主题出处"].waitForNonExistence(timeout: 12))\n        expect(root, northQuote)\n        try checkpoint("north-cancel")'),
        ('        XCTAssertFalse(app.buttons["source-1"].exists || app.buttons["write-1"].exists)\n        tap("f05-topic-fixture-restore")','        XCTAssertFalse(app.buttons["source-1"].exists || app.buttons["write-1"].exists)\n        try checkpoint("stale-south")\n        tap("f05-topic-fixture-restore")'),
        ('        // Same currently selected address must actively recheck after restore.\n        choose(south)\n        expect(root, southQuote)','        // Same currently selected address must actively recheck after restore.\n        choose(south)\n        expect(root, southQuote)\n        try checkpoint("restored-south")'),
        ('        choose(north)\n        expect(related, northQuote)\n        tap("atlas-focus-back")','        choose(north)\n        expect(related, northQuote)\n        try checkpoint("child-north")\n        tap("atlas-focus-back")'),
        ('        expect(root, southQuote)\n        tap("atlas-focus-back")\n        expect(root, original)','        expect(root, southQuote)\n        try checkpoint("parent-south")\n        tap("atlas-focus-back")\n        expect(root, original)'),
        ('        XCTAssertFalse(app.buttons["atlas-focus-back"].exists)\n        tap("atlas-close")','        XCTAssertFalse(app.buttons["atlas-focus-back"].exists)\n        try checkpoint("global-return")\n        tap("atlas-close")'),
        ('        XCTAssertTrue(app.staticTexts["f05-direct-progress-verified"].waitForExistence(timeout: 25))\n        app.terminate()','        XCTAssertTrue(app.staticTexts["f05-direct-progress-verified"].waitForExistence(timeout: 25))\n        try checkpoint("restart")\n        app.terminate()')):
        s=once(s,a,b)
    need(s.count('try checkpoint(')==len(STAGES),'exact nine checkpoints');return s.encode()
def prepare(repo,out):
    repo,out=map(lambda x:Path(x).resolve(),(repo,out));sp.check_output(['git','-C',str(repo),'merge-base','--is-ancestor',FREEZE,'HEAD'])
    m=ui(repo).prepare(repo,out);p=out/TEST;raw=p.read_bytes();new=transform(raw);need(sha(new)==POST,'exact F05 checkpoint postimage');p.write_bytes(new);p.chmod(0o644)
    m['sourceSHA256'][TEST]=sha(new);m['diagnosticDelta'][TEST]=sha(new);m.update(checkpointStages=list(STAGES),checkpointTestPreSHA256=sha(raw),checkpointTestPostSHA256=sha(new),scope='actual seeded F05 direct chooser native checkpoint diagnostic')
    (out/'source-manifest.json').write_text(json.dumps(m,sort_keys=True,separators=(',',':')))
    return m
