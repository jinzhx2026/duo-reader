"""Exact old/new actual-source fragments, synthetic results only; no Apple execution."""
import re,sys,textwrap,types,unittest
from pathlib import Path
ROOT=Path(sys.argv.pop(1));m=types.ModuleType('derive')
p=Path(__file__).with_name('derive.py');exec(compile(p.read_bytes(),str(p),'exec'),m.__dict__)
class Checks(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.raw=m.source(ROOT);cls.new=m.runner(cls.raw[m.RUNNER]);cls.outer=m.outer(cls.raw[m.OUTER])
 def test_exact_source_and_only_stricter_stderr_difference(self):
  old=self.raw[m.RUNNER].decode();e02=self.raw[m.E02].decode()
  self.assertEqual(m.sha(self.new),m.RUNNER_POST);self.assertEqual(m.sha(self.outer),m.OUTER_POST)
  self.assertEqual(self.new.decode().replace(m.NEW,m.OLD,1),old)
  self.assertIn("report=command('version',[swift,'--version'],15,work/'swift').decode('utf8','strict').splitlines()",e02)
  self.assertIn("need(result.returncode==0 and time.monotonic()<=deadline,'direct command failed')",e02)
  self.assertIn("require(r.returncode==0 and not r.stderr);return r.stdout",old)
  for gate in ("sum(x.startswith('Apple Swift version ') for x in report)==1","sum(re.fullmatch(r'Target: arm64-apple-macosx[0-9.]+',x) is not None for x in report)==1"):
   self.assertIn(gate,e02);self.assertIn(gate,m.OLD);self.assertIn(gate,m.NEW)
  with self.assertRaises(ValueError):m.runner(self.raw[m.RUNNER]+b'\n')
 def evaluate(self,fragment,result,old):
  raw=self.raw[m.RUNNER].decode()
  checked=raw[raw.index('  def checked(args,cap):'):raw.index("  stage='XCODE';")]
  calls=[]
  def command(args,cap,work,env):
   calls.append((args,cap,work,env))
   if isinstance(result,Exception):raise result
   return result
  def require(ok):
   if not ok:raise ValueError('guard')
  ctx=dict(swift='/selected/swiftc',work='owned-work',env={'HOME':'private'},require=require,command=command,re=re)
  exec(textwrap.dedent(checked),ctx)
  try:exec(textwrap.dedent(fragment),ctx);passed=True
  except Exception:passed=False
  self.assertEqual(calls,[(['/selected/swiftc','--version'],30,'owned-work',{'HOME':'private'})])
  return passed,ctx['stage']
 def test_synthetic_exact_guard_equivalence_and_attribution(self):
  valid=b'Apple Swift version 6.4\nTarget: arm64-apple-macosx27.3\n'
  def r(rc=0,out=valid,err=b''):return types.SimpleNamespace(returncode=rc,stdout=out,stderr=err)
  for result,stage,success in ((r(),'SWIFT_TARGET_COUNT',True),(ValueError('bounded command synthetic'),'SWIFT_COMMAND',False),(r(1),'SWIFT_RC',False),(r(0,valid,b'synthetic warning'),'SWIFT_STDERR',False),(r(0,b'\xff'),'SWIFT_UTF8',False),(r(0,b'Target: arm64-apple-macosx27.3\n'),'SWIFT_VERSION_COUNT',False),(r(0,valid+valid),'SWIFT_VERSION_COUNT',False),(r(0,b'Apple Swift version 6.4\n'),'SWIFT_TARGET_COUNT',False),(r(0,valid+b'Target: arm64-apple-macosx27.4\n'),'SWIFT_TARGET_COUNT',False),(r(0,valid.replace(b'arm64',b'x86_64')),'SWIFT_TARGET_COUNT',False)):
   self.assertEqual(self.evaluate(m.OLD,result,True),(success,'SWIFT'))
   self.assertEqual(self.evaluate(m.NEW,result,False),(success,stage))
 def test_outer_exact_allowlist_only(self):
  old=types.ModuleType('old');new=types.ModuleType('new')
  exec(compile(self.raw[m.OUTER],'old','exec'),old.__dict__);exec(compile(self.outer,'new','exec'),new.__dict__)
  self.assertEqual(new.RUNNER_SHA,m.RUNNER_POST)
  self.assertEqual(new.RUNNER_PATH,'ci/pdf-reader-descriptor-apple-swift-diagnostic-draft/runner.py')
  new.load_runner(self.new)
  with self.assertRaises(ValueError):new.load_runner(self.raw[m.RUNNER])
  p=new.VERIFIED;q=new.RETAINED
  for stage in m.STAGES:
   raw=p+('PDF HOST '+stage+' BLOCKED\n').encode()
   self.assertIsNone(old.host_status(1,raw,b''))
   self.assertEqual(new.host_status(1,raw,b''),stage+'_BLOCKED')
   for rc,out,err in ((0,raw,b''),(1,raw,b'raw'),(1,raw+b'raw',b''),(1,raw.replace(p,q,1),b''),(2,raw,b'')):
    self.assertIsNone(new.host_status(rc,out,err))
  for rc,raw,err in ((0,p+b'PDF HOST ALL_ASSERTIONS\n',b''),(1,p+b'PDF HOST LEGACY_NOT_REPRODUCED\n',b''),(1,p+b'PDF HOST FIXTURE_BLOCKED\n',b''),(1,p+b'PDF HOST COMPILE BLOCKED\n',b''),(1,q+b'PDF HOST SOURCE BLOCKED\n',b''),(1,b'PDF HOST PLATFORM BLOCKED\n',b'')):
   self.assertEqual(old.host_status(rc,raw,err),new.host_status(rc,raw,err))
  self.assertIsNone(new.host_status(1,p+b'PDF HOST SWIFT BLOCKED\n',b''))
if __name__=='__main__':unittest.main()
