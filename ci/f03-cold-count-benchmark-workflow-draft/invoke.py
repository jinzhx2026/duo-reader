"""Exact frozen F03 host benchmark plus bounded phase diagnostics. No simulator."""
import argparse,base64,hashlib,json,os,re,subprocess as sp,time,types
from pathlib import Path
DIR='ci/f03-cold-count-benchmark-draft';FREEZE='b5701da67d2e5bd1e1cbb6b36bf4533cf566cc42';TREE='710ebd2e337cb60fa5a7887e5653e77941195a78'
PINS={'Benchmark.swift':'1c439d145a06a7c1bc89d5cd80bbf15a8751d52832bfb88eb6ce2c9ec5ae8ba3','README.md':'ee71cbca877073708c9f482b01c3397a4f97725b0754bef970ada0d93803fd60','driver.py':'07ab9c36d287907aff4d0fb998ca2fea09e49640bc41a89835959e21c6e4422c','test_driver.py':'d95d3e29a79975f15609e09b4c5e1d95047c55ab2752fbf05126c71ddef32b93'}
SCHEMA='F03-COLD-COUNT-HOST-BENCHMARK-1'
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def exact(repo,n,h):
 p=repo/n;raw=p.read_bytes();need(p.is_file() and p.resolve()==p and p.stat().st_nlink==1 and sha(raw)==h and raw==git(repo,'show','HEAD:'+n),'exact frozen input '+n);return raw
def once(text,a,b):need(text.count(a)==1,'exact benchmark driver transform anchor '+a[:60]);return text.replace(a,b,1)
def phases():
 names=['toolchain','source','compile-baseline','compile-candidate']
 for n in range(5):
  names.extend((f'pair-{n}-seed',f'pair-{n}-copies'))
  order=('baseline','candidate') if n%2==0 else ('candidate','baseline')
  for phase in ('legacy','healthy','damage','damaged'):
   for v in order:names.append(f'pair-{n}-{phase}-{v}')
 return tuple(names+['validate-result'])
class Ledger:
 def __init__(self):self.rows=[]
 def done(self,status='ok',exc=None):
  if not self.rows or 'end' in self.rows[-1]:return
  r=self.rows[-1];r.update(end=time.monotonic(),status=status)
  if exc is not None:r['error']=dict(type=type(exc).__name__,detail=str(exc)[:1000])
 def phase(self,name):
  self.done();need(tuple(r['phase'] for r in self.rows)==phases()[:len(self.rows)] and name==phases()[len(self.rows)],'exact phase order')
  self.rows.append(dict(phase=name,start=time.monotonic()))
 def failure(self,p):
  need(self.rows and type(p.returncode) is int and p.returncode!=0,'failed actual subprocess status')
  raw=p.stderr;need(type(raw) is bytes and len(raw)<=1<<20,'bounded private command stderr')
  d=dict(returnCode=p.returncode,stderrBytes=len(raw),stderrSHA256=sha(raw))
  if self.rows[-1]['phase'] in ('toolchain','source','compile-baseline','compile-candidate'):
   tail=raw[-(128<<10):];d.update(stderrTail=base64.b64encode(tail).decode(),tailSHA256=sha(tail),tailBytes=len(tail))
  self.rows[-1]['commandFailure']=d
def derive(raw):
 need(sha(raw)==PINS['driver.py'],'exact old benchmark driver')
 t=raw.decode()
 t=once(t,"need(p.returncode==0,'benchmark compiler/process failed')","(record_failure(p) if p.returncode!=0 else None);need(p.returncode==0,'benchmark compiler/process failed')")
 t=once(t," need(command(['xcodebuild','-version'],30)"," mark_phase('toolchain');need(command(['xcodebuild','-version'],30)")
 t=once(t,"  source_info=json.loads(command(","  mark_phase('source');source_info=json.loads(command(")
 t=once(t,"  for variant in VARIANTS:\n   folder=src/variant;","  for variant in VARIANTS:\n   mark_phase('compile-'+variant);folder=src/variant;")
 t=once(t,"   seed=phase('baseline','seed',seedroot);","   mark_phase(f'pair-{n}-seed');seed=phase('baseline','seed',seedroot);")
 t=once(t,"   for v in order:\n    need(time.monotonic()<deadline,'total benchmark deadline');dest=","   mark_phase(f'pair-{n}-copies')\n   for v in order:\n    need(time.monotonic()<deadline,'total benchmark deadline');dest=")
 t=once(t,"     reports[v][k]=phase(v,k,dirs[v]);","     mark_phase(f'pair-{n}-{k}-{v}');reports[v][k]=phase(v,k,dirs[v]);")
 t=once(t,"  metrics=medians(pairs);","  mark_phase('validate-result');metrics=medians(pairs);")
 # Dynamic driver uses old __file__, its child source preparation remains exact original CLI.
 return t
def load(repo,ledger=None):
 repo=Path(repo).resolve();need(git(repo,'rev-parse',FREEZE+'^{tree}').decode().strip()==TREE,'exact official benchmark freeze');git(repo,'merge-base','--is-ancestor',FREEZE,'HEAD')
 need(git(repo,'ls-tree','-r','HEAD','--',DIR)==git(repo,'ls-tree','-r',FREEZE,'--',DIR),'exact frozen benchmark inventory')
 for n,h in PINS.items():exact(repo,DIR+'/'+n,h)
 p=repo/DIR/'driver.py';m=types.ModuleType('f03_instrumented_driver');m.__file__=str(p);ledger=ledger or Ledger();m.__dict__.update(mark_phase=ledger.phase,record_failure=ledger.failure)
 exec(compile(derive(p.read_bytes()),str(p),'exec'),m.__dict__);return m
def run(repo,scratch,out,run,commit):
 repo,scratch,out=map(lambda x:Path(x).resolve(),(repo,scratch,out))
 need(Path.cwd().resolve()==repo and scratch.is_dir() and not scratch.is_relative_to(repo) and not out.exists() and out.is_relative_to(scratch),'fresh private sender paths')
 need(re.fullmatch(r'[1-9][0-9]{0,19}',run) and re.fullmatch(r'[a-f0-9]{40}',commit) and os.environ.get('GITHUB_RUN_ID')==run and os.environ.get('GITHUB_SHA')==commit and git(repo,'rev-parse','HEAD').decode().strip()==commit,'actual run/commit identity')
 old=os.umask(0o077);ledger=Ledger();report=dict(schema=SCHEMA,run=run,commit=commit,status='blocked',phaseLedger=ledger.rows)
 try:
  try:
   m=load(repo,ledger);path=scratch/'benchmark-result.json';m.actual_run(repo,path)
   raw=path.read_bytes();need(len(raw)<=1<<20,'bounded complete benchmark report');v=json.loads(raw,object_pairs_hook=m.unique)
   need(v.get('actualAppleSwift') is True and m.medians(v['pairs'])==v['medians'] and tuple(r['phase'] for r in ledger.rows)==phases(),'actual complete benchmark')
   ledger.done();report.update(status='complete',result=v)
  except Exception as e:
   ledger.done('error',e);report.update(blocker=type(e).__name__)
  with out.open('xb') as f:f.write(canon(report))
  return 0 if report['status']=='complete' else 1
 finally:os.umask(old)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--scratch',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--run',required=True);p.add_argument('--commit',required=True);a=p.parse_args();raise SystemExit(run(a.repo,a.scratch,a.out,a.run,a.commit))
