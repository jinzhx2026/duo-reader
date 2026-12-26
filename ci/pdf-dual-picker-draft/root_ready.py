"""Disposable semantic picker candidate for the exact PDF dual AX probe."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess as sp
import tempfile

CASE="DuoReaderUITests/PDFDualRootTests/testTwoBooksRemainIndependent"
TEST=Path("DuoReaderUITests/PDFDualRootTests.swift")
RUNNER=Path("ci/pdf-dual-d09/run.sh")
SAVE=Path("ci/share-persistence-draft/save_root.swift.txt")
HELPER=Path("ci/cancel-decoder-preflight-draft/decoder.py")
TEST_PRE="0d315d8cc31faf576f99a2e3158e5522f098b414088a2604d8eea9888938d90b"
TEST_POST="da9fbe953f7fbcb95e0ccf7ebf0800014441c7df5b0e41a531b77e6332c56aca"
RUNNER_PRE="2dcbf0d06e6ce2fd1d11e35e607748f728ccfded4a5a25367033d42b70ad3add"
RUNNER_POST={False:"d01bb51553318925965ac2e2475894d32efcbf0aa415dd30852eca9c1b6ce56c",True:"d4bb12823b913a315b363afa5c01123a91c321913dfdf9833ba1fbf3a0e44cf7"}
PINS={
    RUNNER:RUNNER_PRE,
    Path("ci/pdf-dual-d09/observe_return.py"):"a165f1d0b7a49fb422aefe29c16f3d5b4bb7181b00a36eb6a689779decdbb13e",
    Path("ci/pdf-dual-d09/PDFDualRootTests.swift"):"97c8c11e9c8cc817938dd3921778eac5626c84d0ea8d5d28ababcad7aa5bf77c",
    Path("ci/pdf-dual-d09/pdf_dual_d09.py"):"dc960ea759a212d15508c92874bc714d566eb83eabb26cf169d22a37c8195ca5",
    SAVE:"02ba2a47cb855a17686b5ce71ec1faf3cf7e3b30de36f6632068487c8c0bc0c0",
    HELPER:"26c1b18067d9bb72f3fa4eaa1dc3d3bdd673bfe46a064f497d9d41b0d081c710",
    Path("ci/d09_original_gate.py"):"fe46b4bb5cb6c6f0e48ae839db4d9f5289086fc418ce992129eb6aa688b6e18a",
    Path("ci/original_sample_table.py"):"85973b387d204fa9d249b9e21c196408ed380f2fc5f0e203894bb757e32398d5",
    Path("ci/test_d09_original_gate.py"):"b987f5af413090a8a13cb4816e66d6171565c53505bb8d1f0af9a71e87ea9ee8",
}
DRAFT="ci/pdf-dual-picker-draft/root_ready.py"
NAMES=("HarborMixed","Harbor-text")
RETURNS=("a","b","a-original","b-reopen")
EXPERIMENT="pdf-dual-semantic-picker-ax-v1"

def require(ok,message):
    if not ok:raise RuntimeError(message)

def sha(raw):return hashlib.sha256(raw).hexdigest()

def replace(s,a,b):
    require(s.count(a)==1,"exact candidate anchor drift")
    return s.replace(a,b,1)

def regular(path):
    require(path.is_file() and not path.is_symlink(),"missing regular reviewed input")
    return path.read_bytes()

def pin_inputs(root):
    for name,expected in PINS.items():
        require(sha(regular(root/name))==expected,"reviewed picker/preflight input drift: "+str(name))

def helper(root):
    require(sha(regular(root/HELPER))==PINS[HELPER],"reviewed decoder helper drift")
    spec=importlib.util.spec_from_file_location("reviewed_pdf_decoder",root/HELPER)
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    require(mod.SOURCE_SHA=="8f5b78022a338e8f4774bee75a1827bf6bdd85c53449036411cdab8720c30ae5"
            and mod.COMPILE_TIMEOUT==300 and mod.DECODE_TIMEOUT==420,"decoder binding contract drift")
    return mod

READER_ROOT=r'''    private let browseLabels = ["Browse", "浏览", "Locations", "位置"]
    private let otherRoots = ["Recents", "最近项目", "最近", "Shared", "共享"]
    private func hasNavigationTitle(_ host: XCUIApplication, _ labels: [String]) -> Bool {
        let bars = host.navigationBars
        let title = bars.matching(NSPredicate(format: "identifier IN %@ OR label IN %@",
                                               labels as NSArray, labels as NSArray)).firstMatch
        return title.exists || named(bars.staticTexts, labels).exists
    }
    private func locationCells(_ host: XCUIApplication) -> XCUIElementQuery {
        host.cells.matching(NSPredicate(
            format: "label BEGINSWITH %@ OR label BEGINSWITH %@ OR label BEGINSWITH %@",
            local[0], local[1], local[2]))
    }
    private func hasLocationOffer(_ host: XCUIApplication) -> Bool {
        if locationCells(host).firstMatch.exists { return true }
        // A root title can itself be a NavigationBar button. Only a local
        // button outside that bar is a location offer, never root evidence.
        let predicate = NSPredicate(format: "label IN %@", local as NSArray)
        return host.buttons.matching(predicate).count > host.navigationBars.buttons.matching(predicate).count
    }
    private func actionable(_ item: XCUIElement) -> Bool {
        item.exists && item.isHittable && item.isEnabled
    }

    // The second picker may already be at the true local root. Browse is
    // not a recovery action from the root; tapping selected Browse goes
    // back to Locations. Never accept a location row as a local title.
    private func readerRoot(_ host: XCUIApplication, _ stage: String, _ name: String) -> Bool {
        guard ["HarborMixed", "Harbor-text"].contains(name) else {
            XCTFail(stage + "-unexpected-document")
            return false
        }
        let began = ProcessInfo.processInfo.systemUptime
        let hard = began + 225
        var deadline = began + 80
        var phase = "initial-load"
        var browsed = false
        var enteredLocation = false
        var fileWait = false
        var last = ""
        let items = document(host, name)
        let item = items.firstMatch
        let location = locationCells(host).firstMatch
        let locationButton = named(host.buttons, local)
        let browse = named(host.buttons, ["Browse", "浏览"])
        let tab = named(host.tabBars.buttons, ["Browse", "浏览"])
        func withinDeadline() -> Bool {
            ProcessInfo.processInfo.systemUptime < min(hard, deadline)
        }
        while withinDeadline() {
            let localNav = hasNavigationTitle(host, local)
            let browseNav = hasNavigationTitle(host, browseLabels)
            let otherNav = hasNavigationTitle(host, otherRoots)
            let foreignNav = browseNav || otherNav
            let locationHere = hasLocationOffer(host)
            // Some remote Files trees expose their actual title as static
            // text. This fallback is isolated from all location controls
            // and foreign navigation, and is insufficient without the file.
            let localStatic = named(host.staticTexts, local).exists
            let localTitle = !foreignNav && !locationHere && (localNav || localStatic)
            let fileExists = item.exists
            last = "local-nav=\(localNav) local-static=\(localStatic) foreign=\(foreignNav) location=\(locationHere) file=\(fileExists)"
            if localTitle && fileExists {
                guard items.count == 1 else {
                    XCTFail(stage + "-duplicate-document")
                    return false
                }
                if actionable(item) && withinDeadline() {
                    print("D09 picker exact root and file ready", stage, phase, ProcessInfo.processInfo.systemUptime - began)
                    mark(stage + "-root")
                    return true
                }
            }
            guard withinDeadline() else { break }
            // Observe the root/file while it settles; never navigate away
            // simply because a currently visible target/title is not ready.
            if (localTitle || (!foreignNav && !locationHere && fileExists)) && !fileWait {
                fileWait = true
                phase = "local-file"
                deadline = ProcessInfo.processInfo.systemUptime + 60
                mark(stage + "-local-wait")
            }
            if locationHere && !enteredLocation && actionable(location) && withinDeadline() {
                mark(stage + "-device")
                location.tap()
                enteredLocation = true
                phase = "location-transition"
                deadline = ProcessInfo.processInfo.systemUptime + 40
            } else if locationHere && !localNav && !enteredLocation && actionable(locationButton) && withinDeadline() {
                mark(stage + "-location")
                locationButton.tap()
                enteredLocation = true
                phase = "location-transition"
                deadline = ProcessInfo.processInfo.systemUptime + 40
            } else if otherNav && !browseNav && !localNav && !locationHere && !browsed && !enteredLocation {
                // Only proven Recents or Shared may need the Browse tab.
                // Browse/Locations itself waits for the actual device row.
                if actionable(tab) && withinDeadline() {
                    mark(stage + "-browse-tab")
                    tab.tap()
                    browsed = true
                    phase = "browse-transition"
                    deadline = ProcessInfo.processInfo.systemUptime + 45
                } else if actionable(browse) && withinDeadline() {
                    mark(stage + "-browse")
                    browse.tap()
                    browsed = true
                    phase = "browse-transition"
                    deadline = ProcessInfo.processInfo.systemUptime + 45
                }
            }
            if withinDeadline() {
                RunLoop.current.run(until: Date().addingTimeInterval(0.25))
            }
        }
        print("D09 picker hierarchy", stage, String(host.debugDescription.prefix(18_000)))
        print("D09 picker timeout", stage, phase, ProcessInfo.processInfo.systemUptime - began,
              last, "browsed", browsed, "entered-location", enteredLocation)
        XCTFail(stage + "-system-picker exact local document not ready: " + phase)
        return false
    }

'''

def donor_save(root):
    raw=regular(root/SAVE)
    require(sha(raw)==PINS[SAVE],"reviewed Save helper drift")
    text=raw.decode()
    marker="    private func verifyOriginalSource("
    require(text.count(marker)==1,"reviewed Save helper anchor drift")
    save=text.split(marker,1)[0]
    save=replace(save,"private func saveRoot(_ host: XCUIApplication) -> Bool",
                 "private func saveRoot(_ host: XCUIApplication, _ name: String) -> Bool")
    save=replace(save,"document(host).firstMatch","document(host, name).firstMatch")
    # The actual local directory may already be active on the second export.
    # Preserve prior reviewed empty-state and Save semantics; add Locations
    # foreign-title exclusion to match the observed real overview.
    save=replace(save,'let foreign = ["Browse", "浏览", "Recents", "最近项目", "Shared", "共享"]',
                 'let foreign = browseLabels + otherRoots')
    return save

def transform_test(raw,root):
    require(sha(raw)==TEST_PRE,"exact passive PDF observer test preimage required")
    text=raw.decode()
    start="    private func atRoot(";end="    private func document("
    require(text.count(start)==text.count(end)==1,"ambiguous root helper scope drift")
    before,tail=text.split(start,1);old,after=tail.split(end,1)
    out=before+READER_ROOT+donor_save(root)+end+after
    out=replace(out,"        readerRoot(host, stage)","        guard readerRoot(host, stage, name) else { return }")
    out=replace(out,'            root(donor, "save")','            guard saveRoot(donor, name) else { return }')
    out=replace(out,'        XCTAssertEqual(items.count, 1, "Duplicate file candidates")\n        mark(stage + "-select")',
        '''        XCTAssertEqual(items.count, 1, "Duplicate file candidates")
        // Recheck the exact semantic root directly before native selection.
        XCTAssertFalse(hasNavigationTitle(host, browseLabels + otherRoots))
        XCTAssertFalse(hasLocationOffer(host))
        XCTAssertTrue(hasNavigationTitle(host, local) || named(host.staticTexts, local).exists)
        mark(stage + "-select")''')
    require("private func atRoot(" not in out and "private func root(" not in out,"ambiguous helper remains")
    return out.encode()

def prepare(root):
    pin_inputs(root)
    path=root/TEST
    raw=helper(root).regular(path)
    out=transform_test(raw,root)
    require(sha(out)==TEST_POST,"picker test postimage drift")
    path.write_bytes(out)
    print("D09 PDF_PICKER_READY",EXPERIMENT,TEST_POST,flush=True)

def transform_runner(raw,root,precompiled):
    require(sha(raw)==RUNNER_PRE,"exact reviewed PDF runner required")
    text=raw.decode()
    text=replace(text,'  python3 -I -B ci/pdf-dual-d09/observe_return.py prepare\n',
        '  python3 -I -B ci/pdf-dual-d09/observe_return.py prepare\n  python3 -I -B '+DRAFT+' prepare\n')
    if precompiled:
        d=helper(root)
        text=replace(text,d.START,'python3 -I -B '+DRAFT+' compile\n'+d.START)
        text=replace(text,d.OLD,'  python3 -I -B '+DRAFT+' decode\n')
    text=replace(text,'  python3 -I -B ci/pdf-dual-d09/pdf_dual_d09.py validate-hevc\n',
        '  python3 -I -B ci/pdf-dual-d09/pdf_dual_d09.py validate-hevc\n  python3 -I -B '+DRAFT+
        ' verify-log'+(' --precompiled' if precompiled else '')+'\n')
    return text.encode()

def verify_marks(log,precompiled=False,binding=None):
    require(log.splitlines().count("D09 PDF_PICKER_READY "+EXPERIMENT+" "+TEST_POST)==1,
            "missing exact picker preparation identity")
    wanted=[]
    for name in NAMES:wanted+=["export-"+name,"save-root","save-"+name,"dual-export-"+name]
    for name in NAMES:wanted+=["pick-"+name+"-root","pick-"+name+"-select","pick-"+name+"-returned","dual-import-"+name]
    for label in RETURNS:wanted+=["dual-reader-gone-"+label,"AX_PDF begin return-"+label,
                                 "AX_PDF end return-"+label,"dual-shelf-ready-"+label,
                                 "dual-inventory-ready-"+label]
    wanted+=["dual-a-reopened-original"]
    pattern=re.compile(r"(?m)^D09 ("+"|".join(re.escape(x) for x in dict.fromkeys(wanted))+r") [0-9]+(?:\.[0-9]+)?(?: [^\n]*)?$")
    found=[m.group(1) for m in pattern.finditer(log)]
    require(found==wanted,"missing/duplicate/reordered real semantic picker or return snapshot")
    require(log.count("D09 AX_PDF_APP_BEGIN ")==1 and log.splitlines().count("D09 AX_PDF_APP_END")==1,
            "missing collected passive app observer")
    if precompiled:
        begin=list(re.finditer(r"(?m)^D09 DECODER_PREFLIGHT_BEGIN$",log))
        compiled=list(re.finditer(r"(?m)^D09 DECODER_PREFLIGHT_OK (\{[^\n]+\})$",log))
        decoded=list(re.finditer(r"(?m)^D09 PREFLIGHT_DECODER_EXECUTED (\{[^\n]+\})$",log))
        stages=list(pattern.finditer(log))
        require(len(begin)==len(compiled)==len(decoded)==1,"missing/duplicate bound decoder events")
        require(begin[0].start()<compiled[0].start()<stages[0].start()<stages[-1].start()<decoded[0].start(),
                "decoder precompile/actual case/execute order")
        require(binding is not None and json.loads(compiled[0].group(1))==binding==json.loads(decoded[0].group(1)),
                "decoder runtime binding mismatch")

def run_disposable(root,precompiled):
    pin_inputs(root)
    require(not (root/"citation-proof").exists() and not (root/"citation-proof").is_symlink(),"fresh proof directory required")
    require(not sp.check_output(["git","status","--short","--untracked-files=all"],cwd=root),"clean disposable checkout required")
    raw=transform_runner(regular(root/RUNNER),root,precompiled)
    require(sha(raw)==RUNNER_POST[precompiled],"isolated runner postimage drift")
    d=helper(root)
    with tempfile.TemporaryDirectory(prefix="pdf-dual-picker-") as folder:
        base=Path(folder).resolve()
        runner=base/"run.sh";runner.write_bytes(raw)
        require(sha(d.regular(runner))==RUNNER_POST[precompiled],"isolated runner write drift")
        bound=base/"bound";bound.mkdir(mode=0o700)
        env=dict(os.environ,**{d.ENV:str(bound)})
        sp.run(["bash",str(runner),"--hevc-return-ax"],cwd=root,env=env,check=True)
    # ALWAYS require the independently pinned original encoded-sample gate,
    # and append its result only to original private log. The workflow seals
    # failure on any exception; it need not add a duplicate strict invocation.
    with (root/"citation-proof/run.log").open("ab") as log:
        sp.run(["python3","-I","-B","ci/d09_original_gate.py","--case",CASE],
               cwd=root,stdout=log,stderr=sp.STDOUT,check=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode",choices=("prepare","emit-run","run-disposable","compile","decode","verify-log"))
    p.add_argument("--precompiled",action="store_true")
    a=p.parse_args();root=Path.cwd()
    if a.mode=="prepare":prepare(root)
    elif a.mode=="emit-run":
        import sys
        pin_inputs(root);raw=transform_runner(regular(root/RUNNER),root,a.precompiled)
        require(sha(raw)==RUNNER_POST[a.precompiled],"runner postimage drift")
        sys.stdout.buffer.write(raw)
    elif a.mode=="run-disposable":run_disposable(root,a.precompiled)
    else:
        d=helper(root)
        if a.mode=="compile":d.compile_decoder(root,d.folder_from_env())
        elif a.mode=="decode":d.decode_originals(root,d.folder_from_env())
        else:
            binding=d.decoder_binding(root,d.folder_from_env())[1] if a.precompiled else None
            verify_marks(d.regular(root/"citation-proof/run.log",8<<20).decode(errors="replace"),a.precompiled,binding)
            print("D09 PDF SEMANTIC PICKER AND AX RETURN SEQUENCE OK",flush=True)

if __name__=="__main__":main()
