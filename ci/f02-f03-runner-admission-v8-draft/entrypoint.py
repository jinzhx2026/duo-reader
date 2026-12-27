"""Exact V7 entry plus one scoped V8 admission install, no receipt changes."""
import argparse,hashlib,importlib.util,subprocess as sp
from pathlib import Path
HERE=Path(__file__).resolve().parent
ACTUAL='dc449ad4caf0d7e292d4a15892ca7573e3f9f92d';TREE='a3aaa10a5048871b15522b04b78b18a080480e8a'
V7='ci/f02-f03-migration-entry-v7-draft/entrypoint.py';SHA='6b9c30737e6da8a500b5a4a1b13e73bcf353e303ae49d83b23813f31b4a0c2e7'
ADMISSION_SHA='6927535a8350a021925f764c92091f3aafdca67ab589f750860ca7ac8b274576'
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def load(path,digest,name):
 need(path.resolve()==path and path.is_file() and path.stat().st_nlink==1 and sha(path.read_bytes())==digest,'exact pinned V8 input')
 spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def prepare(repo,commit):
 repo=Path(repo).resolve()
 def git(*args):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*args],timeout=60)
 need(git('rev-parse','HEAD').decode().strip()==commit and git('rev-parse',ACTUAL+'^{tree}').decode().strip()==TREE,'exact prior V7 actual/current identity')
 git('merge-base','--is-ancestor',ACTUAL,commit)
 p=repo/V7;need(p.read_bytes()==git('show',ACTUAL+':'+V7)==git('show',commit+':'+V7),'exact unchanged V7 entry source')
 v=load(p,SHA,'f02_v8_exact_v7_entry');a=load(HERE/'admission.py',ADMISSION_SHA,'f02_v8_exact_admission')
 fn,raw,changed=v.prepare(repo,commit)
 loc=fn.__globals__['localize'];original=loc.install
 def install(rr,s,b,h,life):
  original(rr,s,b,h,life)
  a.install(rr,h)
 loc.install=install
 return fn,raw,changed
def diagnostic(repo,root,out,run,commit):
 fn,_,_=prepare(repo,commit);return fn(repo,root,out,run,commit)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('repo',type=Path);p.add_argument('root',type=Path);p.add_argument('out',type=Path);p.add_argument('run');p.add_argument('commit');p.add_argument('--check-entry',action='store_true');a=p.parse_args()
 if a.check_entry:prepare(a.repo,a.commit);print('F02_V8_RUNNER_ADMISSION_SOURCE_ONLY_OK')
 else:raise SystemExit(diagnostic(a.repo,a.root,a.out,a.run,a.commit))
