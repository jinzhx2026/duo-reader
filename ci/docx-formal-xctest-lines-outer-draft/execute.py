"""Exact bounded outer admission and sanitized phase output; never raw logs."""
import argparse,hashlib,os,signal,subprocess as sp,sys,tempfile,types
from pathlib import Path
SOURCE='ci/docx-formal-xctest-lines-draft';PROBE_SHA='24abdd262610e1298f052161eb920f115065f241ce46a256a8113fc12318cee1'
STATIC='DOCX LINE EXACT SOURCE AND OFFLINE TESTS VERIFIED';SDK='DOCX LINE EXACT SDK ADMITTED'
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
 m=types.ModuleType('docx_lines_exact_outer');m.__file__=str(p);exec(compile(raw,str(p),'exec'),m.__dict__)
 # Bounded repeated exact source prep only; no compiler under this alarm.
 def expire(*_):raise TimeoutError('bounded source preparation')
 prior=signal.signal(signal.SIGALRM,expire);signal.alarm(60)
 try:prior_layer,sources,runner=m.preflight(repo)
 finally:signal.alarm(0);signal.signal(signal.SIGALRM,prior)
 sdk,frameworks=prior_layer.admit(runner);print(SDK,flush=True)
 # Source owns every exact per-command cap and direct child exit policy.
 with tempfile.TemporaryDirectory(prefix='docx-lines-') as work:rows,details,complete=m.run(prior_layer,sources,runner,sdk,frameworks,work)
 m.emit(rows,details)
 return 0 if complete else 2
if __name__=='__main__':
 p=argparse.ArgumentParser();g=p.add_mutually_exclusive_group(required=True);g.add_argument('--source',action='store_true');g.add_argument('--layers',action='store_true');p.add_argument('repo',type=Path);a=p.parse_args()
 try:
  if a.source:source(a.repo.resolve())
  else:raise SystemExit(layer_probe(a.repo.resolve()))
 except Exception:print('DOCX LINE OUTER BLOCKED');raise SystemExit(1)
