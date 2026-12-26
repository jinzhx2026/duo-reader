"""Exact 35-source F04 isolated diagnostic preparation. No native/CI execution."""
import argparse,base64,hashlib,importlib.util,io,json,os,subprocess as sp,sys,tarfile,uuid,zipfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE='b5f16f70f01291995838e336555961c99cd3cb52'
CHECK='ci/combined35-compile-draft/check.py';MANIFEST='ci/combined35-compile-draft/manifest.json'
PINS={CHECK:'86581f0944f1df87f21260de91ebacf4caf3f8567a80ab040765daa52592c73a',MANIFEST:'5cb0ba4cec2546ba3c44471f2588cb10f8329af4e5c445fe1ef2e8c49f9af261','ci/CitationFaultControls.swift':'715130d2db23973b2eded7571aee5bf78543f7ab8ae9cc3d66dce9c2e92f5d5e','ci/CitationReaderFixture.swift':'0839e86f93c8e87bee83bf23f8e1d02d4eb496c872a0a024422179f754686c4e','ci/store_index.sh':'7b88f88170ae64dc70de0b719498c57c088dacae1ac0cbcd0ce6e43591d6c909','ci/f04-decision-failclosed-draft/DecisionFailClosedTests.swift':'d615466234a38069023394df939a2b8fc2c81a41a9b03928e4c30b8eabbd723a','ci/f04-decision-failclosed-draft/DecisionFileFaultControls.swift':'a3101e9d8395bf4f74029fe7ac727bee71d3fea86d636e2c4106cb54298db246'}
TREES={'DuoReader':'8ea0ffc25fa892ca1a5c6b058884e0c1a1123d77','DuoReaderUITests':'94ea71ebeeb7c80da0c5053796b2222889d59a48','Config':'31635d163fc451855eac1e77326705614c9f8878','Share':'61fabad13dfece066b15583141b9cd2165f5cc26','project.yml':'47d92dcd7ac9ba7f3fd97ba1743bf7adc9cdec94'}
CASES=('DuoReaderUITests/DecisionFailClosedTests/testUnreadableDecisionHidesManualGroup','DuoReaderUITests/DecisionFailClosedTests/testInterruptedSuggestionSheetReopen')
POST={'DuoReader/CitationBrowser.swift':'a34cc0f05646f83a85f29186642b78f16b08135de719c529938a8e8e86f2d5f1','DuoReader/CollectionStore.swift':'9b0c4fb3e9e52d2e68ff677700a9ea2f60d3ed01aa2913cba15389ffba28e27b','DuoReader/DecisionFileFaultControls.swift':'a3101e9d8395bf4f74029fe7ac727bee71d3fea86d636e2c4106cb54298db246','DuoReader/DuoReaderApp.swift':'50ad77031f802d47464a58aca25c6f4a00a3111f3b90ee09ab16b6d07c776cfe','DuoReader/F04AcceptanceFixture.swift':'87451d3dabf8c78c890d3999ce6b876d27daedcaa10456f7a1baa7309f71888a','DuoReaderUITests/DecisionFailClosedTests.swift':'0a487e242471132fcda469311f779d15ba1208e806ab6ee5ea67a3b4c7331358'}
ORIGINALS=('6e7e33b995061981b568a87ccae556b2e9c83f3a215d313eaef70db18daf1f6f','47ca86b8f56f08a27762b7ae0ff2d8cd9f6de9979d862815220418cb5f919784')
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(repo,*args):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*args],timeout=120)
def once(src,old,new):need(src.count(old)==1,'exact diagnostic anchor drift');return src.replace(old,new,1)
def read_pinned(repo,path):
    p=repo/path;need(p.is_file() and p.resolve()==p and sha(p.read_bytes())==PINS[path],'reviewed support drift '+path);return p.read_bytes()
def epub(lines):
    # Exact three fixed historical glossary sentences, deterministic self-authored EPUB.
    files={'mimetype':'application/epub+zip','META-INF/container.xml':'<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile full-path="book.opf" media-type="application/oebps-package+xml"/></rootfiles></container>','book.opf':'<package xmlns="http://www.idpf.org/2007/opf" version="2.0" unique-identifier="id"><metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:identifier id="id">garden</dc:identifier><dc:title>菜园</dc:title><dc:language>zh</dc:language></metadata><manifest><item id="a" href="page.xhtml" media-type="application/xhtml+xml"/></manifest><spine><itemref idref="a"/></spine></package>','page.xhtml':'<html xmlns="http://www.w3.org/1999/xhtml"><head><title>菜园</title></head><body>'+''.join('<p>'+x+'</p>' for x in lines)+'</body></html>'}
    stream=io.BytesIO()
    with zipfile.ZipFile(stream,'w',compression=zipfile.ZIP_STORED) as z:
        for name,value in files.items():
            entry=zipfile.ZipInfo(name,date_time=(1980,1,1,0,0,0));entry.compress_type=zipfile.ZIP_STORED;entry.create_system=0
            z.writestr(entry,value.encode())
    return stream.getvalue()
def exact_combined(repo,ref):
    # Existing verifier requires its root cwd for shared modules.
    need(Path.cwd().resolve()==repo,'invoke from exact repository root')
    for p in PINS:
        raw=read_pinned(repo,p);need(git(repo,'show',ref+':'+p)==raw,'tracked support mismatch '+p)
    git(repo,'merge-base','--is-ancestor',BASE,ref)
    spec=importlib.util.spec_from_file_location('combined35_f04',repo/CHECK);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    _,_,_,overlay,manifest,_,_=m.load(repo,ref);initial,final=overlay.reconstruct(repo,ref)
    need(len(final)==35 and {p:sha(v) for p,v in final.items()}==manifest['final'],'combined35 postimage drift')
    return initial,final

def render(repo,ref):
    initial,final=exact_combined(repo,ref)
    for p,d in TREES.items():need(git(repo,'rev-parse',ref+':'+p).decode().strip()==d,'formal source tree drift '+p)
    need(not git(repo,'status','--porcelain','--',*TREES),'dirty formal source')
    raw=git(repo,'archive','--format=tar',ref,*TREES);rows={}
    with tarfile.open(fileobj=io.BytesIO(raw),mode='r:') as t:
        for e in t:
            p=Path(e.name);need(not p.is_absolute() and '..' not in p.parts and p.parts[0] in TREES,'archive path')
            if e.isdir():continue
            need(e.isfile() and e.name not in rows,'archive member');rows[e.name]=t.extractfile(e).read()
    for p,d in initial.items():need((sha(rows[p]) if p in rows else None)==d,'combined formal preimage '+p)
    rows.update(final);prepared=dict(rows)
    # Actual app and store path wiring only in isolated simulator diagnostic.
    app='DuoReader/DuoReaderApp.swift';store='DuoReader/CollectionStore.swift';browser='DuoReader/CitationBrowser.swift'
    rows[app]=once(rows[app].decode(),'if ProcessInfo.processInfo.arguments.contains("-staticFacingPages") {','if ProcessInfo.processInfo.arguments.contains("-f04AcceptanceFixture") {\n                F04AcceptanceFixture().environmentObject(collection)\n            } else if ProcessInfo.processInfo.arguments.contains("-staticFacingPages") {').encode()
    anchor='private let root: URL = {\n        #if targetEnvironment(simulator)'
    rows[store]=once(rows[store].decode(),anchor,anchor+'\n        if ProcessInfo.processInfo.arguments.contains("-f04AcceptanceFixture") {\n            return URL.applicationSupportDirectory.appendingPathComponent("IsolatedF04Invalid", isDirectory: true)\n        }').encode()
    anchor='        .task(id: request) {'
    rows[browser]=once(rows[browser].decode(),anchor,'        .safeAreaInset(edge: .bottom) {\n            if ProcessInfo.processInfo.arguments.contains("-f04AcceptanceFixture") && ProcessInfo.processInfo.arguments.contains("-f04DecisionFault") {\n                DecisionFileFaultControls(store: store)\n            }\n        }\n'+anchor).encode()
    historical=read_pinned(repo,'ci/CitationFaultControls.swift').decode()
    start='    private static func id(_ bytes: Data) -> String {';end='    private func replace(_ side: String, restore: Bool) throws {'
    need(historical.count(start)==historical.count(end)==1,'seed extraction anchor')
    seed=historical[historical.index(start):historical.index(end)].rstrip()
    need('VolumeSnapshot.open(source)' in seed and 'collection.change' in seed and 'record.save' in seed and 'store.recover' not in seed,'actual historical seed drift')
    left=epub(['番茄又称西红柿。','光合作用的英文是 photosynthesis。','苹果是一种水果。']);right=epub(['西红柿又称番茄。','Photosynthesis means 光合作用。','苹果是一家科技公司。'])
    fixture=(HERE/'Fixture.swift.in').read_text();fixture=once(fixture,'__EXACT_SEED_FUNCTIONS__',seed);fixture=once(fixture,'__LEFT__',base64.b64encode(left).decode());fixture=once(fixture,'__RIGHT__',base64.b64encode(right).decode())
    rows['DuoReader/F04AcceptanceFixture.swift']=fixture.encode()
    rows['DuoReader/DecisionFileFaultControls.swift']=read_pinned(repo,'ci/f04-decision-failclosed-draft/DecisionFileFaultControls.swift')
    test=read_pinned(repo,'ci/f04-decision-failclosed-draft/DecisionFailClosedTests.swift').decode()
    test=once(test,'app.launchArguments = ["-storeProbe",','app.launchArguments = ["-f04AcceptanceFixture",')
    # Both cases finish with independent actual persisted-state verification in new process.
    anchor='        app.terminate()\n    }';need(test.count(anchor)==2,'exact end-of-case anchor')
    test=test.replace(anchor,'''        app.terminate(); XCTAssertTrue(app.wait(for: .notRunning, timeout: 15))
        app.launchArguments = ["-f04AcceptanceFixture", "-f04After"]
        app.launch()
        XCTAssertTrue(app.staticTexts["citation-unchanged"].waitForExistence(timeout: 30), app.debugDescription)
        app.terminate()
    }''')
    rows['DuoReaderUITests/DecisionFailClosedTests.swift']=test.encode()
    delta={p for p,b in rows.items() if prepared.get(p)!=b};need(delta==set(POST) and {p:sha(rows[p]) for p in delta}==POST and (sha(left),sha(right))==ORIGINALS,'diagnostic delta/postimages drift')
    return rows,dict(sourceCommit=ref,combined35={p:sha(v) for p,v in final.items()},diagnosticDelta={p:sha(rows[p]) for p in sorted(delta)},fixtureOriginals=[sha(left),sha(right)],cases=CASES,scope='isolated seeded native fixture only')
def prepare(repo,dest):
    repo=Path(repo).resolve();dest=Path(dest).resolve();need(not dest.exists() and not dest.is_relative_to(repo) and not repo.is_relative_to(dest),'fresh disjoint diagnostic root')
    ref=git(repo,'rev-parse','HEAD').decode().strip();rows,manifest=render(repo,ref);dest.mkdir(mode=0o700)
    for p,b in rows.items():
        f=dest/p;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(b);f.chmod(0o644)
    manifest['sourceSHA256']={p:sha(b) for p,b in rows.items()}
    (dest/'source-manifest.json').write_text(json.dumps(manifest,sort_keys=True,separators=(',',':')))
    return manifest
def command_plan(build,udid,case,result):
    """Dormant one-case commands for a caller-owned fresh dedicated simulator.
    Never dispatch. Separate fresh installation per case, no reuse of seeds.
    """
    need(case in CASES and str(uuid.UUID(udid)).upper()==udid,'exact F04 case/device identity')
    build=Path(build).resolve();result=Path(result).resolve();need(not result.is_relative_to(build),'private result separate from source')
    args=['-destination','platform=iOS Simulator,id='+udid,'-configuration','Debug','IPHONEOS_DEPLOYMENT_TARGET=27.3','CODE_SIGNING_ALLOWED=YES','CODE_SIGN_IDENTITY=-','ARCHS=arm64','ONLY_ACTIVE_ARCH=YES']
    plan=build/'build/Build/Products/DuoReader_iphonesimulator27.3-arm64.xctestrun'
    return [['xcodegen','generate'],['xcodebuild','build-for-testing','-quiet','-project','DuoReader.xcodeproj','-scheme','DuoReader','-derivedDataPath','build',*args],['xcodebuild','test-without-building','-xctestrun',str(plan),'-destination','platform=iOS Simulator,id='+udid,'-parallel-testing-enabled','NO','-resultBundlePath',str(result),'-only-testing:'+case]]
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--repo',required=True,type=Path);p.add_argument('--out',required=True,type=Path);a=p.parse_args();m=prepare(a.repo,a.out);print('F04 COMBINED35 SOURCE ONLY',len(m['sourceSHA256']),len(m['diagnosticDelta']))
