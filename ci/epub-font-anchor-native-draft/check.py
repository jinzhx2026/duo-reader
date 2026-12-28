"""Exact dormant source derivation for ordinary real Files EPUB font roundtrip."""
import hashlib,importlib.util,io,json,subprocess as sp
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile
BASE='0550708b9a8344acf97f0f21fa5b4c482861bf61';TREE='d5794dfa4484cfb96af970348c54c31a1042a91a'
A06='ci/a06-owned-cold-native-v4-draft/OwnedReadingAppearanceColdTests.swift';PATCH='ci/a06-owned-appearance-draft/owned-appearance.patch';DONOR='ci/epub-font-anchor-donor-draft/'
COURIER='ci/epub-d09/Courier.swift';PROJECT='ci/epub-d09/project.yml'
PINS={A06:'bb7c311ec3802db2247591185076cfa48eea06b11109b75404d06b281e9c7f10',PATCH:'7952b871d4a9abff63f5c0ac2e35f9e3719d9cc7c4b9263dc8e3a510f8a65df5',COURIER:'1057514e8ae62fd94c7deec1794ccd7d3ca63cab8dd3c81ee49fe6394e50910a',PROJECT:'6c6503910d3f3c932f6febb590b46b244448af18b63b659c88737d3d5113d13a',DONOR+'manifest.json':'943269ffbf888f2397b873097651c419c82267998fd125433f9914eebf841923',DONOR+'EstuaryShift.epub':'30871607b06235fbee5f5936f5d5ac0554cd39cad114f1cdec6a1aeba968ce03',DONOR+'verify.py':'8642b4d0c4ce1a430213eae53ff98a80b9ae3b52bf0d673edc0c87e5beb35caf'}
POST='6d07aa87881a92f081f650f7b34271292f4604ec237dc48df3d8b66a689258d8';COURIER_POST='10a9f3627d25cf6ee551b15792d7fd47a22fd52b8e51bafe90e960d825c063ce';PROJECT_POST='6377f03bfee8b34140e8266547f43a4887a0f3558761450bba3993c8228ea6e4'
CASE='DuoReaderUITests/EPUBFontAnchorTests/testRealFilesEPUBParagraphFontRoundtrip'
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def git(repo,*args):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*args],timeout=60)
def exact(repo,name):
    p=repo/name;b=p.read_bytes();need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and sha(b)==PINS[name] and b==git(repo,'show',BASE+':'+name)==git(repo,'show','HEAD:'+name),'exact source '+name);return b
def once(s,a,b,n=1):
    need(s.count(a)==n,'exact substitution anchor');return s.replace(a,b)
def verify(repo):
    repo=Path(repo).resolve();need(git(repo,'rev-parse',BASE+'^{tree}').decode().strip()==TREE,'exact source freeze');git(repo,'merge-base','--is-ancestor',BASE,'HEAD')
    for name in PINS:exact(repo,name)
    for name in ('DuoReader','DuoReaderUITests','Config','Share','project.yml'):
        need(git(repo,'rev-parse','HEAD:'+name)==git(repo,'rev-parse',BASE+':'+name),'unchanged formal source')
    sp.run(['git','-C',str(repo),'apply','--check',PATCH],check=True,stdout=sp.DEVNULL,stderr=sp.DEVNULL,timeout=30);return repo
BODY=r'''        // Exact source labels are identity checks, not visible sentence ranges.
        let expected = EXPECTED_ROWS
        let scroll = reader.scrollViews.firstMatch
        ready(scroll, "epub-font-scroll")
        ready(reader.staticTexts["owned-ink-0"], "epub-font-first")
        XCTAssertEqual(reader.staticTexts["owned-ink-0"].label, expected[0])
        // Check actual source paragraph geometry. AX gives the whole row,
        // not line ranges. A clipped interior is not evidence of sentence B.
        func valid(_ r: CGRect) -> Bool {
            !r.isNull && !r.isInfinite && r.width > 0 && r.height > 0
                && [r.minX, r.minY, r.maxX, r.maxY].allSatisfy { $0.isFinite }
        }
        func targetFrame(interiorTail: Bool) -> CGRect? {
            guard reader.state == .runningForeground, reader.scrollViews.count == 1,
                  scroll.exists, scroll.isHittable else { return nil }
            let bounds = reader.frame, viewport = scroll.frame
            guard valid(bounds), valid(viewport) else { return nil }
            let view = bounds.intersection(viewport)
            guard valid(view) else { return nil }
            let query = reader.staticTexts.matching(identifier: "owned-ink-3")
            let ink = query.firstMatch
            guard query.count == 1, ink.exists, ink.isHittable, ink.label == expected[3] else { return nil }
            let f = ink.frame, clipped = view.intersection(f)
            guard valid(f), valid(clipped), clipped.height >= min(20, f.height) else { return nil }
            for i in 0..<3 {
                let q = reader.staticTexts.matching(identifier: "owned-ink-\(i)")
                guard q.count <= 1 else { return nil }
                let prior = q.firstMatch
                if prior.exists {
                    guard valid(prior.frame), !valid(view.intersection(prior.frame)) else { return nil }
                }
            }
            // Aim for an interior clipped tail with genuine viewport room.
            // This physical geometry condition does not map to characters,
            // sentence offsets or B. The independent original reviewer must
            // reject if B is not first fully readable at the before marker.
            if interiorTail {
                guard f.minY < view.minY, f.maxY <= view.midY else { return nil }
            }
            guard bounds == reader.frame, viewport == scroll.frame, f == ink.frame,
                  query.count == 1, ink.label == expected[3] else { return nil }
            return f
        }
        func settledTarget(interiorTail: Bool) -> Bool {
            let until = ProcessInfo.processInfo.systemUptime + 15
            var last: CGRect?
            repeat {
                if let f = targetFrame(interiorTail: interiorTail) {
                    if last == f { return true }
                    last = f
                } else { last = nil }
                RunLoop.current.run(until: Date().addingTimeInterval(0.25))
            } while ProcessInfo.processInfo.systemUptime < until
            return false
        }
        // Normal existing small drag, bounded before settings only. No
        // generated position, no sentence-to-row-height ratio, no fallback.
        for _ in 0..<24 {
            if targetFrame(interiorTail: true) != nil { break }
            scroll.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.75))
                .press(forDuration: 0.1, thenDragTo: scroll.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.44)))
        }
        XCTAssertTrue(settledTarget(interiorTail: true), "Actual clipped paragraph tail precondition")
        XCTAssertFalse(reader.staticTexts.matching(NSPredicate(format: "label CONTAINS %@", "SKIP-NAV-ESTUARY-SHIFT")).firstMatch.exists)
        XCTAssertFalse(reader.staticTexts["owned-ink-17"].exists)
        RunLoop.current.run(until: Date().addingTimeInterval(3))
        XCTAssertTrue(settledTarget(interiorTail: true), "Actual checkpoint still has clipped target tail")
        mark("epub-font-before-paragraph-only")
        tap(reader.buttons["owned-tools"], "epub-font-tools")
        let settings = reader.buttons["owned-reading-appearance"]
        ready(settings, "epub-font-settings")
        XCTAssertTrue((settings.value as? String ?? "").hasPrefix("24 磅 · "))
        tap(settings, "epub-font-open-settings")
        XCTAssertTrue(reader.staticTexts["desk-title"].waitForExistence(timeout: 15))
        XCTAssertEqual(reader.staticTexts["desk-title"].label, "阅读设置")
        XCTAssertTrue(reader.buttons["desk-阅读"].exists)
        XCTAssertFalse(reader.buttons["desk-听读"].exists)
        XCTAssertFalse(reader.buttons["desk-书馆"].exists)
        XCTAssertEqual(reader.buttons["desk-font"].value as? String, "24")
        tap(reader.buttons["desk-smaller"], "epub-font-decrease")
        XCTAssertEqual(reader.buttons["desk-font"].value as? String, "22")
        mark("epub-font-verified-22")
        tap(reader.buttons["appearance-done"], "epub-font-dismiss")
        XCTAssertTrue(settledTarget(interiorTail: false), "Same actual first paragraph after settings; no scroll")
        RunLoop.current.run(until: Date().addingTimeInterval(3))
        XCTAssertTrue(settledTarget(interiorTail: false), "Actual paragraph still settled without scroll")
        mark("epub-font-after-paragraph-only")
        // Verify actual owned renderer binding without scrolling; close
        // the tool overlay and recheck unchanged paragraph before end.
        tap(reader.buttons["owned-tools"], "epub-font-tools-readback")
        ready(settings, "epub-font-readback")
        XCTAssertTrue((settings.value as? String ?? "").hasPrefix("22 磅 · "))
        tap(named(reader.buttons, ["收起"]), "epub-font-tools-hide")
        XCTAssertTrue(settledTarget(interiorTail: false), "Same actual paragraph after tools hide")
        RunLoop.current.run(until: Date().addingTimeInterval(3))
        XCTAssertTrue(settledTarget(interiorTail: false), "Actual final paragraph still settled without scroll")
        mark("epub-font-readback-22-paragraph-only")
        try signal("02-import", "end")
'''
def derive(repo,check=True):
    repo=verify(repo);raw=exact(repo,A06).decode();s=once(raw,'final class OwnedReadingAppearanceTests:','final class EPUBFontAnchorTests:')
    s=once(s,'func testRealFilesTXTSharedAppearanceCold()','func testRealFilesEPUBParagraphFontRoundtrip()')
    s=once(s,'OrbitHarbor(\\.txt)?','EstuaryShift(\\.epub)?',2)
    s=once(s,'exact unique actionable OrbitHarbor file','exact unique actionable EstuaryShift file')
    # Remove unused brightness methods and unrelated home color/brightness actions.
    a=s.index('    // Read the actual visible percent');b=s.index('    func testRealFilesEPUBParagraphFontRoundtrip()',a);s=s[:a]+s[b:]
    a=s.index('        tap(reader.buttons["desk-stock-暖白"]');b=s.index('        tap(reader.buttons["appearance-done"], "a06-home-done")',a);s=s[:a]+s[b:]
    s=once(s,'let owned = reader.buttons["owned-OrbitHarbor"]','let owned = reader.buttons["owned-雾汐测绘簿"]')
    a=s.index('        for (i, text) in [');need(s[:a].endswith('        tap(owned, "read")\n'),'exact real Files route endpoint')
    # Expected text is only a test assertion from exact donor bytes.
    p=repo/(DONOR+'verify.py');spec=importlib.util.spec_from_file_location('exact_donor_verifier',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    donor=exact(repo,DONOR+'EstuaryShift.epub');m.verify(donor,json.loads(exact(repo,DONOR+'manifest.json')))
    with ZipFile(io.BytesIO(donor)) as z:
        rows=[p.text for name in ('OPS/first.xhtml','OPS/later.xhtml') for p in ET.fromstring(z.read(name)).findall('.//{http://www.w3.org/1999/xhtml}p')]
    body=BODY.replace('EXPECTED_ROWS',json.dumps(rows[:4],ensure_ascii=False))
    s=s[:a]+body+'    }\n}\n'
    courier=once(exact(repo,COURIER).decode(),'PocketOrbit','EstuaryShift',2)
    project=once(exact(repo,PROJECT).decode(),'PocketOrbit.epub','EstuaryShift.epub')
    if check:need((sha(s.encode()),sha(courier.encode()),sha(project.encode()))==(POST,COURIER_POST,PROJECT_POST),'exact generated source postimages')
    return s.encode(),courier.encode(),project.encode(),donor
if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    repo=a.repo.resolve();out=a.out.resolve();need(out!=repo and repo not in out.parents and not out.exists(),'unique outside output only')
    source,courier,project,donor=derive(repo);out.mkdir(parents=True)
    for name,raw in (('DuoReaderUITests/EPUBFontAnchorTests.swift',source),('courier/Courier.swift',courier),('courier/project.yml',project),('courier/EstuaryShift.epub',donor)):
        f=out/name;f.parent.mkdir(parents=True,exist_ok=True)
        with f.open('xb') as dest:dest.write(raw)
