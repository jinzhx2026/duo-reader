"""Dormant D10 startup synthetic catalog UI source preparation, no native calls."""
import argparse,hashlib,importlib.util,io,json,os,subprocess as sp,sys,tarfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
FREEZE='226cae75d6d1144993e5d08d6ae1812d5e6ab1ea';TREE='8d56ac14549d661157cc9c097b18ba10463f800d';FORMAL='1cede001a6f0767e31b81f4980e47b206ff31c60'
PIN='ci/d10-history-boundary-draft/check.py';PIN_SHA='00376dc6d82a17d099f10e5c367cffb9d34a3ef180ab55d8cbc82803e0833f50'
TEST='DuoReaderUITests/D10CatalogStartupUITests.swift';TEST_SHA='34b6c1eecae3b85c7d2cc553f9ad35695117d148d93180f882e9e1f8db32e4de'
FIXTURE_SHA='0e52818368c6b2bc917f5c7ebbee25fe7f28e156f84112d01a5affc8eac922d8'
MAP='2b3ef7dcd736dcb8352a2851ae0d963c19b6394aac27d94bc3cb2cd9ffba912d'
SCOPE=('DuoReader','DuoReaderUITests','Config','Share','project.yml')
CASES={'malformed':'DuoReaderUITests/D10CatalogStartupUITests/testMalformedStartupAndRejectedEdit','healthy':'DuoReaderUITests/D10CatalogStartupUITests/testHealthyRestoreRetryAndRelaunch'}
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def mapsha(m):return sha(json.dumps(m,sort_keys=True,separators=(',',':')).encode())
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def render(repo,ref):
 repo=Path(repo).resolve();need(git(repo,'rev-parse','HEAD').decode().strip()==ref and git(repo,'rev-parse',FREEZE+'^{tree}').decode().strip()==TREE,'exact source freeze');git(repo,'merge-base','--is-ancestor',FREEZE,ref)
 need(not git(repo,'diff','--name-only',FORMAL,ref,'--',*SCOPE) and not git(repo,'status','--porcelain','--',*SCOPE),'formal source drift')
 p=repo/PIN;raw=p.read_bytes();need(sha(raw)==PIN_SHA and raw==git(repo,'show',FREEZE+':'+PIN)==git(repo,'show',ref+':'+PIN),'exact D10 guard source')
 spec=importlib.util.spec_from_file_location('d10_history_boundary',p);mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
 _,new,_,m,_=mod.reconstruct(repo,ref);final,before,_=mod.source(repo,ref);final[mod.PATH]=new
 need(len(m)==36 and mapsha(m)==MAP and {n:sha(b) for n,b in final.items()}==m,'exact actual36 plus D10 guard source map')
 test=(HERE/Path(TEST).name).read_bytes();need(sha(test)==TEST_SHA and sha((HERE/'fixture.py').read_bytes())==FIXTURE_SHA,'exact fixture')
 rows={}
 with tarfile.open(fileobj=io.BytesIO(git(repo,'archive','--format=tar',ref,*SCOPE)),mode='r:') as t:
  for item in t:
   n=Path(item.name);need(not n.is_absolute() and '..' not in n.parts and n.parts[0] in SCOPE,'unsafe archive member')
   if item.isdir():continue
   need(item.isfile() and item.name not in rows,'nonregular/duplicate archive member');rows[item.name]=t.extractfile(item).read()
 need(TEST not in rows,'test collision');rows.update(final);rows[TEST]=test
 m={**m,TEST:TEST_SHA};need(len([n for n in m if n.startswith('DuoReader/')])==35 and len([n for n in m if n.startswith('DuoReaderUITests/')])==2,'exact strict target map')
 need(sha(rows['DuoReader/GroupEditor.swift'])=='e2d7f3d432bae2c884aa520f91976dcefa7401cf42fe6e082557233073298a37','exact genuine edit UI')
 return rows,m
def prepare(repo,ref,out):
 repo,out=map(lambda p:Path(p).resolve(),(repo,out));need(not out.exists() and not out.is_relative_to(repo) and not repo.is_relative_to(out),'fresh disjoint source output')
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
