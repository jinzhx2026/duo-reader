#!/usr/bin/env python3
"""Dormant prospective whole-clock gate; exact existing UI/recorder untouched."""
import math,os,re,subprocess as sp,sys,time
from pathlib import Path
JOB=7200; WORK=6600 # reserve 600s for transfer (180), outcome and conservative job setup/scheduler margin
TEST_RESERVE=4300 # original first marker1200 + same marker650 + clip end650 + recorder startup/stop + test/collect/decode/cleanup/seal
CLIP_RESERVE=2400
PRE_NATIVE_RESERVE=4300
CLEAN_RESERVE=900 # old owned shutdown/delete/list + prior seal420/30 and scheduling
BOUNDS={'build':600,'build-for-testing':900,'generate':120,'install':120,'xcresulttool':120}
CASE='-only-testing:DuoReaderUITests/EPUBRootTests/testExportEPUBFirstReadable8AndReopen'
def need(x):
 if not x:raise RuntimeError('EPUB8 whole-clock admission blocked')
def clock(x):
 x=float(x);need(math.isfinite(x) and x>0);return x
def admit(deadline,remaining,now=None):
 now=time.monotonic() if now is None else clock(now)
 need(0<remaining<=WORK and clock(deadline)-now>=remaining)
def owned_uuid(s):
 need(type(s) is str and re.fullmatch(r'[A-F0-9]{8}(?:-[A-F0-9]{4}){3}-[A-F0-9]{12}',s) is not None)
 return s
def action(name,args,uid):
 # Actual native subprocess retains original PID and argv via exec for UI and
 # recordVideo; only original shell build/install/generation/result reads get
 # a direct-owned timeout. No process group signal or shared daemon cleanup.
 if name=='xcodebuild':
  if args and args[0]=='test-without-building':
   uid=owned_uuid(uid);need([x for x in args if x.startswith('-only-testing:')]==[CASE] and args.count('-destination')==1 and args[args.index('-destination')+1]=='platform=iOS Simulator,id='+uid)
   return 'exec',TEST_RESERVE
  if args and args[0] in ('build','build-for-testing'):
   uid=owned_uuid(uid);need(args.count('-destination')==1 and args[args.index('-destination')+1]=='platform=iOS Simulator,id='+uid)
   return 'bound',BOUNDS[args[0]]
 if name=='xcodegen' and args==['generate']:return 'bound',BOUNDS['generate']
 if name=='xcrun':
  if len(args)>=4 and args[:2]==['simctl','io'] and args[3]=='recordVideo':
   need(args[2]==owned_uuid(uid) and len(args)==7 and re.fullmatch(r'--display=[0-9]+',args[4]) and args[5]=='--codec=hevc' and Path(args[6]).name=='01-epub8-return.mp4')
   return 'exec',CLIP_RESERVE
  if len(args)>=2 and args[:2]==['simctl','install']:
   need(len(args)==4 and args[2]==owned_uuid(uid));return 'bound',BOUNDS['install']
  if args and args[0]=='xcresulttool':return 'bound',BOUNDS['xcresulttool']
 # Other exact old commands already have explicit subprocess timeouts
 # or are cleanup paths. Never inhibit cleanup because of a deadline.
 return 'exec',0
def dispatch(name,args,env,*,now=time.monotonic,execute=os.execv,run=sp.run):
 deadline=clock(env['EPUB8_CLOCK_DEADLINE']);mode,budget=action(name,args,env.get('PHONE_UDID'))
 real={'xcodebuild':'/usr/bin/xcodebuild','xcrun':'/usr/bin/xcrun','xcodegen':env.get('EPUB8_REAL_XCODEGEN')}[name]
 need(type(real) is str and Path(real).is_absolute())
 if mode=='exec':
  if budget:admit(deadline,budget,now())
  execute(real,[real,*args]);return 0
 admit(deadline,budget+(1900 if name=='xcodebuild' and args[0]=='build-for-testing' else CLEAN_RESERVE),now())
 # subprocess.run timeout kills/reaps only this direct child, not a process
 # group or a shared CoreSimulator service. Outer shell EXIT cleanup unchanged.
 return run([real,*args],timeout=budget,check=False).returncode
def main():
 name=Path(sys.argv[0]).name
 if name in ('xcodebuild','xcrun','xcodegen'):
  try:return dispatch(name,sys.argv[1:],os.environ)
  except (RuntimeError,ValueError,KeyError,IndexError,sp.TimeoutExpired):return 71
 if len(sys.argv)==2 and sys.argv[1]=='init':print(time.monotonic()+WORK);return 0
 if len(sys.argv)==3 and sys.argv[1]=='admit':
  admit(sys.argv[2],PRE_NATIVE_RESERVE);return 0
 raise ValueError('invalid clock mode')
if __name__=='__main__':raise SystemExit(main())
