"""Exact separate F05 seeded actual UI source, no native action."""
import argparse,base64,hashlib,importlib.util,io,json,os,subprocess as sp,tarfile,uuid
from pathlib import Path
HERE=Path(__file__).resolve().parent
FOLDER='ci/f05-direct-topic-ui-draft';SOURCE='ci/f05-direct-topic-source-draft';FREEZE='078d29d84bf12ff9511c70002a9b97445f40bdc9';TREE='5b63ef15bb3cc5f2c0db96dd075bf59ef0534551'
OLD='ci/combined36-purge-filelist-draft/run.py';F04='ci/f04-native-35-draft/prepare.py'
PINS={OLD:'727d335e9a7eefe2ce1611f07ef56c37880b9e2df051940fc72bebfd728b3c75',F04:'63c9a9816c3d9e5ed0533602d5c364b442b16f0b43061eb4e7ff485cf2ad8b19',
 SOURCE+'/prepare.py':'43762b0d7ff3fc78b16c986cfdd53b640369f9d795639ffc30f8afcff1115114',
 SOURCE+'/topic-source.patch':'06871978866bfd5febf61b69d2b33ccb52814d33e19f50ef088e3672566ab8ba',
 SOURCE+'/AtlasTopicSourceRoute.swift':'e112b90e40396883738dd8a840056617ee68ead42f8d3ef8f79473b40bd6cca2'}
TREES={'DuoReader':'8ea0ffc25fa892ca1a5c6b058884e0c1a1123d77','DuoReaderUITests':'94ea71ebeeb7c80da0c5053796b2222889d59a48','Config':'31635d163fc451855eac1e77326705614c9f8878','Share':'61fabad13dfece066b15583141b9cd2165f5cc26','project.yml':'47d92dcd7ac9ba7f3fd97ba1743bf7adc9cdec94'}
OLD_MAP='29ff3025ee7fa8f480c8257e0d1c27defbd748b84c8053aa3f7c4a730beb8d3f';NEW_MAP='36b4a8f5f15e465eff279bf420ea02630d92cfe7317e4b2cd9cfc8a871d62c98'
STAR='DuoReader/StarAtlas.swift';HELPER='DuoReader/AtlasTopicSourceRoute.swift';APP='DuoReader/DuoReaderApp.swift';STORE='DuoReader/CollectionStore.swift'
FIXTURE='DuoReader/F05DirectTopicFixture.swift';TEST='DuoReaderUITests/F05DirectTopicTests.swift'
FIXTURE_SRC='F05DirectTopicFixture.swift.in';TEST_SRC='F05DirectTopicTests.swift.in'
FIXTURE_SHA='44c6a16332077499d24e3f975721747079af413a43b42d3ccfae8be9faf454b0';TEST_SHA='0278a0e7f98689a22f0f3cbd07626826e617ce6ecb049daba1a011ed61d8eb1c'
CASE='DuoReaderUITests/F05DirectTopicTests/testDirectSourceChooser'
ORIGINALS=('a08a203b7bcadadb21d57ee1f11727211a53279dc907995d7040532271ae6fe2', '3c09063abdf48f8895bbfbf22f84ae3157e44a40cec342e71afa9f79333e0b5e', 'fb8d4736c424eee52e6c9505d1d56592e2e80a557bf0c9984fccaf0d57537161')
POST={'DuoReader/CollectionStore.swift': '18546631921d51d96d8ef7424f82752dc1dd8a5568d5d7d33d772dca2c8fda2c', 'DuoReader/DuoReaderApp.swift': 'ae61a2b27b6bb92d770812f9143e84440e124f40a6cead124206a5b5b228d61d', 'DuoReader/StarAtlas.swift': 'd360d1d7c6b0702aa9efd8ef1efca522e6385103c207458932f077690ca32e10', 'DuoReader/F05DirectTopicFixture.swift': '468807444628c1683b4309effed47dd2fb16c57b0af4800161a8f177934a6f65', 'DuoReaderUITests/F05DirectTopicTests.swift': 'b410ba7b58b61320e23721a03dd47e5991176127f95f63302f645f66e0332b7b'}
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def mapsha(rows):return sha(json.dumps(rows,sort_keys=True,separators=(',',':')).encode())
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def exact(repo,ref,path):
    p=repo/path;raw=git(repo,'show',ref+':'+path);need(p.resolve()==p and p.read_bytes()==raw and sha(raw)==PINS[path],'exact source '+path);return raw
def module(repo,ref,path,name):
    exact(repo,ref,path);spec=importlib.util.spec_from_file_location(name,repo/path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def local(name,digest):
    p=HERE/name;raw=p.read_bytes();need(p.resolve()==p and sha(raw)==digest,'exact UI source '+name);return raw
def once(s,a,b):need(s.count(a)==1,'exact UI anchor '+a[:80]);return s.replace(a,b)
def render(repo,ref):
    repo=Path(repo).resolve();need(git(repo,'rev-parse','HEAD').decode().strip()==ref and Path.cwd().resolve()==repo,'exact diagnostic checkout')
    git(repo,'merge-base','--is-ancestor',FREEZE,ref);need(git(repo,'rev-parse',FREEZE+'^{tree}').decode().strip()==TREE,'exact F05 product source freeze')
    for path in PINS:
        raw=exact(repo,ref,path);need(git(repo,'show',FREEZE+':'+path)==raw,'reviewed frozen support '+path)
    old=module(repo,ref,OLD,'f05_actual36');_,_,_,_,_,previous,_,prior_map,_,_,_=old.load(repo,ref)
    initial,final=previous.reconstruct(repo,ref);need(len(final)==36 and mapsha(prior_map)==OLD_MAP and {n:sha(b) for n,b in final.items()}==prior_map,'actual prior combined36')
    source=module(repo,ref,SOURCE+'/prepare.py','f05_exact_delta')
    final[STAR]=source.transform(final[STAR],exact(repo,ref,SOURCE+'/topic-source.patch'));final[HELPER]=exact(repo,ref,SOURCE+'/AtlasTopicSourceRoute.swift')
    need(len(final)==37 and mapsha({n:sha(b) for n,b in final.items()})==NEW_MAP,'exact independent F05 product37')
    for n,h in TREES.items():need(git(repo,'rev-parse',ref+':'+n).decode().strip()==h,'formal product tree '+n)
    need(not git(repo,'status','--porcelain','--',*TREES),'dirty formal source')
    rows={}
    with tarfile.open(fileobj=io.BytesIO(git(repo,'archive','--format=tar',ref,*TREES)),mode='r:') as t:
        for item in t:
            p=Path(item.name);need(not p.is_absolute() and '..' not in p.parts and p.parts[0] in TREES,'archive path')
            if item.isdir():continue
            need(item.isfile() and item.name not in rows,'archive member');rows[item.name]=t.extractfile(item).read()
    for n,h in initial.items():need((sha(rows[n]) if n in rows else None)==h,'exact formal preimage '+n)
    need(HELPER not in rows and FIXTURE not in rows and TEST not in rows,'new diagnostic paths absent')
    rows.update(final);prior=dict(rows)
    rows[APP]=once(rows[APP].decode(),'if ProcessInfo.processInfo.arguments.contains("-staticFacingPages") {','if ProcessInfo.processInfo.arguments.contains("-f05DirectTopicFixture") {\n                F05DirectTopicFixture().environmentObject(collection)\n            } else if ProcessInfo.processInfo.arguments.contains("-staticFacingPages") {').encode()
    anchor='private let root: URL = {\n        #if targetEnvironment(simulator)'
    rows[STORE]=once(rows[STORE].decode(),anchor,anchor+'\n        if ProcessInfo.processInfo.arguments.contains("-f05DirectTopicFixture") {\n            return URL.applicationSupportDirectory.appendingPathComponent("IsolatedF05TopicSource", isDirectory: true)\n        }').encode()
    anchor='        .sheet(isPresented: $showCitations) {'
    rows[STAR]=once(rows[STAR].decode(),anchor,'        .safeAreaInset(edge: .bottom) {\n            if ProcessInfo.processInfo.arguments.contains("-f05DirectTopicFixture"), let citationStore {\n                F05DirectTopicFault(store: citationStore)\n            }\n        }\n'+anchor).encode()
    e=module(repo,ref,F04,'reviewed_deterministic_epub_seed')
    north=e.epub(['灯塔与航线记录北岸。','夏日旧笺。']);south=e.epub(['灯塔与航线记录南岸。','夏日旧笺。']);changed=e.epub(['灯塔与航线记录南岸。','冬日旧笺。'])
    digests=tuple(sha(v) for v in (north,south,changed));need(len(set(digests))==3 and len(south)==len(changed),'exact distinct equal-length seed bytes')
    if ORIGINALS:need(digests==ORIGINALS,'exact deterministic fixture source')
    fixture=local(FIXTURE_SRC,FIXTURE_SHA).decode()
    for token,raw in (('__NORTH__',north),('__SOUTH__',south),('__CHANGED__',changed)):fixture=once(fixture,token,base64.b64encode(raw).decode())
    rows[FIXTURE]=fixture.encode()
    test=local(TEST_SRC,TEST_SHA).decode();test=once(test,'__NORTH_ID__',digests[0]);test=once(test,'__SOUTH_ID__',digests[1]);rows[TEST]=test.encode()
    delta={n:sha(b) for n,b in rows.items() if prior.get(n)!=b};need(set(delta)=={APP,STORE,STAR,FIXTURE,TEST},'exact isolated diagnostic delta')
    if POST:need(delta==POST,'exact diagnostic postimages')
    return rows,dict(sourceCommit=ref,productF05_37={n:sha(b) for n,b in final.items()},diagnosticDelta=delta,fixtureOriginals=list(digests),case=CASE,scope='isolated seeded native direct chooser only')
def prepare(repo,out):
    repo,out=map(lambda x:Path(x).resolve(),(repo,out));need(not os.path.lexists(out) and not out.is_relative_to(repo) and not repo.is_relative_to(out),'fresh disjoint UI build output')
    ref=git(repo,'rev-parse','HEAD').decode().strip();rows,m=render(repo,ref);out.mkdir(mode=0o700)
    for n,b in rows.items():
        p=out/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b);p.chmod(0o644)
    m['sourceSHA256']={n:sha(b) for n,b in rows.items()};(out/'source-manifest.json').write_text(json.dumps(m,sort_keys=True,separators=(',',':')))
    return m
def command_plan(build,udid,result):
    need(str(uuid.UUID(udid)).upper()==udid,'exact simulator UUID');build,result=map(lambda x:Path(x).resolve(),(build,result));need(not result.is_relative_to(build),'private result separate from source')
    args=['-destination','platform=iOS Simulator,id='+udid,'-configuration','Debug','IPHONEOS_DEPLOYMENT_TARGET=27.3','CODE_SIGNING_ALLOWED=YES','CODE_SIGN_IDENTITY=-','ARCHS=arm64','ONLY_ACTIVE_ARCH=YES']
    plan=build/'build/Build/Products/DuoReader_iphonesimulator27.3-arm64.xctestrun'
    return [['xcodegen','generate'],['xcodebuild','build-for-testing','-quiet','-project','DuoReader.xcodeproj','-scheme','DuoReader','-derivedDataPath','build',*args],['xcodebuild','test-without-building','-xctestrun',str(plan),'-destination','platform=iOS Simulator,id='+udid,'-parallel-testing-enabled','NO','-resultBundlePath',str(result),'-only-testing:'+CASE]]
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--repo',required=True,type=Path);p.add_argument('--out',required=True,type=Path);a=p.parse_args();m=prepare(a.repo,a.out);print('F05 DIRECT CHOOSER UI SOURCE ONLY',len(m['sourceSHA256']),len(m['diagnosticDelta']))
