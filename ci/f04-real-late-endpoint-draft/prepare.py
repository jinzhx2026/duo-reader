"""Exact selected37 + private simulator-only overlay and genuine Files donors; no App/native."""
import argparse,ast,hashlib,json,os,subprocess as sp,types
from pathlib import Path
import contract as c
FREEZE='c405f47cfaefef30e0d9844ee43aa9f2d3b777d6';TREE='51dfa47f7e894a5436c84e295e101b72bb57a55a'
BASE='ci/f04-selected37-source-draft/scope.py';BASE_SHA='4826fb3890d26d55dd408e17ee9c7a0e48964e4479c579acf564d8eca00998d3'
PINS={
 'ci/txt-passage-d09/FilesPassageTests.swift':'93822b946c6419ecfee5a75bee1c1c96ffbca853274b6127eba1011bb46fc9ac',
 'ci/duo-files-picker-draft/picker_prepare.py':'05e46975542b09d95505939fd88239ca1673d0bae415344f173a39bd461df7ec',
 'ci/share-persistence-draft/save_root.swift.txt':'02ba2a47cb855a17686b5ce71ec1faf3cf7e3b30de36f6632068487c8c0bc0c0',
 'ci/d09/Donor/Courier.swift':'e19ed3bee49633996e1e7336b91c725b6a6360ea4f271096a087dee42ff2d2d0',
 'ci/d09/Donor/project.yml':'eb5cb70cff8641a3cf0a106f1acd940ea0128990ed36f932211deaf00360d157',
 'ci/knowledge-two-files-ui-draft/KnowledgeRoute.swift.in':'03eab69774580995a1608a0fb41a8512ee75dbc34eb0d3752da44338e1cca6c8'}
EXPECTED={
 'product/DuoReader/CitationReview.swift':'2d5780e95df22cc598e6ce7e99d2a1170d59843c5000821aaedd9e7883b34088',
 'product/DuoReaderUITests/F04LateEndpointTests.swift':'fc459736f3dd64166766835ce378e834de71f8a6c71063b43229e7c69fbf6422',
 'donors/A/Courier.swift':'0d8cd34a7e0840b748e94f8aae1f3160355c8d307d8c2a47c303956f89c66a21',
 'donors/A/project.yml':'04ae60faf936fe435c29d808d6e409e1ad2cded4415678e2be04df04961865f9',
 'donors/B/Courier.swift':'858b9991b6fbc9ec8aed9ee97d0cb23fcd2fc54ad251f994a2a82399b50b2427',
 'donors/B/project.yml':'5e6f2def3268565ee7c037e6360bf9f89539ed5416b73e54dc3a5e3c51368446',
 'donors/C/Courier.swift':'6623e59670693c1aed12c04487b58fd154fa2c0aedf9a6a55a1812ab54afc8b5',
 'donors/C/project.yml':'9cf0cc74cc6df026cefba4443313d8c9e69b382abef610546cb0608abfa82d73',
}
PRODUCT_MAP='f714f61e4896fb24991d173c8bdcf3023e8e41559a7496e35c6c300c0a1c4e4e'
HERE=Path(__file__).resolve().parent
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def exact(repo,n,h,ref='HEAD'):
 p=repo/n;raw=p.read_bytes();c.need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and c.sha(raw)==h and raw==git(repo,'show',ref+':'+n)==git(repo,'show','HEAD:'+n),'exact input '+n);return raw
def once(raw,a,b):
 c.need(raw.count(a)==1,'exact source transform anchor');return raw.replace(a,b)
def transform(raw):
 c.need(c.sha(raw)=='b8f2d7dcd59d0d16139b9413a0bbb72f81f752cbc4de4e4795885ccfbbd742d5','exact selected37 CitationReview')
 probe=(HERE/'Probe.swift.in').read_text();c.need(probe.count('@KEYS@')==1,'exact fixture key marker')
 probe=probe.replace('@KEYS@',json.dumps(list(c.KEYS),ensure_ascii=False))
 raw=once(raw,b'import Foundation\n',b'import Foundation\n#if DEBUG && targetEnvironment(simulator)\nimport CryptoKit\n#endif\n')
 raw=once(raw,b'            var live = [String: (CollectionPassages.Source, VolumeSnapshot)]()\n',b'            var live = [String: (CollectionPassages.Source, VolumeSnapshot)]()\n#if DEBUG && targetEnvironment(simulator)\n            var probeChecked = false\n#endif\n')
 raw=once(raw,b'                    live[source.key] = (source, opened)\n',b'                    live[source.key] = (source, opened)\n#if DEBUG && targetEnvironment(simulator)\n                    if !probeChecked {\n                        guard await F04LateEndpointProbe.awaitRelease(source, opened, book, candidates: candidates, matching: pair) else { return [] }\n                        probeChecked = true\n                    }\n#endif\n')
 return raw+b'\n'+probe.encode()
def render_donors(inputs):
 result={}
 for role,title,text in c.ROWS:
  raw=inputs['ci/d09/Donor/Courier.swift'];raw=once(raw,'private let payload = Data("落潮时分，白鹭停在石桥尽头。\\n木船绕过浅滩，驶向灯塔。\\n".utf8)'.encode(),('private let payload = Data('+json.dumps(text,ensure_ascii=False)+'.utf8)').encode())
  raw=once(raw,b'private let filename = "OrbitHarbor.txt"',('private let filename = "'+title+'.txt"').encode())
  proj=once(inputs['ci/d09/Donor/project.yml'],b'PRODUCT_BUNDLE_IDENTIFIER: com.jin.orbitcourier',('PRODUCT_BUNDLE_IDENTIFIER: com.jin.f04late.'+role.lower()).encode())
  result[role+'/Courier.swift']=raw;result[role+'/project.yml']=proj
 return result
def render_route(inputs):
 p=inputs['ci/txt-passage-d09/FilesPassageTests.swift'].decode().split('    private func atRoot(',1)[0]
 p=once(p,'final class FilesRootTests: XCTestCase','final class F04LateEndpointTests: XCTestCase')
 tree=ast.parse(inputs['ci/duo-files-picker-draft/picker_prepare.py'].decode())
 rows=[n for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='READER_ROOT' for t in n.targets)]
 c.need(len(rows)==1,'exact native Files helper')
 return (p+ast.literal_eval(rows[0].value)+inputs['ci/share-persistence-draft/save_root.swift.txt'].decode()+(HERE/'Route.swift.in').read_text()).encode()
def prepare(repo,out):
 repo,out=Path(repo).resolve(),Path(out).resolve();c.need(repo==Path.cwd().resolve() and not out.exists() and not out.is_relative_to(repo) and not repo.is_relative_to(out) and out.parent.is_dir(),'fresh disjoint root')
 c.need(git(repo,'rev-parse',FREEZE+'^{tree}').decode().strip()==TREE,'exact selected37 freeze');git(repo,'merge-base','--is-ancestor',FREEZE,'HEAD')
 m=types.ModuleType('f04_real_assembly');m.__file__=str(repo/BASE);exec(compile(exact(repo,BASE,BASE_SHA,FREEZE),m.__file__,'exec'),m.__dict__)
 rows,report=m.source(repo);c.need(report['fullMap']==m.NEW_FULL and len(rows)==131,'exact selected37 full inventory')
 inputs={n:exact(repo,n,h) for n,h in PINS.items()}
 product={**rows,m.CIT:transform(rows[m.CIT])};route=render_route(inputs)
 # Existing project includes all XCTest directory Swift files; new diagnostic only in isolated preparation.
 test='DuoReaderUITests/F04LateEndpointTests.swift';c.need(test not in product,'fresh unique diagnostic test');product[test]=route
 files={**{'product/'+n:b for n,b in product.items()},**{'donors/'+n:b for n,b in render_donors(inputs).items()}}
 c.need(len(files)==138 and c.sha(m.canon(m.hashes(product)))==PRODUCT_MAP and {n:c.sha(files[n]) for n in EXPECTED}==EXPECTED,'exact diagnostic-only postimages')
 out.mkdir(mode=0o700)
 for n,b in files.items():
  p=out/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b);p.chmod(0o644)
 return dict(schema=c.SCHEMA,formalSelected37Map=m.NEW_FULL,diagnosticProductMap=c.sha(m.canon(m.hashes(product))),changed={m.CIT:c.sha(product[m.CIT]),test:c.sha(route)},files={n:c.sha(b) for n,b in files.items()},actualAppCompile=False,actualNativeTest=False)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',required=True);p.add_argument('--out',required=True);a=p.parse_args();print(json.dumps(prepare(a.repo,a.out),sort_keys=True,separators=(',',':')))
