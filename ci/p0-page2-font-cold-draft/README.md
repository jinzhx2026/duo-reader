# P0 fixed-page font → same-sentence cold reopen (held test-only review)

The formal stock source remains immutable `1cede001a6f0767e31b81f4980e47b206ff31c60`. This candidate is independent of earlier outer-only font/unfold and cold-only drafts; do not stack those overlapping patches. The stock `testFixedPageRoundTrip` performs warm reopen after font adjustment, whereas stock `testShelfColdReopenPage2` returns before the font adjustment block. Neither alone is the combined cold acceptance.

`FONT_COLD_ONLY.review.json` contains 14 unique reversible replacements in just two files: stock DuoReaderUITests/ShelfAtlasTests.swift 8d2dc2af7d5558e26c42a3a796fb098924d8681f → 12c214546e4f9af8d4687b7a029c024cdc5c78d5 (10) and stock ci/record_shelf76.py 20f2c5a6b995672ef16714f24739707740ab85f4 → 475b94c687fe7401c7edb649859e248125bbd372 (4). Exact V8 byte-pinned forward/inverse replay passed; no Swift/Xcode compile, XCTest or native movie has been run for this variant. All ordinary existing test entry points retain default behavior.

Reconstruct for source review only in a fresh private disposable clone at exact stock commit (never the product working checkout). The recipe must itself be pinned to blob 4c4a4a0beb1fe7d6e0ecf9d9a7ccfa787c277bb5 from the separate public review. This script verifies source and output Git blob hashes and all inverse positions, then writes only the two held test-only outputs into a separately created fresh review directory; no App/product manifest changes, no build or launch:

```python
import hashlib, json, pathlib, subprocess, sys
repo = pathlib.Path(sys.argv[1]).resolve(strict=True)
recipe = pathlib.Path(sys.argv[2]).read_bytes()
out = pathlib.Path(sys.argv[3]).resolve()
stock = "1cede001a6f0767e31b81f4980e47b206ff31c60"
def blob(b): return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
assert blob(recipe) == "4c4a4a0beb1fe7d6e0ecf9d9a7ccfa787c277bb5"
assert not out.exists() and not out.is_relative_to(repo)
spec = json.loads(recipe)
assert set(spec)=={"DuoReaderUITests/ShelfAtlasTests.swift","ci/record_shelf76.py"}
assert sum(len(x["replacements"]) for x in spec.values())==14
results={}
for path,r in spec.items():
    original=subprocess.check_output(["git","--no-replace-objects","-C",str(repo),"show",stock+":"+path],timeout=20)
    assert blob(original)==r["baseBlob"]
    work=original; inverse=[]
    for before,after in r["replacements"]:
        a,b=before.encode(),after.encode()
        assert work.count(a)==1
        i=work.index(a);work=work[:i]+b+work[i+len(a):]
        inverse.append((i,a,b))
    assert blob(work)==r["output"]
    restored=work
    for i,a,b in reversed(inverse):
        assert restored[i:i+len(b)]==b
        restored=restored[:i]+a+restored[i+len(b):]
    assert restored==original
    results[path]=work
out.mkdir(mode=0o700)
for path,data in results.items():
    target=out/path
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_bytes(data)
print("P0_FONT_COLD_SOURCE_ONLY_OK anchors=14")
```

Prospective native entry: exactly `DuoReaderUITests/ShelfAtlasTests/testShelfPage2FontColdReopen()` under HAS_XCUI_HINGE, SHELF76 and P0_P2_FONT_COLD, requires recompilation of the test target and exact installed-plan enumeration. A previously built HAS_XCUI_HINGE-only plan does not contain this case. Only after independently admitted owned Duo27.3/Xcode27.3 27C47 and authentic closed native angle/panel mapping and fully budgeted recorder/test/cleanup, ordinary fresh synthetic stock startup with empty launchArguments, true splash→bookcase→volume-0 《雾港来信》→native drag to page2. No -reader, -nosplash, -folioLab, -hingeFeedback, -shelfAudit, -turnAudit, reset flags, simulated layout or injected data. The ordinary control value is 第 2 页 (ReaderScreen.swift407216f2160bffe7c68f966f095d2d1c977b1992 lines22,306–310). Fixed-point font is global desk.points, initially actual20 then actual tap to22. Exact page2 source anchor is unique ink-1-0, full sentence “雾港的最后一班渡船刚走，栈桥上只剩下替人看行李的老陈。”; no first page visible, whole contained frame and native closed logical viewport466×678. Real visible heading 回信地址 and first readable complete original line remain independent optical checks, not inferred from AX.

Single original LCD clip p0-font-cold starts before any appearance panel interaction and remains uncut through the 20→22 tap/dismiss, settled p2, normal return to shelf, true app.terminate and wait(.notRunning), app.launch with same empty arguments, real splash, same volume0, first p2 source before touching settings, actual no-change font value22 observation, panel dismissal and final same sentence. No supplementary scroll/turn or font correction after reopen. Test logs mark before-return, stopped, launch, first-page and after-font; host recorder still uses real start/ready/released/result/stop and normal SIGINT rc0. One clip does not claim an inner display recording, fold transition, reverse-fold, per-book fixed font or same-screen synchronized recording. Actual optical acceptance must independently inspect original, fully decode finite monotonic PTS and adequate action cadence, establish same real outer LCD and actual glyph-size increase/persistence, full original readable/no overlay or correction. No postprocessing/stitching/screenshot substitute.

**HOLD:** the current candidate explicitly prints P0_COLD_INDEPENDENT_PID_INSTALL_RECORD_PENDING before new launch. XCTest logical .notRunning→running does not prove independent OS PID/birth or same install. Same-run on owned UUID, independently observed prior and new distinct App process identity with ordered stop/launch, same binary/install and data container, and minimal scalar readback of exact synthetic record before termination after real shelf return and after reopen are required. Stock ReadingRecord.swift fd912b6e91bb853492c786a1d42407eb2593cd69 lines148–161 uses existing UserDefaults data key reader.sample.mist; admit its actual raw schema and page==1, and separately actual desk.points==22 (not desk.flowPoints and not invented per-book field). Host needs a legitimate bounded read-only observation/ACK during termination window while the original recorder stays alive; no such independent PID/record issuer has yet been qualified. Do not re-launch or alter prefs to infer identity. No claim of durable persistence or native acceptance until independent process/install/record identity, actual original view and film jointly pass. No receiver/transfer authorization or real user data, App source, cloud or CI activation here.
