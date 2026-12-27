"""Actual old polling source and exact typed pending synthetic controls; no Mac."""
import importlib.util,subprocess as sp,sys,tempfile,time,types,unittest,uuid
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent));import admission as a
REPO=Path(sys.argv.pop(1)).resolve()
V6=REPO/'ci/f02-f03-migration-origin-v6-draft'
spec=importlib.util.spec_from_file_location('v8_v6_bind',V6/'bind.py');b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
mods,loc=b.load(REPO);build,h,life,replay=mods['support'].modules(REPO)
UID='00000000-0000-0000-0000-000000000007'
ARGS=['xcrun','simctl','get_app_container',UID,a.RUNNER,'app']
KW=dict(timeout=45,check=False,capture_output=True,text=True)
ERR=b'An error was encountered processing the command (domain=NSPOSIXErrorDomain, code=2):\nSynthetic exact structured header; not actual stored stderr.\n'
def result(rc=2,stderr=ERR,stdout=b'',args=None):return sp.CompletedProcess(ARGS if args is None else args,rc,stdout,stderr)
class Tests(unittest.TestCase):
 def test_recorded_structured_shape_and_negatives(self):
  # Actual authenticated receipt: rc2, domain/code NSPOSIXErrorDomain/2,
  # empty stdout, 176 stderr bytes. Body unavailable as plaintext.
  self.assertTrue(a.exact_pending(result(),ARGS))
  for x in (result(rc=1),result(rc=0),result(stderr=ERR.replace(b'code=2',b'code=3')),result(stderr=ERR.replace(b'NSPOSIXErrorDomain',b'NSCocoaErrorDomain')),result(stdout=b'/some/path'),result(stderr=ERR+ERR),result(stderr=b'ENOENT'),result(args=ARGS[:-1]+['data']),result(stderr=ERR+b'x'*4096)):
   self.assertFalse(a.exact_pending(x,ARGS))
 def fixture(self,td,responses,arguments=ARGS):
  folder=Path(td).resolve()/UID/'data';folder.mkdir(parents=True)
  pending=list(responses);calls=[];captured=[]
  def read(args,*aa,**kw):
   calls.append((args,kw));v=pending.pop(0)
   if isinstance(v,Exception):raise v
   return v
  lease=types.SimpleNamespace(udid=UID,issued=True,v=types.SimpleNamespace(bounded_run=read))
  native=types.SimpleNamespace(lease=lease,root=folder)
  host=types.SimpleNamespace(native=native,folder=None,prior={},rows=[],phase='legacy',contract=types.SimpleNamespace(REQUESTS=[('legacy','first')]),deadline=time.monotonic()+10,alive=True)
  def guard():
   if not host.alive or time.monotonic()>=host.deadline:raise ValueError('actual test ended/deadline')
  def old(self,stage):
   p=self.native.lease.v.bounded_run(arguments,**KW)
   if p.returncode!=0:raise ValueError('actual simctl command failed')
   return 'real-request'
  host.guard=guard;host.monitor=guard;host.capture=lambda stage,req:captured.append((stage,req));host.transitions=[]
  host.inspect=lambda stage:a.wrapper(old)(host,stage)
  return host,calls,captured,read
 def test_actual_original_poll_catches_only_owned_pending_before_success(self):
  with tempfile.TemporaryDirectory() as d:
   host,calls,captured,read=self.fixture(d,[result(),result(),result(rc=0,stderr=b'',stdout=b'owned-path')])
   out=h.Host.run(host)
   self.assertEqual(len(calls),3);self.assertEqual(captured,[('first','real-request')]);self.assertTrue(host._v8_runner_app_admitted);self.assertIs(host.native.lease.v.bounded_run,read)
   self.assertTrue(all(x==(ARGS,KW) for x in calls))
 def test_other_queries_after_admission_and_identity_fail_closed(self):
  for which in ('data','foreign-uid','wrong-code','wrong-domain','stdout-path','timeout','already-admitted','folder','prior','wrong-owner-root','wrong-uid'):
   with self.subTest(which=which),tempfile.TemporaryDirectory() as d:
    args=ARGS.copy();r=result()
    if which=='data':args[-1]='data';r=result(args=args)
    elif which=='foreign-uid':args[3]='00000000-0000-0000-0000-000000000008';r=result(args=args)
    elif which=='wrong-code':r=result(stderr=ERR.replace(b'code=2',b'code=5'))
    elif which=='wrong-domain':r=result(stderr=ERR.replace(b'NSPOSIXErrorDomain',b'NSCocoaErrorDomain'))
    elif which=='stdout-path':r=result(stdout=b'/foreign/path')
    elif which=='timeout':r=sp.TimeoutExpired(args,45)
    host,calls,captured,read=self.fixture(d,[r],args)
    if which=='already-admitted':host._v8_runner_app_admitted=True
    elif which=='folder':host.folder=Path(d)
    elif which=='prior':host.prior={'x':1}
    elif which=='wrong-owner-root':host.native.root=Path(d)
    elif which=='wrong-uid':host.native.lease.udid='invalid'
    with self.assertRaises((ValueError,sp.TimeoutExpired)):host.inspect('first')
    self.assertFalse(captured);self.assertIs(host.native.lease.v.bounded_run,read)
    if which in ('wrong-owner-root','wrong-uid'):self.assertFalse(calls)
 def test_live_process_guard_and_exact_source_install(self):
  with tempfile.TemporaryDirectory() as d:
   host,calls,captured,read=self.fixture(d,[result()])
   orig=host.native.lease.v.bounded_run
   def stop(*args,**kw):
    p=orig(*args,**kw);host.alive=False;return p
   host.native.lease.v.bounded_run=stop
   with self.assertRaisesRegex(ValueError,'ended/deadline'):host.inspect('first')
   self.assertIs(host.native.lease.v.bounded_run,stop)
  original=h.Host.inspect
  try:
   a.install(REPO,h);self.assertIsNot(h.Host.inspect,original)
  finally:h.Host.inspect=original
if __name__=='__main__':unittest.main()
