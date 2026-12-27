"""Exact actual preparation and synthetic receipt checks, no native."""
import sys,subprocess as sp,tempfile,unittest,types
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import scope as s,run
REPO=Path(sys.argv.pop(1)).resolve()
class Tests(unittest.TestCase):
 def test_actual_runner_diff(self):
  p=REPO/run.PRIOR;m=types.ModuleType('old');m.__file__=str(p);exec(compile(p.read_bytes(),str(p),'exec'),m.__dict__)
  old=m.transform(REPO);new=run.transform(REPO)
  for phase in s.PHASES:
   line='python3 -I -B '+run.SCOPE+' '+phase+'\n';self.assertEqual(new.count(line),1);new=new.replace(line,'')
  self.assertEqual(new,old);sp.run(['bash','-n'],input=run.transform(REPO).encode(),check=True)
 def test_exact_disposable_prepare(self):
  with tempfile.TemporaryDirectory() as t:
   repo=Path(t)/'repo';sp.run(['git','clone','--shared','--no-checkout',str(REPO),str(repo)],check=True,stdout=sp.DEVNULL,stderr=sp.DEVNULL)
   sp.run(['git','-C',str(repo),'checkout','--detach',s.FREEZE],check=True,stdout=sp.DEVNULL,stderr=sp.DEVNULL)
   for script,arg in (('ci/docx-anchor-native-draft/support.py','prepare'),('ci/docx-anchor-picker-draft/picker.py','--disposable'),('ci/docx-anchor-joint-restore-draft/restore.py','--disposable')):
    sp.run([sys.executable,'-I','-B',script,arg],cwd=repo,check=True,stdout=sp.DEVNULL)
   s.guard(repo,True);s.prepare(repo);s.guard(repo)
   self.assertEqual(s.sha((repo/s.TEST).read_bytes()),s.ROWS[s.TEST])
   with self.assertRaises(ValueError):s.prepare(repo)
   (repo/s.TEST).write_bytes(b'drift')
   with self.assertRaises(ValueError):s.guard(repo)
 def test_synthetic_source_scope_replay(self):
  rows=[s.record(p) for p in s.PHASES];log='\n'.join(rows[:2]+['D09 ORIGINAL SAMPLE GATE OK synthetic',rows[2]])
  self.assertEqual(s.classify(log,'pass')['classification'],'complete-docx-long-restore-completion-structural')
  self.assertFalse(s.classify(log,'pass')['actualUIAcceptance'])
  self.assertEqual(s.classify(rows[0],'fail')['sourcePhases'],['prepared'])
  for bad in ('',rows[0],log.replace(rows[1],rows[0]),log.replace('D09 ORIGINAL SAMPLE GATE OK synthetic','')):
   with self.assertRaises(ValueError):s.classify(bad,'pass')
if __name__=='__main__':unittest.main()
