"""Private bounded actual pre-create toolchain and lease diagnostics, no new permission."""
import re,sys,time
import support as s
PHASES=('source-prepare','pre-create-toolchain-runtime','lease-create','build','boot','install-legacy','legacy-test','legacy-closed','install-candidate','candidate-test','cleanup','replay')
def error(exc):
 return dict(type=type(exc).__name__,detail=str(exc)[:500])
class Ledger:
 def __init__(self):self.rows=[]
 def begin(self,name):
  s.need(name in PHASES and (not self.rows or self.rows[-1].get('end') is not None),'ordered setup phase')
  self.rows.append(dict(phase=name,start=time.monotonic(),commands=[]))
 def finish(self,exc=None):
  if not self.rows or 'end' in self.rows[-1]:return
  row=self.rows[-1];row.update(end=time.monotonic(),status='error' if exc else 'ok')
  if exc:row['error']=error(exc)
 def command(self,collector,h,label,args,timeout=60):
  row=self.rows[-1];s.need(len(row['commands'])<8,'bounded diagnostic command count')
  record=dict(label=label,argv=args,start=time.monotonic());row['commands'].append(record)
  try:
   p=collector.bounded_run(args,timeout=timeout,check=False,capture_output=True,text=True)
   s.need(type(p.stdout) is bytes and type(p.stderr) is bytes and len(p.stdout)<=1<<20 and len(p.stderr)<=1<<20,'bounded diagnostic raw streams')
   # Full runtime and initial device inventory retained privately; short other
   # outputs are full as well. Oversize diagnostics fail closed.
   record.update(rc=p.returncode,stdout=h.blob(p.stdout),stderr=h.blob(p.stderr),end=time.monotonic())
   s.need(p.returncode==0,'actual pre-create command failed: '+label)
   return collector.decode(p.stdout)
  except Exception as exc:
   if 'end' not in record:record.update(error=error(exc),end=time.monotonic())
   raise
def runtime(raw,h):
 obj=h.obj(raw);rows=obj['runtimes'];s.need(type(rows) is list,'actual runtime array shape')
 hits=[r for r in rows if type(r) is dict and r.get('identifier')==h.RT]
 # Keep exact existing strict availability/build/version gate; do not provision.
 s.need(len(hits)==1,'expected exact iOS27.3 runtime missing or ambiguous')
 match=hits[0];s.need(match.get('isAvailable') is True and match.get('version')=='27.3' and match.get('buildversion')=='24C64','exact iOS27.3/24C64 runtime unavailable or mismatch')
 return True
def check(ledger,mods,h):
 pre,c,scope,v,metal,fl,audit,collector,host=mods
 def run(label,args):return ledger.command(collector,h,label,args)
 s.need(run('xcode',['xcodebuild','-version']).strip()==v.XCODE,'exact selected Xcode27.3')
 dev=run('developer',[sys.executable,'-I','-B','-c',v.RESOLVE_DEVELOPER,v.DEVELOPER]).strip()
 s.need(v.developer_valid(dev),'exact selected developer realpath')
 sdk=run('sdk',['xcrun','--sdk','iphonesimulator','--show-sdk-path']).strip()
 s.need(sdk==dev+'/Platforms/iPhoneSimulator.platform/Developer/SDKs/iPhoneSimulator27.3.sdk','exact selected iOS SDK path')
 s.need(run('sdk-version',['xcrun','--sdk','iphonesimulator','--show-sdk-version']).strip()=='27.3','exact iOS SDK version')
 s.need(v.swift_valid(run('swift-version',['xcrun','--sdk','iphonesimulator','swiftc','--version']).strip()),'actual Apple arm64 Swift')
 runtime(run('runtimes',[*h.SIM,'list','runtimes','-j']).encode(),h)
def lease_type(h,ledger):
 class InitialLease(h.Lease):
  diagnosing=True
  def cmd(self,*args,timeout=45):
   if not self.diagnosing:return super().cmd(*args,timeout=timeout)
   return ledger.command(self.v,h,'lease-'+args[0],[*h.SIM,*args],timeout)
 return InitialLease
