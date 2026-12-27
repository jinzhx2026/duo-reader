"""Exact actual generated source and deterministic temporal controls; no native."""
import hashlib,sys,subprocess as sp,tempfile,unittest,types
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import restore as r,run
REPO=Path(sys.argv.pop(1)).resolve()
def module(path,name):
 m=types.ModuleType(name);m.__file__=str(path);exec(compile(path.read_bytes(),str(path),'exec'),m.__dict__);return m
def actual():
 sys.path.insert(0,str(REPO/'ci/docx-nonzero-anchor-draft'))
 try:
  s=module(REPO/'ci/docx-nonzero-anchor-draft/source.py','old_docx_long_source')
  p=module(REPO/'ci/docx-anchor-picker-draft/picker.py','old_docx_actual_picker')
  return p.transform(s.sources(REPO)['DOCXRootTests.swift'].encode(),REPO)
 finally:sys.path.pop(0)
class Tests(unittest.TestCase):
 def test_exact_actual_failure_line_and_reversible_transform(self):
  r.activation(REPO);raw=actual();self.assertEqual(r.sha(raw),r.PRE)
  self.assertEqual(raw.decode().splitlines()[329].strip(),'XCTAssertFalse(seen(0))')
  p=r.transform(raw);self.assertEqual(r.sha(p),r.POST)
  self.assertEqual(p.decode().replace(r.NEW,r.OLD).encode(),raw)
  self.assertEqual(raw.decode().count('scroll.swipeUp(velocity: .slow)'),p.decode().count('scroll.swipeUp(velocity: .slow)'))
  self.assertEqual(raw.decode().count('try signal("02-import", "end")'),p.decode().count('try signal("02-import", "end")'))
  self.assertIn('let expected = [',p.decode());self.assertIn('(10...25).contains(i)',p.decode())
  self.assertIn('XCTAssertEqual(same.label, expected[anchor])',p.decode())
  self.assertIn('XCTAssertTrue(seen(anchor))\n        XCTAssertFalse(seen(0))',p.decode())
  self.assertIn('targetVisible && !firstVisible && now <= restoreDeadline',r.NEW)
  self.assertIn('let restoreDeadline = ProcessInfo.processInfo.systemUptime + 60',r.NEW)
  self.assertIn('min(0.25, remaining)',r.NEW)
  self.assertEqual(r.NEW.count('RunLoop.current.run'),1)
  self.assertNotIn('swipe',r.NEW);self.assertNotIn('.tap(',r.NEW)
  with self.assertRaises(ValueError):r.transform(raw+b'\n')
 def test_joint_deadline_contract_synthetic(self):
  # Explicit synthetic Boolean timeline, no native AX/UI evidence.
  def model(samples):return next((t for t,target,first in samples if t<=60 and target and not first),None)
  self.assertEqual(model([(1,True,True),(2,True,True),(3,True,False)]),3)
  self.assertIsNone(model([(1,True,True),(59,True,True),(60.01,True,False)]))
  self.assertIsNone(model([(1,True,True),(2,False,False),(59,True,True)]))
  self.assertEqual(model([(59,False,False),(60,True,False)]),60)
 def test_exact_actual_runner_one_insert(self):
  prior=module(REPO/run.PRIOR,'actual_previous_wrapper').transform(REPO)
  transformed=run.transform(REPO);line='python3 -I -B '+run.RESTORE+' --disposable\n'
  self.assertEqual(transformed.count(line),1);self.assertEqual(transformed.replace(line,''),prior)
  steps=['"$helper" prepare','python3 -I -B '+run.PICKER+' --disposable',line,'"$helper" compile','"$helper" record','"$helper" collect','"$helper" decode','"$helper" verify','ci/d09_original_gate.py --case ']
  pos=0
  for step in steps:pos=transformed.index(step,pos)+len(step)
  sp.run(['bash','-n'],input=transformed.encode(),check=True)
 def test_disposable_generated_test_only(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp)/'repo';sp.run(['git','clone','--shared','--no-checkout',str(REPO),str(root)],check=True,stdout=sp.DEVNULL,stderr=sp.DEVNULL)
   sp.run(['git','-C',str(root),'checkout','--detach',r.ACT],check=True,stdout=sp.DEVNULL,stderr=sp.DEVNULL)
   target=root/r.TEST;target.write_bytes(actual());before=sp.check_output(['git','-C',str(root),'status','--porcelain','--untracked-files=all'])
   r.prepare(root);self.assertEqual(r.sha(target.read_bytes()),r.POST)
   self.assertEqual(sp.check_output(['git','-C',str(root),'status','--porcelain','--untracked-files=all']),before)
   self.assertEqual(before.decode().strip(),'?? '+r.TEST)
   with self.assertRaises(ValueError):r.prepare(root)
if __name__=='__main__':unittest.main()
