"""Exact V8 entry; only initial install-legacy process query adapted."""
import argparse,hashlib,importlib.util,subprocess as sp
from pathlib import Path
HERE=Path(__file__).resolve().parent
ACTUAL='c1e8a01c116a99a6ca95cdcc941524251dc748cc';TREE='61d0ad3ce3bff516d8599ecd8088694b32f94d68'
V8='ci/f02-f03-runner-admission-v8-draft/entrypoint.py';SHA='58aab63a6677698f0822f3a14bf9871077a908e95175ac59d045d65f50a33843'
INITIAL_SHA='546e309cb7ded2459b4605cbfac88a8726b5b00fbf4a6f84945c88890d675e0b'
ANCHOR='h.need(h.process_ids(h.process(native,exe),native.root,exe)==[],\'fresh legacy app already running\')'
NEW='h.need(h.process_ids(_v9_initial_inventory(repo,h,native,exe),native.root,exe)==[],\'fresh legacy app already running\')'
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def load(path,digest,name):
 need(path.resolve()==path and path.is_file() and path.stat().st_nlink==1 and sha(path.read_bytes())==digest,'exact V9 input')
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def prepare(repo,commit):
 repo=Path(repo).resolve()
 def git(*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=60)
 need(git('rev-parse','HEAD').decode().strip()==commit and git('rev-parse',ACTUAL+'^{tree}').decode().strip()==TREE,'exact prior actual V8/current identity')
 git('merge-base','--is-ancestor',ACTUAL,commit)
 p=repo/V8;need(p.read_bytes()==git('show',ACTUAL+':'+V8)==git('show',commit+':'+V8),'exact unchanged V8 entry')
 v=load(p,SHA,'f02_v9_exact_v8');i=load(HERE/'initial.py',INITIAL_SHA,'f02_v9_exact_initial')
 fn,raw,changed=v.prepare(repo,commit)
 need(changed.count(ANCHOR)==1,'exact initial install-legacy inventory gate')
 updated=changed.replace(ANCHOR,NEW,1);need(updated.replace(NEW,ANCHOR,1)==changed,'exact initial-only change')
 env=dict(fn.__globals__,_v9_initial_inventory=i.initial_inventory)
 exec(compile(updated,fn.__code__.co_filename,'exec'),env)
 return env['diagnostic'],changed,updated
def diagnostic(repo,root,out,run,commit):
 fn,_,_=prepare(repo,commit);return fn(repo,root,out,run,commit)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('repo',type=Path);p.add_argument('root',type=Path);p.add_argument('out',type=Path);p.add_argument('run');p.add_argument('commit');p.add_argument('--check-entry',action='store_true');a=p.parse_args()
 if a.check_entry:prepare(a.repo,a.commit);print('F02_V9_INITIAL_PS_SOURCE_ONLY_OK')
 else:raise SystemExit(diagnostic(a.repo,a.root,a.out,a.run,a.commit))
