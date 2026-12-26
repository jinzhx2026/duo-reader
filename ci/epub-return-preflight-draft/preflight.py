"""Disposable EPUB stage-aware UI verification and exact decoder preflight.

No product edits except pre-existing reviewed resume candidate and markers,
no independent return AX observer, no shared runner changes.
"""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess as sp
import sys
import tempfile

DRAFT=Path("ci/epub-return-preflight-draft")
HELPER=Path("ci/cancel-decoder-preflight-draft/decoder.py")
HELPER_SHA="26c1b18067d9bb72f3fa4eaa1dc3d3bdd673bfe46a064f497d9d41b0d081c710"
RUNNER=Path("ci/epub-d09/run.sh")
RUNNER_PRE="d9497e74290ebc9b9c1333a517860d7c74f29485f86437a4b044951692de519b"
RUNNER_POST="bd1d389b4786447ab03892a37301b226e744570087ef9acad03cccd8ffab17c3"
TEST=Path("DuoReaderUITests/EPUBRootTests.swift")
TEST_PRE="08974b677712118207f285e2422f404f49163a6e60657a7f94d8cfc3346ce3ed"
TEST_POST="9cc47ed5e9b15e4e256e4baf7744b1a8ab11b17b73cf8a4c80f4ad14feca26ef"
CASE="DuoReaderUITests/EPUBRootTests/testExportEPUBSpineAndReopen"
SOURCE_SHA="8f5b78022a338e8f4774bee75a1827bf6bdd85c53449036411cdab8720c30ae5"

def sha(b): return hashlib.sha256(b).hexdigest()
def require(ok,why):
    if not ok: raise RuntimeError(why)
def replace(s,old,new):
    require(s.count(old)==1,"exact preflight transform anchor drift")
    return s.replace(old,new)
def decoder_helper(root=Path.cwd()):
    path=root/HELPER
    require(path.is_file() and not path.is_symlink(),"missing regular reviewed decoder helper")
    raw=path.read_bytes()
    require(sha(raw)==HELPER_SHA,"reviewed cancellation decoder helper drift")
    spec=importlib.util.spec_from_file_location("reviewed_decoder_preflight",path)
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    require(mod.SOURCE_SHA==SOURCE_SHA and mod.COMPILE_TIMEOUT==300 and mod.DECODE_TIMEOUT==420,
            "reviewed preflight compiler/decode contract drift")
    return mod

STAGE=r'''    // Readiness of the actual shelf, not merely a stale management AX node.
    // One bounded budget; no sleeps, coordinates, or premature hit-point query.
    private func returnStage(_ app: XCUIApplication, timeout: TimeInterval = 60) -> TimeInterval {
        let deadline = ProcessInfo.processInfo.systemUptime + timeout
        func remaining() -> TimeInterval {
            max(0, deadline - ProcessInfo.processInfo.systemUptime)
        }
        let close = app.buttons["owned-close"]
        let ink = app.staticTexts["owned-ink-15"]
        XCTAssertTrue(close.waitForNonExistence(timeout: remaining()), "epub-return-reader-close")
        XCTAssertTrue(ink.waitForNonExistence(timeout: remaining()), "epub-return-reader-ink")
        let recent = app.buttons.matching(NSPredicate(
            format: "identifier BEGINSWITH %@ AND label == %@", "volume-", "潮汐回声"))
        let levels = app.buttons.matching(identifier: "hall-levels")
        let shelf = app.buttons.matching(identifier: "personal-shelf")
        // Both independent shelf controls appeared in the completed native return.
        XCTAssertTrue(recent.firstMatch.waitForExistence(timeout: remaining()), "epub-return-recent")
        XCTAssertTrue(levels.firstMatch.waitForExistence(timeout: remaining()), "epub-return-levels")
        XCTAssertTrue(shelf.firstMatch.waitForExistence(timeout: remaining()), "epub-return-management")
        XCTAssertEqual(app.state, .runningForeground)
        XCTAssertFalse(close.exists)
        XCTAssertFalse(ink.exists)
        XCTAssertFalse(app.buttons["personal-close"].exists)
        XCTAssertEqual(recent.count, 1)
        XCTAssertEqual(levels.count, 1)
        XCTAssertEqual(shelf.count, 1)
        XCTAssertTrue(recent.firstMatch.wait(for: \.isEnabled, toEqual: true, timeout: remaining()), "epub-return-recent-enabled")
        XCTAssertTrue(levels.firstMatch.wait(for: \.isEnabled, toEqual: true, timeout: remaining()), "epub-return-levels-enabled")
        XCTAssertTrue(shelf.firstMatch.wait(for: \.isEnabled, toEqual: true, timeout: remaining()), "epub-return-management-enabled")
        let bounds = shelf.firstMatch.frame
        XCTAssertFalse(bounds.isEmpty)
        XCTAssertFalse(bounds.isInfinite)
        XCTAssertTrue(app.frame.contains(bounds), "epub-return-management-frame")
        XCTAssertGreaterThan(remaining(), 0, "epub-return-stage-deadline")
        mark("epub-return-stage-ready")
        return remaining()
    }

'''
def transform_test(raw):
    require(sha(raw)==TEST_PRE,"EPUB original test drift")
    text=raw.decode()
    text=replace(text,"    func testExportEPUBSpineAndReopen() throws {\n",
                 STAGE+"    func testExportEPUBSpineAndReopen() throws {\n")
    text=replace(text,'        ready(reader.buttons["personal-shelf"], "epub-return-shelf", timeout: 60)',
        '''        let returnRemaining = returnStage(reader)
        ready(reader.buttons["personal-shelf"], "epub-return-shelf", timeout: returnRemaining)''')
    out=text.encode()
    require(sha(out)==TEST_POST,"EPUB stage test postimage drift")
    return out

def transform_runner(raw):
    require(sha(raw)==RUNNER_PRE,"shared EPUB runner drift")
    text=raw.decode()
    # Add stage only after original prepared copied XCTest; no AX observer.
    text=replace(text, '  python3 -I -B ci/epub-d09/epub_d09.py capture-hevc\nfi\n',
        '  python3 -I -B ci/epub-d09/epub_d09.py capture-hevc\n'
        '  python3 -I -B ci/epub-return-preflight-draft/preflight.py prepare-test\nfi\n')
    text=replace(text,'PHONE_UDID=$(python3 -B ci/record_phone_layout.py create)\n',
        'python3 -I -B ci/epub-return-preflight-draft/preflight.py compile\n'
        'PHONE_UDID=$(python3 -B ci/record_phone_layout.py create)\n')
    text=replace(text,'ab.boot_device(os.environ["PHONE_UDID"],r,ph)',
        'ab.boot_device(os.environ["PHONE_UDID"],r,ph,retry_list=True)')
    mod=decoder_helper()
    text=replace(text,mod.OLD,'  python3 -I -B ci/epub-return-preflight-draft/preflight.py decode\n')
    text=replace(text,'  python3 -I -B ci/epub-d09/epub_d09.py validate-resume-hevc\n',
        '  python3 -I -B ci/epub-d09/epub_d09.py validate-resume-hevc\n'
        '  python3 -I -B ci/epub-return-preflight-draft/preflight.py verify-log\n')
    out=text.encode()
    require(sha(out)==RUNNER_POST,"isolated EPUB runner postimage drift")
    return out

def prepare_test(root):
    d=decoder_helper(root)
    path=root/TEST
    out=transform_test(d.regular(path))
    path.write_bytes(out)
    require(sha(d.regular(path))==TEST_POST,"copied EPUB test write drift")

STAGES=("enter","epub-ink-0","epub-ink-7","epub-ink-8","epub-ink-15",
        "epub-spine-order","epub-close","epub-return-stage-ready","epub-reopen-inventory",
        "epub-reopen","epub-ink-15","epub-nonzero-reopened")

def verify_log(root):
    d=decoder_helper(root)
    raw=d.regular(root/"citation-proof/run.log",8<<20).decode(errors="replace")
    begin=list(re.finditer(r"^D09 DECODER_PREFLIGHT_BEGIN$",raw,re.M))
    compiled=list(re.finditer(r"^D09 DECODER_PREFLIGHT_OK (\{[^\n]+\})$",raw,re.M))
    executed=list(re.finditer(r"^D09 PREFLIGHT_DECODER_EXECUTED (\{[^\n]+\})$",raw,re.M))
    require(all(len(v)==1 for v in (begin,compiled,executed)),"missing/duplicate decoder binding events")
    stages=[m for m in re.finditer(r"^D09 ("+"|".join(re.escape(n) for n in dict.fromkeys(STAGES))+r") [0-9.]+$",raw,re.M)]
    require(tuple(m.group(1) for m in stages)==STAGES,"missing/duplicate or reordered actual EPUB stage marks")
    require(begin[0].start()<compiled[0].start()<stages[0].start()<stages[-1].start()<executed[0].start(),
            "compile not before UI or decode not after actual restoration")
    expected=d.decoder_binding(root,d.folder_from_env())[1]
    require(json.loads(compiled[0].group(1))==expected==json.loads(executed[0].group(1)),
            "compile/execute binary/source/toolchain binding mismatch")

def run_disposable(root):
    d=decoder_helper(root)
    require(not (root/"citation-proof").exists() and not (root/"citation-proof").is_symlink(),"existing evidence prohibited")
    require(not sp.check_output(["git","status","--short","--untracked-files=all"],cwd=root),"need clean disposable checkout")
    data=transform_runner(d.regular(root/RUNNER))
    with tempfile.TemporaryDirectory(prefix="epub-preflight-run-") as tmp:
        folder=Path(tmp).resolve()
        decoder=folder/"bound"; decoder.mkdir(mode=0o700)
        runner=folder/"run.sh"; runner.write_bytes(data)
        require(sha(d.regular(runner))==RUNNER_POST,"fresh derived runner write drift")
        env=dict(os.environ,**{d.ENV:str(decoder)})
        # Exact original resume and HEVC candidate; never --return-ax.
        sp.run(["bash",str(runner),"--resume-hevc"],cwd=root,env=env,check=True)
    # No relaxed or duplicate proof; strict encoded-original gate mandatory
    # before the calling workflow's existing unchanged seal.
    with (root/"citation-proof/run.log").open("ab") as log:
        sp.run(["python3","-I","-B","ci/d09_original_gate.py","--case",CASE],
            cwd=root,stdout=log,stderr=sp.STDOUT,check=True)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode",choices=("run-disposable","prepare-test","compile","decode","verify-log"))
    a=p.parse_args(); root=Path.cwd(); d=decoder_helper(root)
    if a.mode=="run-disposable": run_disposable(root)
    elif a.mode=="prepare-test": prepare_test(root)
    elif a.mode=="compile": d.compile_decoder(root,d.folder_from_env())
    elif a.mode=="decode": d.decode_originals(root,d.folder_from_env())
    else:
        verify_log(root)
        print("D09 EPUB DECODER_PREFLIGHT_ORDER_AND_BINDING_OK",flush=True)
