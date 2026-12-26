"""Exact F04 one-case checkpoint diagnostic preparation, no native invocation."""
import hashlib,importlib.util,json,os,re,subprocess as sp,sys
from pathlib import Path
BASE='cc930b71904155f7fe9fb2c60573dd73c1092b97'
SOURCE='ci/f04-native-35-draft/prepare.py';SOURCE_SHA='63c9a9816c3d9e5ed0533602d5c364b442b16f0b43061eb4e7ff485cf2ad8b19'
CASE='DuoReaderUITests/DecisionFailClosedTests/testUnreadableDecisionHidesManualGroup';TEST='DuoReaderUITests/DecisionFailClosedTests.swift'
STAGES=('baseline','malformed-before','malformed-after','duplicate-before','duplicate-after','restored','final')
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def once(s,a,b):need(s.count(a)==1,'checkpoint anchor drift');return s.replace(a,b,1)
def module(repo):
 p=repo/SOURCE;need(p.resolve()==p and p.is_file() and sha(p.read_bytes())==SOURCE_SHA,'reviewed F04 preparation drift')
 need(sha(sp.check_output(['git','-C',str(repo),'show','HEAD:'+SOURCE]))==SOURCE_SHA,'tracked F04 preparation drift')
 spec=importlib.util.spec_from_file_location('exact_f04_prepare',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def checkpoint_source(raw):
 s=raw.decode();need(sha(raw)=='0a487e242471132fcda469311f779d15ba1208e806ab6ee5ea67a3b4c7331358','exact F04 test input')
 s=once(s,'@MainActor func testUnreadableDecisionHidesManualGroup() {','@MainActor func testUnreadableDecisionHidesManualGroup() throws {')
 a='''        continueAfterFailure = false
        let app=XCUIApplication(); launch(app, seed: true, fault: true); selectAlias(app)'''
 b='''        continueAfterFailure = false
        XCUIDevice.shared.orientation = .portrait
        let folder = FileManager.default.urls(for: .documentDirectory, in: .userDomainMask)[0]
            .appendingPathComponent("f04-native-" + UUID().uuidString, isDirectory: true)
        try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: false)
        func checkpoint(_ name: String) throws {
            let nonce = UUID().uuidString
            let req = folder.appendingPathComponent(name + ".request")
            let ack = folder.appendingPathComponent(name + ".ack")
            XCTAssertFalse(FileManager.default.fileExists(atPath: req.path))
            XCTAssertFalse(FileManager.default.fileExists(atPath: ack.path))
            let stamp = Date().timeIntervalSince1970
            try JSONSerialization.data(withJSONObject: ["name": name, "nonce": nonce, "time": String(stamp)], options: .sortedKeys).write(to: req, options: .atomic)
            let end = ProcessInfo.processInfo.systemUptime + 75
            while !FileManager.default.fileExists(atPath: ack.path) && ProcessInfo.processInfo.systemUptime < end {
                RunLoop.current.run(until: Date().addingTimeInterval(0.2))
            }
            guard FileManager.default.fileExists(atPath: ack.path) else { throw NSError(domain: "F04NativeHostRequired", code: 1) }
            XCTAssertEqual(try String(contentsOf: ack, encoding: .utf8), nonce)
        }
        let app=XCUIApplication(); launch(app, seed: true, fault: true); selectAlias(app)'''
 s=once(s,a,b)
 s=once(s,'        tap(app,"group-apply");choose(app,"归并显示")\n        for fault', '        tap(app,"group-apply");choose(app,"归并显示")\n        XCTAssertTrue(app.staticTexts["manual-group-0"].waitForExistence(timeout:15))\n        try checkpoint("baseline")\n        for fault')
 s=once(s,'            XCTAssertTrue(group.waitForExistence(timeout:15)); tap(app,fault)','            XCTAssertTrue(group.waitForExistence(timeout:15)); tap(app,fault)\n            let stage = fault == "fixture-decision-malformed" ? "malformed" : "duplicate"\n            try checkpoint(stage + "-before")')
 s=once(s,'            XCTAssertFalse(app.buttons["decision-revoke"].exists)','            XCTAssertFalse(app.buttons["decision-revoke"].exists)\n            try checkpoint(stage + "-after")')
 # Only first test: preserve separate historical interrupted test untouched.
 a='''        tap(app,"group-undo");choose(app,"撤销分组")
        XCTAssertTrue(app.buttons["group-apply"].waitForExistence(timeout:15));XCTAssertTrue(app.buttons["decision-revoke"].exists)
        app.terminate(); XCTAssertTrue(app.wait(for: .notRunning, timeout: 15))'''
 need(s.count(a)==2,'exact case end anchor');s=s.replace(a,a.replace('        app.terminate();','        try checkpoint("restored")\n        app.terminate();'),1)
 a='''        XCTAssertTrue(app.staticTexts["citation-unchanged"].waitForExistence(timeout: 30), app.debugDescription)
        app.terminate()''';need(s.count(a)==2,'actual final verification anchor');s=s.replace(a,a.replace('        app.terminate()','        try checkpoint("final")\n        app.terminate()'),1)
 return s.encode()
def prepare(repo,out):
 repo=Path(repo).resolve();out=Path(out).resolve();sp.check_output(['git','-C',str(repo),'merge-base','--is-ancestor',BASE,'HEAD']);m=module(repo).prepare(repo,out)
 p=out/TEST;raw=p.read_bytes();new=checkpoint_source(raw);p.write_bytes(new);p.chmod(0o644)
 m['sourceSHA256'][TEST]=sha(new);m['checkpointTestPreSHA256']=sha(raw);m['checkpointTestPostSHA256']=sha(new);m['case']=CASE;m['stages']=list(STAGES);m['scope']='actual F04 negative-case diagnostic only'
 (out/'source-manifest.json').write_text(json.dumps(m,sort_keys=True,separators=(',',':')))
 return m
