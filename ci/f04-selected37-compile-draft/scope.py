"""Exact single F04 addition to the real selected36 App compiler; no native tests."""
import argparse,hashlib,json,os,subprocess as sp,types
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
FOLDER='ci/f04-selected37-compile-draft'
PRIOR='ci/combined36-f02-f03-e06-d06-compile-v2-draft'
SOURCE='ci/f04-selected37-source-draft'
FREEZE='c405f47cfaefef30e0d9844ee43aa9f2d3b777d6';TREE='51dfa47f7e894a5436c84e295e101b72bb57a55a'
ACTUAL='79523b11180041ffaadcdb7b52a444a700226812';ACTUAL_TREE='f3977b8ff6d90bd003c10eab9f5b573137f721b7'
PIN='05ed01c3507c7f84ffa93b1e5c8c8b9f618075a86552cda75ce5b5f5c43d9f08'
SOURCE_PIN='4826fb3890d26d55dd408e17ee9c7a0e48964e4479c579acf564d8eca00998d3'
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def git(repo,*a):
 return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def exact(repo,n,h,ref='HEAD'):
 p=Path(repo)/n;raw=p.read_bytes()
 need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and sha(raw)==h and raw==git(repo,'show',ref+':'+n)==git(repo,'show','HEAD:'+n),'exact input '+n);return raw
def module(raw,path,name):
 m=types.ModuleType(name);m.__file__=str(path);exec(compile(raw,m.__file__,'exec'),m.__dict__);return m
def verify_freezes(repo):
 for ref,tree,folder in ((FREEZE,TREE,SOURCE),(ACTUAL,ACTUAL_TREE,PRIOR)):
  need(git(repo,'rev-parse',ref+'^{tree}').decode().strip()==tree and git(repo,'ls-tree','-r','HEAD','--',folder)==git(repo,'ls-tree','-r',ref,'--',folder),'exact actual/frozen package '+folder)
  git(repo,'merge-base','--is-ancestor',ref,'HEAD')
verify_freezes(ROOT)
old=module(exact(ROOT,PRIOR+'/scope.py',PIN,ACTUAL),ROOT/PRIOR/'scope.py','f04_prior_selected36_v2')
new=module(exact(ROOT,SOURCE+'/scope.py',SOURCE_PIN,FREEZE),ROOT/SOURCE/'scope.py','f04_selected37_frozen_source')
# Reuse the exact existing successful compiler gates, including V2 collector.
for name in ('canon','hashes','regular','unique','source_guard','targets','payload','unpayload','filelists','validate_lists','artifacts','validate_artifacts','FORMAL','GEN','TARGETS','PLAN','BUNDLES','DEBUG','PRODUCT','APP','RUNNER','PLUGIN','SHARE','COLLECT','COLLECT_SHA','generated','validate_generated','COUNTS','PLISTS','PREVIOUS'):
 globals()[name]=getattr(old,name)
CIT=new.CIT;POST={CIT:new.POST}
NEW_MAP=new.NEW_MAP;NEW_FULL=new.NEW_FULL
def inputs(repo):
 verify_freezes(repo);return old.inputs(repo)
def source_rows(repo):
 repo=Path(repo).resolve();verify_freezes(repo);rows,report=new.source(repo)
 need(report['sourceSHA256']==hashes(rows) and report['fullMap']==NEW_FULL,'exact selected37 source report')
 return rows
def expected_map(repo):return hashes(source_rows(repo))
def summary(m):
 need(len(m)==131 and sha(canon(m))==NEW_FULL and m[CIT]==new.POST,'exact selected37 complete source map')
 # Reconstruct the verified prior digest map by restoring only the old citation SHA.
 prior={**m,CIT:new.PRE};before=old.summary(prior)
 need(before['sourceMapSHA256']==new.OLD_FULL and before['selected36Map']==new.OLD_MAP,'exact prior actual complete map')
 return dict(sourceFiles=131,sourceMapSHA256=NEW_FULL,selected37Map=NEW_MAP,previousSelected36Map=new.OLD_MAP,previousFullMap=new.OLD_FULL,changed=dict(POST),targetSources=before['targetSources'])
def prepare(repo,out):
 repo,out=Path(repo).resolve(),Path(out).resolve()
 need(not out.exists() and not out.is_relative_to(repo) and not repo.is_relative_to(out) and out.parent.is_dir(),'fresh disjoint selected37 source')
 rows=source_rows(repo);out.mkdir(mode=0o700)
 for n,b in rows.items():
  p=out/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b);p.chmod(0o644)
 m=hashes(rows);source_guard(out,m);return summary(m)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',required=True,type=Path);p.add_argument('--out',required=True,type=Path);a=p.parse_args();os.umask(0o077);print(canon(prepare(a.repo,a.out)).decode())
