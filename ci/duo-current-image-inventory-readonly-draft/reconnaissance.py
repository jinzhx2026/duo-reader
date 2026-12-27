"""Read-only, fixed argv image inventory; no provision, lease, simulator boot or native app."""
import importlib.util,os,platform,selectors,subprocess,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("duo_exact_readonly_parser",HERE/"readiness.py")
r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)
DEV='/Applications/Xcode_27.3.app/Contents/Developer'
ARGV={
 'version':('/usr/bin/xcodebuild','-version'),
 'sdk':('/usr/bin/xcrun','--sdk','iphonesimulator','--show-sdk-version'),
 'runtimes':('/usr/bin/xcrun','simctl','list','runtimes','-j'),
 'types':('/usr/bin/xcrun','simctl','list','devicetypes','-j'),
}
def eligible():
 return sys.platform=='darwin' and platform.machine()=='arm64' and os.geteuid()!=0 and 'RUNNER_DEBUG' not in os.environ
def fixed_read(op):
 # Closed local executable/argv set, no shell, no simulator ID, no outside inputs.
 argv=ARGV[op]; end=time.monotonic()+25
 env={'PATH':'/usr/bin:/bin','HOME':str(Path.home()),'LANG':'en_US.UTF-8','DEVELOPER_DIR':DEV}
 owner=subprocess.Popen(argv,env=env,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
 buf={owner.stdout:bytearray(),owner.stderr:bytearray()}
 try:
  with selectors.DefaultSelector() as mux:
   for f in buf:mux.register(f,selectors.EVENT_READ)
   while mux.get_map():
    events=mux.select(max(0,end-time.monotonic()))
    if not events or time.monotonic()>=end:raise r.TimedOut()
    for key,_ in events:
     data=os.read(key.fileobj.fileno(),65536)
     if not data:mux.unregister(key.fileobj);continue
     buf[key.fileobj].extend(data)
     if len(buf[key.fileobj])>1<<20:raise r.Blocked()
   try:rc=owner.wait(timeout=max(0,end-time.monotonic()))
   except subprocess.TimeoutExpired:raise r.TimedOut() from None
   if rc!=0 or buf[owner.stderr]:raise r.Blocked()
   return bytes(buf[owner.stdout])
 finally:
  # Only the direct Popen object launched here; never signal a numeric group.
  if owner.poll() is None:
   try:owner.kill()
   except ProcessLookupError:pass
   try:owner.wait(timeout=2)
   except subprocess.TimeoutExpired:raise r.TimedOut() from None
  for f in buf:f.close()
def runtime_category(raw):
 d=r.obj(raw)
 r.need(type(d) is dict and type(d.get('runtimes')) is list)
 seen=set()
 found=[]
 for q in d['runtimes']:
  r.need(type(q) is dict)
  i,v,b,a=(q.get(k) for k in ('identifier','version','buildversion','isAvailable'))
  r.need(type(i) is str and bool(i) and i not in seen and type(v) is str and type(b) is str and type(a) is bool);seen.add(i)
  if i==r.RT or (i.startswith('com.apple.CoreSimulator.SimRuntime.iOS-') and v=='27.3'):
   r.need(i==r.RT and v=='27.3' and b=='24C64')
   found.append(q)
 if not found:return 'absent','not-applicable'
 q=found[0]
 if not q['isAvailable']:return 'unavailable','not-evaluated'
 support=q.get('supportedDeviceTypes')
 if support is None:return 'installed','field-absent'
 if type(support) is not list or any(type(x) is not dict or type(x.get('identifier')) is not str for x in support):
  return 'installed','unexpected-shape'
 ids=[x['identifier'] for x in support]
 if len(set(ids))!=len(ids):return 'installed','unexpected-shape'
 return 'installed','duo-listed' if r.DT in ids else 'duo-not-listed'
def probe(read,fits):
 status={'host':'unsupported','xcode':'not-run','sdk':'not-run','runtime':'not-run','compatibility':'not-run','type':'not-run'}
 if not fits:return status
 status['host']='darwin-arm64'
 def fail(op,fn,marker):
  try:return fn(read(op))
  except r.TimedOut:status[marker]='timeout'
  except (r.Blocked,OSError,ValueError):status[marker]='blocked'
 def xcode(raw):
  r.need(raw.splitlines()==[b'Xcode 27.3',b'Build version 27C47']);return 'exact'
 status['xcode']=fail('version',xcode,'xcode') or status['xcode']
 if status['xcode']!='exact':return status
 def sdk(raw):
  r.need(raw.strip()==b'27.3');return 'exact'
 status['sdk']=fail('sdk',sdk,'sdk') or status['sdk']
 if status['sdk']!='exact':return status
 row=fail('runtimes',runtime_category,'runtime')
 if row is None:return status
 status['runtime'],status['compatibility']=row
 def types(raw):
  y=r.obj(raw);r.need(type(y) is dict and type(y.get('devicetypes')) is list)
  ids={}
  for x in y['devicetypes']:
   r.need(type(x) is dict and type(x.get('identifier')) is str and x['identifier'] not in ids)
   ids[x['identifier']]=x
  hit=ids.get(r.DT)
  if hit is None:return 'absent'
  r.need(hit.get('name')=='iPhone Duo');return 'listed'
 status['type']=fail('types',types,'type') or status['type']
 return status
if __name__=='__main__':
 if len(sys.argv)!=1:sys.exit(64)
 try:out=probe(fixed_read,eligible())
 except Exception:print('DUO_IMAGE setup=blocked');sys.exit(4)
 print('DUO_IMAGE '+' '.join(k+'='+v for k,v in out.items()))
 # Completed inventory is not device readiness, even on exit zero.
 sys.exit(0 if out['runtime'] in ('absent','installed','unavailable') and out['type'] in ('listed','absent') else 4)
