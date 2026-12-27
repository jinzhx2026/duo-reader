"""Render distinct two-phase Files migration test and passive donor copies only."""
import argparse,hashlib,importlib.util,json,os,subprocess as sp
from pathlib import Path
HERE=Path(__file__).resolve().parent
FORMAL='8ea0ffc25fa892ca1a5c6b058884e0c1a1123d77'
PINS={'ci/knowledge-two-files-ui-draft/prepare.py':'8d7c5ccda407be4ce6704996f1baad7643106c7105d855f48605aea131f5159a','ci/knowledge-two-files-ui-draft/KnowledgeRoute.swift.in':'03eab69774580995a1608a0fb41a8512ee75dbc34eb0d3752da44338e1cca6c8','ci/knowledge-two-files-host-draft/observer.py':'9cf8d68a7890c4f75d5e05933e8cfd7a1789be2b61cc576e11214d5cc4c57135','ci/knowledge-two-files-draft/contract.py':'1b49c488103be794b3c559d0ebf300f6abe63b82ebc061f19203b27c2a98c91c','ci/epub-d09/build_fixture.py':'dcdae80bf1058bdafcefed1f9888f700b6af956276eea5d04ec2cf30d9c39567'}
ROUTE='9a2a92fef14f2ece8c957b0d8fbe76f17dfdaffcb0c7a821a1c339ae67263a11'
K2_UI='e7e9a49c949baf77399da054a3c08fab681c95af5b758e140268000d1f97a4c8'
GENERATED={'DuoReaderUITests/F02F03FilesMigrationTests.swift':'9ae1551a47a9eb0e9ee2ab76a6a8386a2b60947740923dcd64aaa09b74d3300c','DuoReader/PersonalShelf.swift':'df55ca373a0a468e92d72d485985b1a198508ec4e133baad6511a964127c041b','Donors/txt/Courier.swift':'de6a2872e03c92daa71fcc52ab1932b178fb530b081e11026ac2be4b56e41c5e','Donors/txt/project.yml':'995e7e3b6524b3a7798c35a52536eb49ae6e75278e4f3877bc8faace18649476','Donors/epub/Courier.swift':'18ec17dfd16e0e9d9c14c982b1763a92a8181ef21c20b6541d891b7cbd1b5211','Donors/epub/project.yml':'836cf05e794070813d5fbf8b7e03389faebe161774532fdd1835b485d4334d93','Donors/epub/PocketOrbit.epub':'c8e00691ca849c5759e54bf655669bc09cb69057ec2c67406fe90967ab64199a'}
OLD_SOURCE={'DuoReader/CollectionPassages.swift':'766d0d15a708c68fa046060d8f059cabae3c05aae7839dbe0f306158c6c6b8b9','DuoReader/PassageIndex.swift':'5db1ed90890aca47a31d685c53af933d2388a45a4fd6483c955602ac3ca3c653'}
NEW_SOURCE={'DuoReader/CollectionPassages.swift':'b0496c3738da43ef1ed21cc7a69a6ebe65acabce2f2f7f8e52d9ad3b24d5f174','DuoReader/PassageIndex.swift':'1a34d8967f8e4a1ad919a83c6eb51fe0e9f679dc2b16eeaaaa3618bf87f7230a'}
INTEGRATION='72f868968977bc55be64d1bd9c673a92572f928f';INTEGRATION_TREE='85cb74f41060fada64e6828f853d7e8dec7813ac';PATCH='ci/f02-f03-minimal-integration-draft/minimal-integration.patch';PATCH_SHA='cee0d895891a5b1d4920d89cd01fbc69595c36ffd08981bf0ae0a6aa62594f45'
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def exact(repo,n,h):
 file=repo/n;b=file.read_bytes();need(file.resolve()==file and file.is_file() and file.stat().st_nlink==1 and sha(b)==h and b==git(repo,'show','HEAD:'+n),'exact tracked input '+n);return b
def load(repo,n,h):
 exact(repo,n,h);p=repo/n;m=importlib.util.spec_from_file_location('migration_'+p.stem,p);v=importlib.util.module_from_spec(m);m.loader.exec_module(v);return v
def render(repo):
 repo=Path(repo).resolve()
 need(git(repo,'rev-parse','HEAD:DuoReader').decode().strip()==FORMAL and not git(repo,'status','--porcelain','--','DuoReader'),'exact unchanged formal product')
 need(git(repo,'rev-parse',INTEGRATION+'^{tree}').decode().strip()==INTEGRATION_TREE,'exact minimal source freeze')
 need(exact(repo,PATCH,PATCH_SHA)==git(repo,'show',INTEGRATION+':'+PATCH),'exact minimal product patch')
 for n,h in OLD_SOURCE.items():exact(repo,n,h)
 for n,h in PINS.items():exact(repo,n,h)
 gen=load(repo,'ci/knowledge-two-files-ui-draft/prepare.py',PINS['ci/knowledge-two-files-ui-draft/prepare.py'])
 obs=load(repo,'ci/knowledge-two-files-host-draft/observer.py',PINS['ci/knowledge-two-files-host-draft/observer.py'])
 ui=gen.generate(repo);observer=obs.render(repo)
 raw=ui['KnowledgeTwoFilesTests.swift'];need(sha(raw)==K2_UI,'exact existing reviewed semantic helper source')
 prefix=raw.decode().split('    private var fileBase = ""',1)[0]
 need(prefix.count('final class KnowledgeTwoFilesTests: XCTestCase')==1,'exact class anchor')
 prefix=prefix.replace('final class KnowledgeTwoFilesTests: XCTestCase','final class F02F03FilesMigrationTests: XCTestCase')
 route=(HERE/'MigrationRoute.swift.in').read_bytes();need(sha(route)==ROUTE,'exact new route')
 def distinct(raw):
  need(b'com.jin.knowledge.probe' in raw and b'K2|' in raw,'exact passive observer anchors')
  return raw.replace(b'com.jin.knowledge.probe',b'com.jin.migration.probe').replace(b'K2|',b'F23M|')
 out={'DuoReaderUITests/F02F03FilesMigrationTests.swift':prefix.encode()+route,'DuoReader/PersonalShelf.swift':distinct(observer['DuoReader/PersonalShelf.swift'])}
 for key in ('txt','epub'):
  out['Donors/'+key+'/Courier.swift']=distinct(observer[key+'/Courier.swift'])
  p=ui[key+'/project.yml'];old=('com.jin.knowledge.'+key+'courier').encode();need(p.count(old)==1,'exact donor bundle')
  out['Donors/'+key+'/project.yml']=p.replace(old,('com.jin.migration.'+key+'courier').encode())
 out['Donors/epub/PocketOrbit.epub']=ui['epub/PocketOrbit.epub']
 need({n:sha(b) for n,b in out.items()}==GENERATED,"exact generated migration source")
 return out
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',required=True,type=Path);p.add_argument('--out',required=True,type=Path);a=p.parse_args()
 repo,out=a.repo.resolve(),a.out.resolve();need(not out.exists() and not out.is_relative_to(repo) and not repo.is_relative_to(out),'fresh disjoint output')
 os.umask(0o077);rows=render(repo);out.mkdir(mode=0o700)
 for n,b in rows.items():
  dest=out/n;dest.parent.mkdir(parents=True,exist_ok=True)
  with dest.open('xb') as f:f.write(b)
 print(json.dumps({n:sha(b) for n,b in sorted(rows.items())},sort_keys=True,separators=(',',':')))
