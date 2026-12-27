"""D04 exact combined D10+D04 source with one synthetic ordinary-phone XCTest."""
import argparse,hashlib,importlib.util,io,json,runpy,subprocess as sp,sys,tarfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
FORMAL='1cede001a6f0767e31b81f4980e47b206ff31c60'
D10='226cae75d6d1144993e5d08d6ae1812d5e6ab1ea';D10_TREE='8d56ac14549d661157cc9c097b18ba10463f800d'
D04='f9111e032d1734ff9175d69ae90ecb6b086a7171';D04_TREE='058705dda895f79dec58fc388b2428ca6f88b626'
PINS={'ci/d10-history-boundary-draft/check.py':(D10,'00376dc6d82a17d099f10e5c367cffb9d34a3ef180ab55d8cbc82803e0833f50'),'ci/d04-purge-leaf-draft/test_source.py':(D04,'3f35ef8aa217048407e28ee1c2625ffe7877a3d232117bbf83eb1875c28ff6ed'),'ci/d04-purge-leaf-draft/purge-leaf.patch':(D04,'a3556a9d0b707bf07cbf727803018bde075d7b2b5c84730055d5f78839055719')}
PATH='DuoReader/CollectionStore.swift';TEST='DuoReaderUITests/D04PurgeDurabilityUITests.swift'
TEST_SHA='770f2817faeae89dd7eb102ca5282115301e1ba1787d79588d966e1122d2b867'
FIXTURE_SHA='b70e6dc582d140a538308470c213487a2a0a9d85ab0209006b32e3385cea8412'
POST='9caf56af6ea4dac07f654e0e74419ce34a11d8630ca36562ba8ef17fd71ebaba'
MAP='31f212e783d6b8a2d2b5ec6ef899ac5c33c159b393d35b18f60757e1cae11787'
SCOPE=('DuoReader','DuoReaderUITests','Config','Share','project.yml')
CASES={'success':'DuoReaderUITests/D04PurgeDurabilityUITests/testSelectedPurgePersistsAcrossRelaunch','rollback':'DuoReaderUITests/D04PurgeDurabilityUITests/testAnomalousOriginalRollbackPersistsAcrossRelaunch'}
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def mapsha(m):return sha(json.dumps(m,sort_keys=True,separators=(',',':')).encode())
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def render(repo,ref):
 repo=Path(repo).resolve();need(git(repo,'rev-parse','HEAD').decode().strip()==ref,'exact checked-out source')
 for r,t in ((D10,D10_TREE),(D04,D04_TREE)):
  need(git(repo,'rev-parse',r+'^{tree}').decode().strip()==t,'exact source freeze');git(repo,'merge-base','--is-ancestor',r,ref)
 need(not git(repo,'diff','--name-only',FORMAL,ref,'--',*SCOPE) and not git(repo,'status','--porcelain','--',*SCOPE),'formal source drift')
 for p,(r,h) in PINS.items():
  raw=(repo/p).read_bytes();need(sha(raw)==h and raw==git(repo,'show',r+':'+p)==git(repo,'show',ref+':'+p),'exact reviewed input')
 old=sys.argv[:];prior=sys.dont_write_bytecode
 try:
  sys.argv=[str(repo/'ci/d04-purge-leaf-draft/test_source.py'),str(repo)]
  sys.dont_write_bytecode=True;d04=runpy.run_path(sys.argv[0],run_name='exact_d04_purge_durability')
  _,d10,_,combined,patch,hashes=d04['reconstruct']()
 finally:sys.argv=old;sys.dont_write_bytecode=prior
 need(sha(combined)==POST and sha(patch)==PINS['ci/d04-purge-leaf-draft/purge-leaf.patch'][1] and hashes['d10Combined36Map']==MAP,'exact combined D10+D04 postimage')
 p=repo/'ci/d10-history-boundary-draft/check.py';spec=importlib.util.spec_from_file_location('d04_durability_exact_d10',p);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
 final,m,_=module.source(repo,ref);need(sha(d10)==module.NEW and m[PATH]==module.OLD,'same exact actual36 preimage')
 final[PATH]=combined;m={n:sha(b) for n,b in final.items()};need(len(m)==36 and mapsha(m)==MAP,'exact 36 map')
 test=(HERE/Path(TEST).name).read_bytes();need(sha(test)==TEST_SHA and sha((HERE/'fixture.py').read_bytes())==FIXTURE_SHA,'exact independent fixture')
 rows={}
 with tarfile.open(fileobj=io.BytesIO(git(repo,'archive','--format=tar',ref,*SCOPE)),mode='r:') as archive:
  for item in archive:
   n=Path(item.name);need(not n.is_absolute() and '..' not in n.parts and n.parts[0] in SCOPE,'safe tracked source path')
   if item.isdir():continue
   need(item.isfile() and item.name not in rows,'regular unique tracked source');rows[item.name]=archive.extractfile(item).read()
 need(TEST not in rows,'XCTest collision');rows.update(final);rows[TEST]=test;m[TEST]=TEST_SHA
 need(len([n for n in m if n.startswith('DuoReader/')])==35 and len([n for n in m if n.startswith('DuoReaderUITests/')])==2,'exact changed target scope')
 return rows,m
def prepare(repo,ref,out):
 repo,out=map(lambda p:Path(p).resolve(),(repo,out));need(not out.exists() and not out.is_relative_to(repo) and not repo.is_relative_to(out),'fresh disjoint exact source output')
 rows,m=render(repo,ref);out.mkdir(mode=0o700)
 for n,b in rows.items():
  p=out/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b);p.chmod(0o644)
 return dict(cases=CASES,changed=m,mapSHA256=mapsha(m),allSourceSHA256=mapsha({n:sha(b) for n,b in rows.items()}))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--ref',required=True);p.add_argument('--out',type=Path);a=p.parse_args()
 if a.out:result=prepare(a.repo,a.ref,a.out)
 else:
  rows,m=render(a.repo,a.ref);result=dict(cases=CASES,mapSHA256=mapsha(m),allSourceSHA256=mapsha({n:sha(b) for n,b in rows.items()}))
 print(json.dumps(result,sort_keys=True))
