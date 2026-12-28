"""Exact bounded outer admission and sanitized phase output; never raw logs."""
import argparse,hashlib,os,signal,subprocess as sp,sys,tempfile,time,math,types
from pathlib import Path
SOURCE='ci/docx-renamed-with-searchpath-draft';PROBE_SHA='b613f5a858d32d90839d6e12376c0a2bc8feedd3a82f8240cbca9bbd56f0894a'
STATIC='DOCX RENAMED EXACT SOURCE AND OFFLINE TESTS VERIFIED';SDK='DOCX RENAMED EXACT SDK ADMITTED'
def need(ok):
 if not ok:raise ValueError('fixed outer guard')
RETAINED_CODE='''import tempfile
class RetainedTemporaryDirectory:
 def __init__(self,suffix=None,prefix=None,dir=None):self.name=tempfile.mkdtemp(suffix=suffix,prefix=prefix,dir=dir)
 def __enter__(self):return self.name
 def __exit__(self,*_):return False
 def cleanup(self):pass
'''
exec(RETAINED_CODE)
SOURCE_CHILD=RETAINED_CODE+'''
import pathlib,runpy,sys
tempfile.TemporaryDirectory=RetainedTemporaryDirectory
sys.argv=sys.argv[1:]
sys.path.insert(0,str(pathlib.Path(sys.argv[0]).parent))
runpy.run_path(sys.argv[0],run_name='__main__')
'''
def stop_direct(p):
 # No group signal or descendant-cleanup claim. Direct child is unreaped
 # and freshly observed twice; uncertainty, exited/ESRCH or no API blocks.
 try:
  flags=os.WEXITED|os.WNOHANG|os.WNOWAIT
  def live():
   x=os.waitid(os.P_PID,p.pid,flags)
   return x is None or x.si_pid==0
  if type(p.pid) is int and p.pid>0 and live():
   if os.getpgid(p.pid)==p.pid and os.getsid(p.pid)==p.pid and live():
    try:p.kill()
    except ProcessLookupError:pass
 except (AttributeError,OSError,ValueError,TypeError,NotImplementedError):pass
 # Only the known direct child is reaped, within the old five-second reserve.
 # Never claim descendants gone; caller always blocks rather than progressing.
 try:p.wait(timeout=5)
 except (sp.TimeoutExpired,OSError):pass
def bounded(argv,seconds):
 p=sp.Popen(argv,stdout=sp.DEVNULL,stderr=sp.DEVNULL,start_new_session=True)
 try:return p.wait(timeout=seconds)
 except sp.TimeoutExpired:
  stop_direct(p);raise ValueError('bounded source stage; descendant cleanup unconfirmed')
def reserve(deadline,seconds,now=time.monotonic):
 need(type(deadline) in (float,int) and math.isfinite(deadline) and seconds<=deadline-now()<=720)

def source(repo,deadline):
 remaining=2
 reserve(deadline,130+60+423)
 for file,args in (('probe.py',['--repo',str(repo)]),('test_probe.py',[str(repo),'-q'])):
  reserve(deadline,remaining*65+60+423)
  need(bounded([sys.executable,'-E','-s','-B','-c',SOURCE_CHILD,str(repo/SOURCE/file),*args],60)==0)
  remaining-=1
 print(STATIC,flush=True)
def layer_probe(repo,deadline):
 reserve(deadline,60+423)
 p=repo/SOURCE/'probe.py';raw=p.read_bytes();need(p.is_file() and p.resolve()==p and p.stat().st_nlink==1 and hashlib.sha256(raw).hexdigest()==PROBE_SHA)
 m=types.ModuleType('docx_lines_exact_outer');m.__file__=str(p);exec(compile(raw,str(p),'exec'),m.__dict__)
 # Bounded repeated exact source prep only; no compiler under this alarm.
 def expire(*_):raise TimeoutError('bounded source preparation')
 prior=signal.signal(signal.SIGALRM,expire);signal.alarm(60)
 original_temp=tempfile.TemporaryDirectory;tempfile.TemporaryDirectory=RetainedTemporaryDirectory
 try:search,assertions,lines,old,micro,body,runner=m.preflight(repo)
 finally:tempfile.TemporaryDirectory=original_temp;signal.alarm(0);signal.signal(signal.SIGALRM,prior)
 reserve(deadline,96+m.REQUIRED)
 sdk_left=3
 def sdk_runner(argv,*,timeout,**kw):
  nonlocal sdk_left
  need(timeout==30 and sdk_left>0);reserve(deadline,sdk_left*32+m.REQUIRED);sdk_left-=1
  return runner(argv,timeout=timeout,**kw)
 sdk,frameworks=old.admit(sdk_runner);need(sdk_left==0);print(SDK,flush=True)
 # Source owns every exact per-command cap and direct child exit policy.
 work=tempfile.mkdtemp(prefix='docx-renamed-')
 rows,discovery,full=m.run(search,assertions,lines,old,micro,body,runner,sdk,frameworks,work,deadline)
 return m.emit(search,assertions,lines,old,rows,discovery,full)
if __name__=='__main__':
 p=argparse.ArgumentParser();g=p.add_mutually_exclusive_group(required=True);g.add_argument('--source',action='store_true');g.add_argument('--layers',action='store_true');p.add_argument('repo',type=Path);p.add_argument('--deadline',type=float,required=True);a=p.parse_args()
 try:
  if a.source:source(a.repo.resolve(),a.deadline)
  else:raise SystemExit(layer_probe(a.repo.resolve(),a.deadline))
 except Exception:print('DOCX RENAMED OUTER BLOCKED');raise SystemExit(1)
