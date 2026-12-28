"""Exact bounded outer admission and sanitized phase output; never raw logs."""
import argparse,hashlib,os,signal,subprocess as sp,sys,tempfile,types
from pathlib import Path
SOURCE='ci/docx-formal-xctest-layered-draft';PROBE_SHA='6e70e8aab337ac113bbb1d59ba1bd600f16f5a04e3362d3f6971259140f4e063'
STATIC='DOCX LAYERED EXACT SOURCE AND OFFLINE TESTS VERIFIED';SDK='DOCX LAYERED EXACT SDK ADMITTED'
def need(ok):
 if not ok:raise ValueError('fixed outer guard')
def bounded(argv,seconds):
 p=sp.Popen(argv,stdout=sp.DEVNULL,stderr=sp.DEVNULL,start_new_session=True)
 try:return p.wait(timeout=seconds)
 except sp.TimeoutExpired:
  try:os.killpg(p.pid,signal.SIGKILL)
  except ProcessLookupError:pass
  p.wait(timeout=5);raise ValueError('bounded source stage')
def source(repo):
 for file,args in (('probe.py',['--repo',str(repo)]),('test_probe.py',[str(repo),'-q'])):
  need(bounded([sys.executable,'-E','-s','-B',str(repo/SOURCE/file),*args],60)==0)
 print(STATIC,flush=True)
def layer_probe(repo):
 p=repo/SOURCE/'probe.py';raw=p.read_bytes();need(p.is_file() and p.resolve()==p and p.stat().st_nlink==1 and hashlib.sha256(raw).hexdigest()==PROBE_SHA)
 m=types.ModuleType('docx_layered_exact_outer');m.__file__=str(p);exec(compile(raw,str(p),'exec'),m.__dict__)
 # Bounded repeated exact source prep only; no compiler under this alarm.
 def expire(*_):raise TimeoutError('bounded source preparation')
 prior=signal.signal(signal.SIGALRM,expire);signal.alarm(60)
 try:sources,runner=m.preflight(repo)
 finally:signal.alarm(0);signal.signal(signal.SIGALRM,prior)
 sdk,frameworks=m.admit(runner);print(SDK,flush=True)
 # Source owns every exact per-command cap and direct child exit policy.
 with tempfile.TemporaryDirectory(prefix='docx-layered-') as work:rows=m.run_layers(sources,runner,sdk,frameworks,work)
 complete=m.validate(rows)
 for row in rows:print('DOCX LAYERED '+row['phase']+' '+row['category'])
 print('DOCX LAYERED NO APP OR SIMULATOR',flush=True)
 return 0 if complete else 2
if __name__=='__main__':
 p=argparse.ArgumentParser();g=p.add_mutually_exclusive_group(required=True);g.add_argument('--source',action='store_true');g.add_argument('--layers',action='store_true');p.add_argument('repo',type=Path);a=p.parse_args()
 try:
  if a.source:source(a.repo.resolve())
  else:raise SystemExit(layer_probe(a.repo.resolve()))
 except Exception:print('DOCX LAYERED OUTER BLOCKED');raise SystemExit(1)
