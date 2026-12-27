"""Actual exact isolated V6 command and repaired no-native entry regression."""
import os,platform,subprocess as sp,sys,tempfile,types,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent));import entrypoint as e
REPO=Path(sys.argv.pop(1)).resolve();SCRIPT=Path(e.__file__).resolve()
RUN='52133792776'
OLD="""import pathlib,sys
repo,build,out,run,commit=sys.argv[1:]
sys.path.insert(0,str(pathlib.Path(repo)/'ci/f02-f03-migration-origin-v6-draft'))
import diagnostic
raise SystemExit(diagnostic.diagnostic(repo,build,out,run,commit))
"""
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.tmp=tempfile.TemporaryDirectory();cls.top=Path(cls.tmp.name).resolve();cls.root=cls.top/'repo'
  sp.run(['git','clone','-q','--shared','--no-checkout',str(REPO),str(cls.root)],check=True)
  sp.run(['git','-C',str(cls.root),'checkout','-q','--detach',e.ACTUAL],check=True)
 @classmethod
 def tearDownClass(cls):cls.tmp.cleanup()
 def args(self,root,commit):
  return [str(root),str(self.top/'never-build'),str(self.top/'never-proof'),RUN,commit]
 def env(self,commit):
  return dict(HOME=os.environ['HOME'],PATH=os.environ['PATH'],TMPDIR=str(self.top),LANG='en_US.UTF-8',USER='offline',DEVELOPER_DIR='/Applications/Xcode_27.3.app/Contents/Developer',GIT_TERMINAL_PROMPT='0',GIT_NO_REPLACE_OBJECTS='1',GITHUB_RUN_ID=RUN,GITHUB_SHA=commit)
 def test_exact_derived_namespace_and_restore(self):
  names=('bind','support','preflight','runtime_policy','boot_policy');saved={n:sys.modules.get(n) for n in names}
  sent={n:types.ModuleType('unrelated_'+n) for n in names}
  sys.modules.update(sent);path=list(sys.path)
  try:
   fn,raw,new=e.prepare(self.root,e.ACTUAL)
   self.assertEqual(raw,new.replace('from pathlib import Path\n','from pathlib import Path\n'+e.ANCHOR,1))
   self.assertNotIn(e.ANCHOR,new);self.assertEqual(sys.path,path)
   self.assertTrue(all(sys.modules[n] is sent[n] for n in names))
   self.assertIsNot(fn.__globals__['s'],sent['support']);self.assertIsNot(fn.__globals__['p'],sent['preflight'])
   self.assertTrue(callable(fn))
  finally:
   for n,v in saved.items():
    if v is None:sys.modules.pop(n,None)
    else:sys.modules[n]=v
 def test_actual_isolated_command_and_current_check(self):
  args=self.args(self.root,e.ACTUAL)
  if platform.system()!='Darwin':
   old=sp.run([sys.executable,'-I','-B','-',*args],input=OLD,text=True,cwd=self.root,env=self.env(e.ACTUAL),capture_output=True,timeout=60)
   self.assertEqual(old.returncode,1);self.assertIn("ModuleNotFoundError: No module named 'support'",old.stderr)
   new=sp.run([sys.executable,'-I','-B',str(SCRIPT),*args],cwd=self.root,env=self.env(e.ACTUAL),capture_output=True,text=True,timeout=60)
   self.assertEqual(new.returncode,1);self.assertIn('ValueError: native Apple Silicon only',new.stderr);self.assertNotIn('ModuleNotFoundError',new.stderr)
  self.assertFalse((self.top/'never-build').exists());self.assertFalse((self.top/'never-proof').exists())
  commit=e.git(REPO,'rev-parse','HEAD').decode().strip()
  new=sp.run([sys.executable,'-I','-B',str(SCRIPT),*self.args(REPO,commit),'--check-entry'],cwd=REPO,env=self.env(commit),capture_output=True,text=True,timeout=60)
  self.assertEqual(new.returncode,0,new.stderr);self.assertEqual(new.stdout.strip(),'F02_V7_ENTRY_SOURCE_ONLY_OK')
  self.assertFalse((self.top/'never-build').exists());self.assertFalse((self.top/'never-proof').exists())
 def test_exact_v6_pin_drift_rejected(self):
  path=self.root/e.DIR/'diagnostic.py';old=path.read_bytes()
  try:
   path.write_bytes(old+b'\n')
   with self.assertRaisesRegex(ValueError,'exact V6 immutable source'):e.prepare(self.root,e.ACTUAL)
  finally:path.write_bytes(old)
if __name__=='__main__':unittest.main()
