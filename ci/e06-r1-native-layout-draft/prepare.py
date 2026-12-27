"""Prepare exact disposable R1 real-Files UI diagnostic with no product patch."""
import argparse,ast,hashlib,importlib.util,json,os,subprocess as sp,sys,tempfile,types
from pathlib import Path
HERE=Path(__file__).resolve().parent
ACT='e6cc0a10fb8b574008fbfd457546e73d837dbfc4';ACT_TREE='f9aa4466525ff5c683dd1d372f6cb1531467ae1a'
REVIEW='d1f9fadd7c94ddf465b48a4b5cc3efa83161cb4e';REVIEW_TREE='a0d544ed6030892d1b6f0b2b6340f29a868c8492'
SCOPE='ci/e06-r1-compile-only-draft/scope.py';SCOPE_SHA='b30598df2f320e0568467c809017df1b22c35872c2dcab03cca5e790286d4cc4'
FIXTURE='f0ddad0c0292767329da59d3e3939d3c7475906465e5ec69a6e75c0aed72568e'
BASE_MAP='390a7c77c185d853f6b299b000fbebe9ba867e8384de8b12efea3500be5b18af'
TEST='DuoReaderUITests/E06R1NativeLayoutTests.swift'
TEST_SHA='2f005f201f7746e41e62863498e8b6fc2bbe18c94d63126247aee81fc9b9585e'
FULL_MAP='f26ae696d6dfbab8d8879e54ea63a5d3d4d89e3e84cea5c3f9d556b303928b04'
DONOR_SHA={'Courier.swift':'984f77f445926cf55108c04529e7125625f2b9d5724ab916fc98b5cd9dd4a816','project.yml':'3c8b221c9cc42f9171c87ac2c9af28ac1490b535d6fb5dacd4696fec7950933b','valid.epub':FIXTURE}
PINS={
 'ci/epub-d09/EPUBRootTests.swift':'08974b677712118207f285e2422f404f49163a6e60657a7f94d8cfc3346ce3ed',
 'ci/epub-d09/Courier.swift':'1057514e8ae62fd94c7deec1794ccd7d3ca63cab8dd3c81ee49fe6394e50910a',
 'ci/epub-d09/project.yml':'6c6503910d3f3c932f6febb590b46b244448af18b63b659c88737d3d5113d13a',
 'ci/pdf-dual-picker-draft/root_ready.py':'21d64d628ce2ad4b530926bf834949c0c717cd4fee8ec820b1d649f4bdead877',
 'ci/share-persistence-draft/save_root.swift.txt':'02ba2a47cb855a17686b5ce71ec1faf3cf7e3b30de36f6632068487c8c0bc0c0',
 'ci/epub-chapter-provenance-v2-draft/make_fixtures.py':'c3d9973317cf33487834fff6e59abd562c319db7b0955d908163aaf0917fb8f5',
}
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def exact(repo,path,h,ref=ACT):
 raw=git(repo,'show',ref+':'+path);p=repo/path
 need(p.is_file() and p.resolve()==p and p.read_bytes()==raw==git(repo,'show','HEAD:'+path) and sha(raw)==h,'exact frozen source '+path)
 return raw
def once(s,a,b):need(s.count(a)==1,'exact source transform anchor');return s.replace(a,b)
def derive_test(repo):
 original=exact(repo,'ci/epub-d09/EPUBRootTests.swift',PINS['ci/epub-d09/EPUBRootTests.swift']).decode()
 prefix=original.split('    private func atRoot(',1)[0]
 prefix=once(prefix,'final class EPUBRootTests: XCTestCase','final class E06R1NativeLayoutTests: XCTestCase')
 prefix=once(prefix,'print("D09", stage, Date().timeIntervalSince1970)','print("E06_R1", stage, Date().timeIntervalSince1970)')
 raw=exact(repo,'ci/pdf-dual-picker-draft/root_ready.py',PINS['ci/pdf-dual-picker-draft/root_ready.py'])
 assignments=[x for x in ast.parse(raw).body if isinstance(x,ast.Assign) and len(x.targets)==1 and isinstance(x.targets[0],ast.Name) and x.targets[0].id=='READER_ROOT'];need(len(assignments)==1,'exact semantic picker helper')
 helper=ast.literal_eval(assignments[0].value)
 helper=once(helper,'["HarborMixed", "Harbor-text"].contains(name)','name == "valid"')
 save=exact(repo,'ci/share-persistence-draft/save_root.swift.txt',PINS['ci/share-persistence-draft/save_root.swift.txt']).decode().split('    private func verifyOriginalSource(',1)[0]
 save=once(save,'private func saveRoot(_ host: XCUIApplication) -> Bool','private func saveRoot(_ host: XCUIApplication, _ name: String) -> Bool')
 save=once(save,'document(host).firstMatch','document(host, name).firstMatch')
 save=once(save,'let foreign = ["Browse", "浏览", "Recents", "最近项目", "Shared", "共享"]','let foreign = browseLabels + otherRoots')
 route=original.split('    private func document(',1)[1].split('    func testExportEPUBSpineAndReopen()',1)[0]
 route='    private func document('+route
 route=once(route,'private func document(_ host: XCUIApplication)','private func document(_ host: XCUIApplication, _ name: String)')
 need(route.count('^PocketOrbit')==2,'exact document title matches');route=route.replace('^PocketOrbit','^valid')
 route=once(route,'private func pick(_ host: XCUIApplication, _ stage: String, returned: XCUIElement)','private func pick(_ host: XCUIApplication, _ stage: String, _ name: String, returned: XCUIElement)')
 route=once(route,'        readerRoot(host, stage)','        guard readerRoot(host, stage, name) else { return }')
 route=once(route,'let items = document(host)','let items = document(host, name)')
 route=once(route,'        mark(stage + "-select")','''        XCTAssertFalse(hasNavigationTitle(host, browseLabels + otherRoots))
        XCTAssertFalse(hasLocationOffer(host))
        XCTAssertTrue(hasNavigationTitle(host, local) || named(host.staticTexts, local).exists)
        mark(stage + "-select")''')
 out=prefix+helper+save+route+(HERE/'UITail.swift.in').read_text()
 need('PocketOrbit' not in out and 'testExportEPUBSpineAndReopen' not in out,'only R1 distinct new case')
 return out.encode()
def reconstruct(repo,ref):
 repo=Path(repo).resolve();need(git(repo,'rev-parse','HEAD').decode().strip()==ref,'exact source checkout')
 for c,t in ((ACT,ACT_TREE),(REVIEW,REVIEW_TREE)):
  need(git(repo,'rev-parse',c+'^{tree}').decode().strip()==t,'actual exact source tree');git(repo,'merge-base','--is-ancestor',c,ref)
 raw=exact(repo,SCOPE,SCOPE_SHA);m=types.ModuleType('r1_native_scope');m.__file__=str(repo/SCOPE);exec(compile(raw,m.__file__,'exec'),m.__dict__)
 # All existing R1 App/Share/XCT source bytes stay exact except one new test.
 rows=m.source_rows(repo);need(len(rows)==133 and sha(canon({n:sha(b) for n,b in rows.items()}))==BASE_MAP and TEST not in rows,'exact actual compiled base source')
 test=derive_test(repo);need(sha(test)==TEST_SHA,'exact new distinct XCTest source');rows[TEST]=test
 donor={}
 for n in ('Courier.swift','project.yml'):
  p='ci/epub-d09/'+n;old=exact(repo,p,PINS[p]).decode()
  donor[n]=old.replace('PocketOrbit','valid').encode()
  need(donor[n].decode().replace('valid','PocketOrbit')==old,'exact donor basename-only transform')
 with tempfile.TemporaryDirectory() as t:
  p='ci/epub-chapter-provenance-v2-draft/make_fixtures.py';exact(repo,p,PINS[p])
  sp.run([sys.executable,'-I','-B',str(repo/p),t],check=True,timeout=60)
  donor['valid.epub']=(Path(t)/'valid.epub').read_bytes()
 need(sha(donor['valid.epub'])==FIXTURE,'exact actual parsed synthetic original')
 full={n:sha(b) for n,b in rows.items()};need(sha(canon(full))==FULL_MAP and {n:sha(b) for n,b in donor.items()}==DONOR_SHA,'exact disposable assembly and donor');targets=m.targets(full)
 need(len(full)==134 and {k:len(v) for k,v in targets.items()}=={'DuoReader':84,'BookShare':2,'DuoReaderUITests':17},'exact native build source scope')
 manifest=dict(baseMap=BASE_MAP,fullMap=sha(canon(full)),case='DuoReaderUITests/E06R1NativeLayoutTests/testFilesPassiveLayoutComparison',
  sourceSHA256=full,donor={n:sha(b) for n,b in donor.items()},targetSources={k:dict(count=len(v),pathsSHA256=sha(canon(v))) for k,v in targets.items()},scope='R1 layout observation only; no source range/reading/offer')
 return rows,donor,manifest
def prepare(repo,ref,out):
 repo,out=Path(repo).resolve(),Path(out).resolve();need(not out.exists() and not out.is_relative_to(repo) and not repo.is_relative_to(out),'fresh disjoint staging')
 rows,donor,m=reconstruct(repo,ref);out.mkdir(mode=0o700)
 for folder,values in (('app',rows),('donor',donor)):
  for n,b in values.items():
   p=out/folder/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b);p.chmod(0o644)
 (out/'manifest.json').write_bytes(canon(m))
 return m
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--ref',required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
 m=prepare(a.repo,a.ref,a.out);print(json.dumps({k:v for k,v in m.items() if k!='sourceSHA256'},sort_keys=True))
