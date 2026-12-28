import hashlib,subprocess as sp,sys,tempfile,types,unittest
from pathlib import Path
import derive as d
REPO=Path(sys.argv.pop(1)).resolve()
REF='567025b18136ff5730b9a07699cd80debc23f2ea';TREE='900906d0b55d7de098e50b4adaa20640f5a9dc05'
def git(*a):return sp.check_output(['git','--no-replace-objects','-C',str(REPO),*a],timeout=120)
def blob(p,h):
 b=git('show',REF+':'+p);d.need(d.sha(b)==h,'exact historical source');return b
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  d.need(git('rev-parse',REF+'^{tree}').decode().strip()==TREE,'exact owner tree')
  helper='ci/docx-formal-baseline-verification-draft/hosted_scope.py'
  m=types.ModuleType('scope');m.__file__=str(REPO/helper);exec(blob(helper,'5c3ab7f5f2bb8bec8bc41b70a9281c61541562c96f8a1e65b67b71c6e1e40c73').replace(b'import yaml\n',b'',1),m.__dict__)
  old=m.candidate(REPO);d.need(len(old.splitlines())==368 and d.sha(old)=='419fe20bf1651dc3f2d8ff022109ba6f9f516a1b41c9c73a6534078376ac79d1','exact typechecked old source')
  with tempfile.TemporaryDirectory() as tmp:
   p=Path(tmp)
   for n,h in (('docx-distinct-native-review-draft/derive.py','b4fffe639a158b3a4275538c5351382ad0af388c09baa0106aadf3610e5c5977'),('docx-unique-sentence-review-draft/fixture_review.py','4491ec35c90418242bc5dda74363df3b3e324ec2b127b91d67765b04bbdc8d8d')):
    f=p/n;f.parent.mkdir();f.write_bytes(blob('ci/'+n,h))
   (p/'old.swift').write_bytes(old);sp.check_output([sys.executable,'-B',str(p/'docx-distinct-native-review-draft/derive.py'),str(p/'old.swift'),str(p/'owner.swift')])
   cls.owner=(p/'owner.swift').read_bytes()
  cls.new=d.transform(cls.owner)
 def test_exact_delta(self):
  self.assertEqual(d.sha(self.new),d.POST)
  self.assertEqual(self.new.decode().replace(d.NEW_READY,d.OLD_READY).replace(d.NEW_FINAL,d.OLD_FINAL).encode(),self.owner)
  for marker in ('try signal(', 'pick(reader, "reader", returned: owned)', 'scroll.coordinate(withNormalizedOffset:', 'firstVisible() == anchor','try signal("02-import", "end")'):
   self.assertEqual(self.owner.count(marker.encode()),self.new.count(marker.encode()))
  self.assertEqual(self.new.count(b'let restoreDeadline = ProcessInfo.processInfo.systemUptime + 60'),1)
  with self.assertRaises(ValueError):d.transform(self.owner+b'\n')
 def test_time_guard_source_and_counterexample(self):
  s=self.new.decode()
  self.assertIn('let hitBudget = min(15, try restoreBudget())',s)
  self.assertIn('let sameBudget = try restoreBudget()',s)
  self.assertIn('let finalFirstVisible = firstVisible()\n        _ = try restoreBudget()',s)
  self.assertIn('_ = try restoreBudget()\n        mark("docx-distinct-',s)
  # Finite synthetic chronology only: the owner joint check is in-window,
  # final first-visible query returned after the cutoff. Old source marks;
  # new admission requires the query and guard within the same deadline.
  def old(joint,final,row):return joint<=60 and row==10
  def new(joint,final,row):return old(joint,final,row) and final<60
  self.assertTrue(old(59,61,10));self.assertFalse(new(59,61,10))
  self.assertTrue(new(58,59,10));self.assertFalse(new(58,60,10))
  self.assertFalse(new(59,59.5,9));self.assertEqual(min(15,60-58),2)
if __name__=='__main__':unittest.main()
