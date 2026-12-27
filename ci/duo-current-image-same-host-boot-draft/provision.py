"""Separate opt-in, exact missing-only Apple provision; never manages devices."""
import importlib.util,os,signal,subprocess,sys,time
from pathlib import Path
here=Path(__file__).resolve().parent
sp=importlib.util.spec_from_file_location('duo_exact_prior_inventory',here/'reconnaissance.py')
o=importlib.util.module_from_spec(sp);sp.loader.exec_module(o)
INSTALL=('/usr/bin/xcodebuild','-downloadPlatform','iOS','-buildVersion','27.3')
def official():
 """Only exact official argv, stdout/stderr discarded; maximum 540+2 s."""
 end=time.monotonic()+540
 env={'PATH':'/usr/bin:/bin','HOME':str(Path.home()),'LANG':'en_US.UTF-8','DEVELOPER_DIR':o.DEV}
 owner=subprocess.Popen(INSTALL,env=env,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
 try:
  try:status=owner.wait(timeout=max(0,end-time.monotonic()))
  except subprocess.TimeoutExpired:raise o.r.TimedOut() from None
  if time.monotonic()>end:raise o.r.TimedOut()
  if status!=0:raise o.r.Blocked()
 finally:
  # Never signal a group or an untracked child. A disposable VM owns daemons.
  if owner.poll() is None:
   try:owner.kill()
   except ProcessLookupError:pass
   try:owner.wait(timeout=2)
   except subprocess.TimeoutExpired:raise o.r.TimedOut() from None
def decide(read,install,eligible):
 before=o.probe(read,eligible)
 out={'xcode':before['xcode'],'sdk':before['sdk'],'initial':before['runtime'],
      'type':before['type'],'provision':'not-run','post':'not-run','compatibility':'not-run'}
 if before['xcode']!='exact' or before['sdk']!='exact' or before['type']!='listed':
  return out
 if before['runtime']=='installed':
  out['provision']='not-needed';out['post']='installed';out['compatibility']=before['compatibility'];return out
 if before['runtime']!='absent':return out
 try:install()
 except o.r.TimedOut:out['provision']='timeout';return out
 except (o.r.Blocked,OSError):out['provision']='blocked';return out
 out['provision']='success'
 try:out['post'],out['compatibility']=o.runtime_category(read('runtimes'))
 except o.r.TimedOut:out['post']='timeout'
 except (o.r.Blocked,OSError,ValueError):out['post']='blocked'
 return out
if __name__=='__main__':
 if sys.argv[1:]!=['--official-missing-only']:sys.exit(64)
 def stop(*_):raise KeyboardInterrupt()
 signal.signal(signal.SIGTERM,stop);signal.signal(signal.SIGINT,stop)
 try:out=decide(o.fixed_read,official,o.eligible())
 except KeyboardInterrupt:print('DUO_PROVISION cancelled');sys.exit(4)
 except Exception:print('DUO_PROVISION setup=blocked');sys.exit(4)
 print('DUO_PROVISION '+' '.join(k+'='+v for k,v in out.items()))
 # Not a boot result; compatibility unverified remains a distinct blocked state.
 sys.exit(0 if out['post']=='installed' and out['type']=='listed' and out['compatibility']=='duo-listed' else 4)
