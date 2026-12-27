"""Exact V6 derived lifecycle namespace repair only; no new native gates."""
import argparse,hashlib,subprocess as sp,sys,types
from pathlib import Path
ACTUAL='002e8dac76fd1fc10a89a936d03d6cfb2edd25cd';TREE='6f0d569b56a2d9e3a3340542f41533fe064948a9'
DIR='ci/f02-f03-migration-origin-v6-draft'
PINS={'bind.py':'ac4c14ab3eac5a335375f6f3358fefaea6cd05c98b871132459dd8fd52bcb812','diagnostic.py':'78823beb7b4bc3ac5d3da2a9ea7543c4a668ac256a73e2deb5817887a237ff02','receipt.py':'b9a9a2f0962dd1e58e9ac4b01872863d5f461d8766a4b44120528fecca7d23fe','test_sender_receipt.py':'9510001dcfe4c1a3e5cd8f6f36e17e2256fe94c3704737f4cc128f161dae9637','README.md':'7a09a99fe622f262f0ae6155260aa2654991514d9b28ec6ad7ca90a482d45bf1'}
ANCHOR='import support as s,preflight as p\n'
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def git(repo,*args):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*args],timeout=120)
def exact(repo,n,commit):
 p=repo/DIR/n
 need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1,'exact regular V6 support')
 raw=p.read_bytes();need(sha(raw)==PINS[n] and raw==git(repo,'show',ACTUAL+':'+DIR+'/'+n)==git(repo,'show',commit+':'+DIR+'/'+n),'exact V6 immutable source '+n)
 return raw
def module(raw,name,path):
 m=types.ModuleType(name);m.__file__=str(path);exec(compile(raw,m.__file__,'exec'),m.__dict__);return m
def prepare(repo,commit):
 repo=Path(repo).resolve()
 need(git(repo,'rev-parse','HEAD').decode().strip()==commit and git(repo,'rev-parse',ACTUAL+'^{tree}').decode().strip()==TREE,'exact current/prior identity')
 git(repo,'merge-base','--is-ancestor',ACTUAL,commit)
 need(git(repo,'ls-tree','-r',ACTUAL,'--',DIR)==git(repo,'ls-tree','-r',commit,'--',DIR),'exact V6 directory')
 raw={n:exact(repo,n,commit) for n in PINS}
 path=repo/DIR
 bind=module(raw['bind.py'],'f02_v7_exact_v6_bind',path/'bind.py')
 # The historical diagnostic's only ordinary module import is bind.
 # Restore the caller namespace even on an exception.
 prior=sys.modules.get('bind');sys.modules['bind']=bind
 try:source=module(raw['diagnostic.py'],'f02_v7_exact_v6_diagnostic',path/'diagnostic.py')
 finally:
  if prior is None:sys.modules.pop('bind',None)
  else:sys.modules['bind']=prior
 bind.tracked(repo,commit);mods,loc=bind.load(repo);old=mods['diagnostic']
 raw=source.derive(mods)
 # V6 loads exact modules and restores aliases, but executing derived V2
 # attempted a second ordinary import of those aliases. Bind precisely the
 # already-verified module objects; do not insert old folder into sys.path,
 # retry import, or resolve any ambient module of the same name.
 need(raw.count(ANCHOR)==1 and old.__dict__.get('s') is mods['support'] and old.__dict__.get('p') is mods['preflight'],'exact derived module namespace')
 changed=raw.replace(ANCHOR,'',1)
 need(changed.replace('from pathlib import Path\n','from pathlib import Path\n'+ANCHOR,1)==raw,'only exact import removed')
 env=dict(old.__dict__,s=mods['support'],p=mods['preflight'],localize=loc,V6_VERSION=bind.VERSION)
 exec(compile(changed,old.__file__,'exec'),env)
 need(env['s'] is mods['support'] and env['p'] is mods['preflight'] and env['localize'] is loc and env['diagnostic'].__globals__ is env,'exact bound derived namespace')
 return env['diagnostic'],raw,changed
def diagnostic(repo,root,out,run,commit):
 fn,_,_=prepare(repo,commit)
 return fn(repo,root,out,run,commit)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('repo',type=Path);p.add_argument('root',type=Path);p.add_argument('out',type=Path);p.add_argument('run');p.add_argument('commit');p.add_argument('--check-entry',action='store_true');a=p.parse_args()
 if a.check_entry:prepare(a.repo,a.commit);print('F02_V7_ENTRY_SOURCE_ONLY_OK')
 else:raise SystemExit(diagnostic(a.repo,a.root,a.out,a.run,a.commit))
